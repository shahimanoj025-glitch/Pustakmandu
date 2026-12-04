# FILE GUIDE: Bibek - Member Management endpoints: registration, search, editing, and status changes.
from flask import Blueprint, jsonify, request, session
from ..db import all_rows, one_row, execute, connect
from ..security import module_required, hash_password
from ..services import clean_member, DomainError

bp = Blueprint('members', __name__)

# PURPOSE: Handle members list for this component.
@bp.get('/api/members')
@module_required('members')
def members_list():
    """Members list."""
    q=(request.args.get('q') or '').strip()[:100]
    status=(request.args.get('status') or '').strip()
    sql='SELECT m.*,s.full_name AS registered_by_name FROM `Member` m JOIN `Staff` s ON m.registered_by_staff_id=s.staff_id WHERE 1=1'
    params=[]
    # An all-digit query is an exact member ID; never match digits inside emails.
    if q.isdecimal():
        sql+=' AND m.member_id=%s'; params.append(int(q))
    elif q:
        sql+=' AND (m.full_name LIKE %s OR m.email LIKE %s)'
        params.extend(['%'+q+'%', '%'+q+'%'])
    if status in ('active','inactive'):
        sql+=' AND m.is_active=%s';params.append(status=='active')
    if status=='expired': sql+=' AND m.expiry_date<CURRENT_DATE'
    if status=='valid': sql+=' AND m.expiry_date>=CURRENT_DATE AND m.is_active=TRUE'
    sql+=' ORDER BY m.member_id DESC'
    return jsonify(all_rows(sql,tuple(params)))

# PURPOSE: Handle member get for this component.
@bp.get('/api/members/<int:member_id>')
@module_required('members')
def member_get(member_id):
    """Member get."""
    row=one_row('SELECT * FROM `Member` WHERE member_id=%s',(member_id,))
    if not row: raise DomainError('Member not found.',404)
    return jsonify(row)

# PURPOSE: Handle member add for this component.
@bp.post('/api/members')
@module_required('members')
def member_add():
    """Member add."""
    raw = request.get_json(silent=True) or {}
    d = clean_member(raw)
    password = raw.get('password')
    if not isinstance(password, str) or not 10 <= len(password) <= 256:
        raise DomainError('Member password must contain 10–256 characters.')
    # Data layer transaction: never leave a member without their login credentials.
    with connect() as conn:
        row = conn.execute('''INSERT INTO `Member`
            (full_name,email,join_date,expiry_date,is_active,registered_by_staff_id)
            VALUES(%s,%s,%s,%s,TRUE,%s) RETURNING member_id''',
            (d['full_name'],d['email'],d['join_date'],d['expiry_date'],session['staff_id'])).fetchone()
        conn.execute('INSERT INTO `MemberAuth`(member_id,password_hash) VALUES(%s,%s)',
                     (row['member_id'], hash_password(password)))
    return jsonify(id=row['member_id'],message='Member registered with login credentials.'),201

# PURPOSE: Handle member edit for this component.
@bp.put('/api/members/<int:member_id>')
@module_required('members')
def member_edit(member_id):
    """Member edit."""
    raw=request.get_json(silent=True) or {}
    d=clean_member(raw, create=False)
    password=raw.get('password')
    if password is not None and (not isinstance(password,str) or not 10 <= len(password) <= 256):
        raise DomainError('Member password must contain 10–256 characters.')
    existing=one_row('SELECT join_date FROM `Member` WHERE member_id=%s',(member_id,))
    if not existing:
        raise DomainError('Member not found.',404)
    from datetime import date
    old_join=existing['join_date']
    if isinstance(old_join, str):
        old_join=date.fromisoformat(old_join)
    if d['join_date'] < date.today() and d['join_date'] != old_join:
        raise DomainError('Cannot change a member join date to a past date.')
    # Keep profile and optional password rotation atomic.
    with connect() as conn:
        updated=conn.execute('UPDATE `Member` SET full_name=%s,email=%s,join_date=%s,expiry_date=%s WHERE member_id=%s',
          (d['full_name'],d['email'],d['join_date'],d['expiry_date'],member_id))
        if password:
            conn.execute('''INSERT INTO `MemberAuth`(member_id,password_hash) VALUES(%s,%s)
               ON DUPLICATE KEY UPDATE password_hash=VALUES(password_hash)''',
               (member_id,hash_password(password)))
    return jsonify(message='Member updated.' + (' Password changed.' if password else ''))

# PURPOSE: Handle member deactivate for this component.
@bp.delete('/api/members/<int:member_id>')
@module_required('members')
def member_deactivate(member_id):
    """Member deactivate."""
    execute('CALL sp_deactivate_member(%s)',(member_id,))
    return jsonify(message='Member deactivated.')

# PURPOSE: Handle member activate for this component.
@bp.post('/api/members/<int:member_id>/activate')
@module_required('members')
def member_activate(member_id):
    """Member activate."""
    if not execute('UPDATE `Member` SET is_active=TRUE WHERE member_id=%s',(member_id,)):
        raise DomainError('Member not found.',404)
    return jsonify(message='Member activated.')

# PURPOSE: Handle issue member credentials for this component.
@bp.post('/api/members/<int:member_id>/credentials')
@module_required('members')
def issue_member_credentials(member_id):
    """Issue or reset a member password after staff verify member identity."""
    from ..security import hash_password
    data=request.get_json(silent=True) or {}
    password=data.get('password') or ''
    if len(password)<10 or len(password)>256:
        raise DomainError('Member password must be 10–256 characters.')
    member=one_row('SELECT member_id,is_active FROM `Member` WHERE member_id=%s',(member_id,))
    if not member or not member['is_active']:
        raise DomainError('An active member record is required.',404)
    execute('''INSERT INTO `MemberAuth`(member_id,password_hash) VALUES(%s,%s)
               ON DUPLICATE KEY UPDATE password_hash=VALUES(password_hash)''',
            (member_id,hash_password(password)))
    return jsonify(message='Member login credential saved. Ask member to keep password private.')


# PURPOSE: Handle member remove for this component.
@bp.delete('/api/members/<int:member_id>/permanent')
@module_required('members')
def member_remove(member_id):
    """Delete an unused member; otherwise retain their history and deactivate."""
    from ..db import connect
    with connect() as conn:
        member = conn.execute(
            'SELECT member_id FROM `Member` WHERE member_id=%s FOR UPDATE',
            (member_id,),
        ).fetchone()
        if not member:
            raise DomainError('Member not found.', 404)

        # Loans and event registrations must never be silently destroyed.
        loans = conn.execute(
            'SELECT fine_id FROM `Fine` WHERE member_id=%s LIMIT 1',
            (member_id,),
        ).fetchone()
        events = conn.execute(
            'SELECT registration_id FROM `EventR` WHERE member_id=%s LIMIT 1',
            (member_id,),
        ).fetchone()
        if loans or events:
            conn.execute('UPDATE `Member` SET is_active=FALSE WHERE member_id=%s', (member_id,))
            return jsonify(message='Member has borrowing or event history, so the account was deactivated instead.')

        # Works even when MemberAuth lacks ON DELETE CASCADE.
        conn.execute('DELETE FROM `MemberAuth` WHERE member_id=%s', (member_id,))
        conn.execute('DELETE FROM `Member` WHERE member_id=%s', (member_id,))
    return jsonify(message='Unused member deleted permanently.')
