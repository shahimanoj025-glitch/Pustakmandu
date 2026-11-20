# FILE GUIDE: Utility script: set member password (run only when needed).
"""Issue/update credentials for a member after identity is checked by library staff.
Run locally: python -m scripts.set_member_password
Never email passwords in plain text or use this script on a public host.
"""
from getpass import getpass
from dotenv import load_dotenv
from project.db import one_row, execute
from project.security import hash_password


# PURPOSE: Provide main functionality.
def main():
    """Main."""
    load_dotenv()
    raw_id = input('Member ID: ').strip()
    if not raw_id.isdigit() or int(raw_id) <= 0:
        raise SystemExit('Enter a valid numeric Member ID.')
    row=one_row('SELECT member_id,full_name,is_active FROM `Member` WHERE member_id=%s',(int(raw_id),))
    if not row or not row['is_active']:
        raise SystemExit('No active member found with that Member ID. Register the member in Staff portal first.')
    print('Member:',row['full_name'])
    print('Issue credentials only after verifying the member’s identity.')
    if input('Identity verified? Type YES: ').strip()!='YES':
        raise SystemExit('Cancelled.')
    password=getpass('Set member password (at least 10 characters): ')
    confirm=getpass('Repeat member password: ')
    if len(password)<10 or password!=confirm:
        raise SystemExit('Password must be at least 10 characters and match.')
    execute('''INSERT INTO `MemberAuth`(member_id,password_hash) VALUES(%s,%s)
               ON DUPLICATE KEY UPDATE password_hash=VALUES(password_hash)''',
               (row['member_id'],hash_password(password)))
    print('Member sign-in enabled at http://127.0.0.1:5055/member/login')

if __name__=='__main__':
    main()
