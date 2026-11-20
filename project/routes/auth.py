# FILE GUIDE: Authentication endpoints: staff sign-in/out and session management.
import secrets
from flask import Blueprint, jsonify, request, session
from ..db import one_row
from ..security import verify_password, permitted_modules
from ..services import DomainError

bp = Blueprint('auth', __name__)

# PURPOSE: Handle session info for this component.
@bp.get('/api/session')
def session_info():
    # Provides CSRF even for guests visiting the public registration page.
    if not session.get('csrf_token'):
        session['csrf_token'] = secrets.token_urlsafe(32)
    user = None
    if session.get('staff_id') and session.get('account_type') == 'staff':
        staff = one_row('SELECT staff_id, full_name, staff_role, is_active FROM `Staff` WHERE staff_id=%s', (session['staff_id'],))
        if staff and staff['is_active']:
            user = {'id': staff['staff_id'], 'name': staff['full_name'], 'role': staff['staff_role'], 'modules': permitted_modules(staff['staff_role'])}
        else:
            session.clear()
            session['csrf_token'] = secrets.token_urlsafe(32)
    return jsonify(user=user, csrf_token=session['csrf_token'])

# PURPOSE: Handle login for this component.
@bp.post('/api/login')
def login():
    """Login."""
    data = request.get_json(silent=True) or {}
    email = (data.get('email') or '').strip().lower()
    password = data.get('password') or ''
    # A login form is an account switch. Never retain the previous account's
    # authorization if the new credentials fail. Keep CSRF so retry works.
    for key in ('staff_id', 'staff_role', 'member_id', 'account_type'):
        session.pop(key, None)
    if not email or not password:
        raise DomainError('Email and password are required.')
    staff = one_row('SELECT staff_id, full_name, staff_role, is_active, password_hash FROM `Staff` WHERE lower(email)=%s', (email,))
    if not staff or not staff['is_active'] or not verify_password(staff['password_hash'], password):
        return jsonify(error='Incorrect credentials or inactive account.'), 401
    session.clear()
    session['account_type'] = 'staff'
    session['staff_id'] = staff['staff_id']
    session['staff_role'] = staff['staff_role']
    session['csrf_token'] = secrets.token_urlsafe(32)
    return jsonify(user={'id': staff['staff_id'], 'name': staff['full_name'], 'role': staff['staff_role'], 'modules': permitted_modules(staff['staff_role'])}, csrf_token=session['csrf_token'])

# PURPOSE: Handle logout for this component.
@bp.post('/api/logout')
def logout():
    """Logout."""
    session.clear()
    session['csrf_token'] = secrets.token_urlsafe(32)
    return jsonify(message='Logged out.', csrf_token=session['csrf_token'])
