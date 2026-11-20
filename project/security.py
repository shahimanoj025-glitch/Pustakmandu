# FILE GUIDE: Security: password hashing, login checks, and administrator/role permissions.
"""Session authentication and route permissions."""
from functools import wraps
from flask import jsonify, session
from werkzeug.security import generate_password_hash, check_password_hash

ADMIN_ROLE = 'Library Administrator'
COMPONENT_ADMIN_ROLES = [
    'Book Administrator', 'Member Administrator',
    'Fine Administrator', 'Event Administrator',
]
STAFF_ROLES = [ADMIN_ROLE] + COMPONENT_ADMIN_ROLES + [
    'Librarian', 'Library Assistant', 'Circulation Officer',
    'Cataloguing Officer', 'Event Coordinator',
]

# PURPOSE: Store a password hash rather than the original password.
def hash_password(password):
    """Hash password."""
    return generate_password_hash(password, method='pbkdf2:sha256:600000')

# PURPOSE: Provide verify password functionality.
def verify_password(pwhash, password):
    """Verify password."""
    return bool(pwhash) and check_password_hash(pwhash, password)

# PURPOSE: Provide login required functionality.
def login_required(view):
    # PURPOSE: Provide wrapped functionality.
    @wraps(view)
    def wrapped(*args, **kwargs):
        """Wrapped."""
        if session.get('account_type') != 'staff' or not session.get('staff_id'):
            return jsonify(error='Please log in.'), 401
        # Active-account status is refreshed in auth/session; deactivated sessions
        # are invalidated on the next protected request.
        from .db import one_row
        staff = one_row('SELECT staff_id, staff_role, is_active FROM "Staff" WHERE staff_id=%s', (session['staff_id'],))
        if not staff or not staff['is_active']:
            session.clear()
            return jsonify(error='Account is inactive. Please log in again.'), 401
        session['staff_role'] = staff['staff_role']
        return view(*args, **kwargs)
    return wrapped

# PURPOSE: Restrict the staff administration endpoints to authorised users.
def admin_required(view):
    # PURPOSE: Provide wrapped functionality.
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        """Wrapped."""
        if session.get('staff_role') != ADMIN_ROLE:
            return jsonify(error='Administrator access is required.'), 403
        return view(*args, **kwargs)
    return wrapped


# Dedicated module permissions. Library Administrator is the only unrestricted role.
# Other roles map to one component, matching the project team responsibilities.
MODULE_ACCESS = {
    'Library Administrator': ('staff', 'books', 'members', 'loans', 'events'),
    'Book Administrator': ('books',),
    'Member Administrator': ('members',),
    'Fine Administrator': ('loans',),
    'Event Administrator': ('events',),
    'Librarian': ('books',),
    'Cataloguing Officer': ('books',),
    'Library Assistant': ('members',),
    'Circulation Officer': ('loans',),
    'Event Coordinator': ('events',),
}

# PURPOSE: Provide permitted modules functionality.
def permitted_modules(role):
    """Permitted modules."""
    return MODULE_ACCESS.get(role, ())

# PURPOSE: Provide module required functionality.
def module_required(module):
    """Enforce module ownership on every API request, not only in the menu."""
    # PURPOSE: Provide decorator functionality.
    def decorator(view):
        # PURPOSE: Provide wrapped functionality.
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            """Wrapped."""
            if module not in permitted_modules(session.get('staff_role')):
                return jsonify(error='Access denied: this module is not assigned to your account.'), 403
            return view(*args, **kwargs)
        return wrapped
    return decorator

# PURPOSE: Provide member required functionality.
def member_required(view):
    # PURPOSE: Provide wrapped functionality.
    @wraps(view)
    def wrapped(*args, **kwargs):
        """Wrapped."""
        if session.get('account_type') != 'member' or not session.get('member_id'):
            return jsonify(error='Member sign-in required.'), 401
        from .db import one_row
        member=one_row('SELECT is_active,expiry_date FROM `Member` WHERE member_id=%s',(session['member_id'],))
        if not member or not member['is_active']:
            session.clear()
            return jsonify(error='Member account inactive.'), 401
        return view(*args, **kwargs)
    return wrapped
