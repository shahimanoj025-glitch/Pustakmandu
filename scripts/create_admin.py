# FILE GUIDE: Utility script: create admin (run only when needed).
"""Create the first administrator without shipping a default password."""
import getpass
from datetime import date
from dotenv import load_dotenv
from project.db import execute, one_row
from project.security import hash_password
from project.services import valid_email, required


# PURPOSE: Provide main functionality.
def main():
    """Main."""
    load_dotenv()
    if one_row("SELECT staff_id FROM `Staff` WHERE staff_role='Library Administrator' LIMIT 1"):
        raise SystemExit('An administrator already exists. Do not create another administrator account.')
    name = required(input('Administrator full name: '), 'Name')
    email = valid_email(input('Administrator email: '))
    pw = getpass.getpass('New administrator password (10+ characters): ')
    confirm = getpass.getpass('Repeat password: ')
    if len(pw)<10 or pw!=confirm:
        raise SystemExit('Password must be at least 10 characters and both entries must match.')
    row=execute('''INSERT INTO "Staff" (full_name,email,staff_role,hire_date,is_active,password_hash)
        VALUES(%s,%s,'Library Administrator',%s,TRUE,%s) RETURNING staff_id''',
        (name,email,date.today(),hash_password(pw)),returning=True)
    print('Created administrator staff ID:',row['staff_id'])

if __name__=='__main__':
    main()
