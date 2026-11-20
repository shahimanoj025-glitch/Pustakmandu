# FILE GUIDE: Manoj - Staff Management endpoints: list/search, view, create, edit, deactivate and reactivate.
"""Staff Management API: administrator-only CRUD and search operations."""

from flask import Blueprint, jsonify, request, session
from ..db import all_rows, one_row, execute
from ..security import admin_required, hash_password
from ..services import clean_staff, DomainError
from ..domain import StaffManagement

bp = Blueprint('staff', __name__)
SELECT = 'SELECT staff_id, full_name, email, staff_role, hire_date, is_active FROM `Staff`'

# PURPOSE: Build parameterised search/role/status filters; exclude password hashes from responses.
@bp.get('/api/staff')
@admin_required
def staff_list():
    """List staff; optionally search and filter by role or active status."""
    search = (request.args.get('q') or '').strip()[:100]
    role = (request.args.get('role') or '').strip()
    status = (request.args.get('status') or '').strip()
    sql = SELECT + ' WHERE 1=1'
    params = []
    if search.isdecimal():
        sql += ' AND staff_id=%s'
        params.append(int(search))
    elif search:
        sql += ' AND (full_name LIKE %s OR email LIKE %s)'
        params.extend(['%' + search + '%']*2)
    if role:
        sql += ' AND staff_role=%s'
        params.append(role)
    if status in ('active', 'inactive'):
        sql += ' AND is_active=%s'
        params.append(status == 'active')
    sql += ' ORDER BY staff_id DESC'
    return jsonify(all_rows(sql, tuple(params)))

# PURPOSE: Look up a staff member by ID without returning authentication data.
@bp.get('/api/staff/<int:staff_id>')
@admin_required
def staff_get(staff_id):
    """Return one staff record without exposing its password hash."""
    row = one_row(SELECT + ' WHERE staff_id=%s', (staff_id,))
    if not row:
        raise DomainError('Staff record not found.', 404)
    return jsonify(row)

# PURPOSE: Validate the form, protect administrator roles, then hash the new password.
@bp.post('/api/staff')
@admin_required
def staff_add():
    """Validate and create a staff account with a hashed password."""
    data = clean_staff(request.get_json(silent=True) or {})
    if data['staff_role'] == 'Library Administrator':
        raise DomainError('Only the original administrator may hold the administrator role.', 403)
    row = execute('INSERT INTO `Staff`(full_name,email,staff_role,hire_date,is_active,password_hash) VALUES (%s,%s,%s,%s,TRUE,%s) RETURNING staff_id',
        (data['full_name'], data['email'], data['staff_role'], data['hire_date'], hash_password(data['password'])), returning=True)
    return jsonify(id=row['staff_id'], message='Staff added.'), 201

# PURPOSE: Check existing permissions; change password only when a new one was supplied.
@bp.put('/api/staff/<int:staff_id>')
@admin_required
def staff_edit(staff_id):
    """Update staff details while protecting administrator permissions."""
    data = clean_staff(request.get_json(silent=True) or {}, create=False)
    existing = one_row('SELECT staff_role FROM `Staff` WHERE staff_id=%s', (staff_id,))
    if not existing:
        raise DomainError('Staff record not found.', 404)
    if data['staff_role'] == 'Library Administrator' and existing['staff_role'] != 'Library Administrator':
        raise DomainError('Administrator permissions cannot be assigned through Staff Management.', 403)
    if existing['staff_role'] == 'Library Administrator' and data['staff_role'] != 'Library Administrator':
        raise DomainError('The administrator role cannot be changed here.', 403)
    if data['password']:
        count = execute('UPDATE `Staff` SET full_name=%s,email=%s,staff_role=%s,hire_date=%s,password_hash=%s WHERE staff_id=%s',
            (data['full_name'],data['email'],data['staff_role'],data['hire_date'],hash_password(data['password']),staff_id))
    else:
        count = execute('UPDATE `Staff` SET full_name=%s,email=%s,staff_role=%s,hire_date=%s WHERE staff_id=%s',
            (data['full_name'],data['email'],data['staff_role'],data['hire_date'],staff_id))
    if not count:
        raise DomainError('Staff record not found.', 404)
    return jsonify(message='Staff updated.')

# PURPOSE: Soft-delete the account through MySQL; prevent self-deactivation.
@bp.delete('/api/staff/<int:staff_id>')
@admin_required
def staff_deactivate(staff_id):
    """Deactivate a staff account without deleting the database record."""
    if not StaffManagement.may_deactivate(session['staff_id'], staff_id):
        raise DomainError('You cannot deactivate your own account.')
    execute('CALL sp_deactivate_staff(%s)', (staff_id,))
    return jsonify(message='Staff deactivated (record retained).')

# PURPOSE: Restore access to a previously deactivated staff record.
@bp.post('/api/staff/<int:staff_id>/activate')
@admin_required
def staff_activate(staff_id):
    """Reactivate an existing staff account."""
    if not execute('UPDATE `Staff` SET is_active=TRUE WHERE staff_id=%s', (staff_id,)):
        raise DomainError('Staff record not found.', 404)
    return jsonify(message='Staff activated.')
