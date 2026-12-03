"""Permission regression tests; require Flask and PyMySQL, no live database."""
import pytest
flask = pytest.importorskip('flask')
pytest.importorskip('pymysql')
from flask import Flask, session
from project.security import permitted_modules, module_required

@pytest.mark.parametrize('role,expected', [
    ('Library Administrator', {'staff','books','members','loans','events'}),
    ('Book Administrator', {'books'}),
    ('Member Administrator', {'members'}),
    ('Fine Administrator', {'loans'}),
    ('Event Administrator', {'events'}),
    ('Librarian', {'books'}),
    ('Library Assistant', {'members'}),
    ('Circulation Officer', {'loans'}),
    ('Event Coordinator', {'events'}),
])
def test_role_modules(role, expected):
    """Check role modules."""
    assert set(permitted_modules(role)) == expected


def test_book_staff_cannot_call_member_api(monkeypatch):
    """Check book staff cannot call member api."""
    from project import db
    monkeypatch.setattr(db, 'one_row', lambda *args, **kwargs: {
        'staff_id': 6, 'staff_role':'Librarian','is_active': True})
    app=Flask(__name__);app.secret_key='unit-testing-secret'

    @app.get('/private-members')
    @module_required('members')
    def private_members():
        """Private members."""
        return 'Sensitive member records'

    with app.test_client() as client:
        with client.session_transaction() as s:
            s['staff_id']=6;s['account_type']='staff'
        response=client.get('/private-members')
        assert response.status_code==403
        assert b'Access denied' in response.data


def test_admin_can_call_member_api(monkeypatch):
    """Check admin can call member api."""
    from project import db
    monkeypatch.setattr(db, 'one_row', lambda *args, **kwargs: {
        'staff_id': 1,'staff_role':'Library Administrator','is_active': True})
    app=Flask(__name__);app.secret_key='unit-testing-secret'

    @app.get('/private-members')
    @module_required('members')
    def private_members():
        """Private members."""
        return 'Permitted'

    with app.test_client() as client:
        with client.session_transaction() as s:
            s['staff_id']=1;s['account_type']='staff'
        assert client.get('/private-members').status_code==200


def test_component_admins_cannot_manage_staff():
    """Check component admins cannot manage staff."""
    from project.security import permitted_modules, ADMIN_ROLE, COMPONENT_ADMIN_ROLES
    for role in COMPONENT_ADMIN_ROLES:
        assert role != ADMIN_ROLE
        assert 'staff' not in permitted_modules(role)
        assert len(permitted_modules(role)) == 1


def test_unknown_role_has_no_permissions():
    """Check unknown role has no permissions."""
    assert permitted_modules('Unrecognised Job Title') == ()
