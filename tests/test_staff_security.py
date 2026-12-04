"""Staff Management: authentication, session security and private staff data.

Uses Flask's real HTTP routes with simulated database responses. No live
staff accounts or database records are created, edited or deleted.
"""
from unittest.mock import Mock

import pytest
from project import create_app, db
from project.routes import auth, staff
from project.security import hash_password, verify_password


@pytest.fixture
def client():
    app = create_app({'TESTING': True, 'SECRET_KEY': 'staff-security-test-only',
                      'SESSION_COOKIE_SECURE': False})
    return app.test_client()


@pytest.fixture(scope='module')
def credentials():
    password = 'ExampleTestPassword123!'
    return password, hash_password(password)


def sign_in_as_admin(client):
    with client.session_transaction() as s:
        s.update(account_type='staff', staff_id=1,
                 staff_role='Library Administrator', csrf_token='test-csrf')


def test_staff_password_hash_uses_random_salt(credentials):
    password, stored = credentials
    second = hash_password(password)
    assert stored != password
    assert second != stored
    assert verify_password(stored, password)
    assert verify_password(second, password)


def test_staff_login_rotates_csrf_and_hides_password(client, monkeypatch, credentials):
    password, stored = credentials
    lookup = Mock(return_value={'staff_id': 7, 'full_name': 'Test Staff',
                               'staff_role': 'Librarian', 'is_active': True,
                               'password_hash': stored})
    monkeypatch.setattr(auth, 'one_row', lookup)
    old_token = client.get('/api/session').get_json()['csrf_token']
    response = client.post('/api/login', json={'email': ' TEST@EXAMPLE.COM ',
                           'password': password}, headers={'X-CSRF-Token': old_token})
    assert response.status_code == 200
    result = response.get_json()
    assert result['user']['id'] == 7
    assert result['user']['role'] == 'Librarian'
    assert 'staff' not in result['user']['modules']
    assert result['csrf_token'] != old_token
    assert stored not in response.get_data(as_text=True)
    assert password not in response.get_data(as_text=True)
    assert lookup.call_args.args[1] == ('test@example.com',)


@pytest.mark.parametrize('active,correct_password', [(False, True), (True, False)])
def test_staff_login_rejects_inactive_or_wrong_password(client, monkeypatch, credentials,
                                                       active, correct_password):
    password, stored = credentials
    monkeypatch.setattr(auth, 'one_row', Mock(return_value={
        'staff_id': 7, 'full_name': 'Test Staff', 'staff_role': 'Librarian',
        'is_active': active, 'password_hash': stored}))
    token = client.get('/api/session').get_json()['csrf_token']
    response = client.post('/api/login', json={'email': 'test@example.com',
                           'password': password if correct_password else 'wrong-password'},
                           headers={'X-CSRF-Token': token})
    assert response.status_code == 401
    with client.session_transaction() as s:
        assert 'staff_id' not in s
        assert 'account_type' not in s


@pytest.mark.parametrize('token', [None, 'incorrect-token'])
def test_staff_mutation_requires_csrf(client, monkeypatch, token):
    sign_in_as_admin(client)
    execute = Mock(side_effect=AssertionError('Write must not be reached'))
    monkeypatch.setattr(staff, 'execute', execute)
    headers = {} if token is None else {'X-CSRF-Token': token}
    response = client.post('/api/staff/7/activate', headers=headers)
    assert response.status_code == 403
    execute.assert_not_called()


def test_staff_role_is_refreshed_before_admin_access(client, monkeypatch):
    sign_in_as_admin(client)
    monkeypatch.setattr(db, 'one_row', Mock(return_value={
        'staff_id': 1, 'staff_role': 'Librarian', 'is_active': True}))
    listing = Mock(side_effect=AssertionError('Private records must not be queried'))
    monkeypatch.setattr(staff, 'all_rows', listing)
    assert client.get('/api/staff').status_code == 403
    listing.assert_not_called()
    with client.session_transaction() as s:
        assert s['staff_role'] == 'Librarian'


@pytest.mark.parametrize('record', [None, {'staff_id': 1,
                         'staff_role': 'Library Administrator', 'is_active': False}])
def test_staff_session_revoked_when_account_missing_or_inactive(client, monkeypatch, record):
    sign_in_as_admin(client)
    monkeypatch.setattr(db, 'one_row', Mock(return_value=record))
    assert client.get('/api/staff').status_code == 401
    with client.session_transaction() as s:
        assert 'staff_id' not in s
        assert 'account_type' not in s


def test_staff_list_does_not_select_password_hash(client, monkeypatch):
    sign_in_as_admin(client)
    monkeypatch.setattr(db, 'one_row', Mock(return_value={
        'staff_id': 1, 'staff_role': 'Library Administrator', 'is_active': True}))
    listing = Mock(return_value=[{'staff_id': 7, 'full_name': 'Test Staff'}])
    monkeypatch.setattr(staff, 'all_rows', listing)
    response = client.get('/api/staff')
    assert response.status_code == 200
    query = listing.call_args.args[0].lower()
    assert 'password' not in query
    assert 'select *' not in query
    assert 'password_hash' not in response.get_json()[0]


def test_staff_logout_revokes_access(client):
    sign_in_as_admin(client)
    response = client.post('/api/logout', headers={'X-CSRF-Token': 'test-csrf'})
    assert response.status_code == 200
    assert response.get_json()['csrf_token'] != 'test-csrf'
    assert client.get('/api/staff').status_code == 401


def test_staff_api_disables_caching(client):
    response = client.get('/api/session')
    assert response.headers['Cache-Control'] == 'no-store'
    assert response.headers['X-Content-Type-Options'] == 'nosniff'
    assert response.headers['X-Frame-Options'] == 'DENY'
