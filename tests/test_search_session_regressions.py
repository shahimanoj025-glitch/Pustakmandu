"""Regression coverage for numeric search and switching accounts without refresh."""
import pytest
pytest.importorskip('flask')
pytest.importorskip('pymysql')
from project import create_app
from project.routes import auth, member_portal, members, books, staff, public

@pytest.fixture
def client():
    app = create_app({'TESTING': True, 'SECRET_KEY': 'test-only-key'})
    return app.test_client()

@pytest.mark.parametrize('module,url,id_sql', [
    (members, '/api/members?q=44', 'm.member_id=%s'),
    (books, '/api/books?q=44', 'book_id=%s'),
    (staff, '/api/staff?q=44', 'staff_id=%s'),
])
def test_numeric_search_matches_exact_id(monkeypatch, client, module, url, id_sql):
    calls = []
    monkeypatch.setattr(module, 'all_rows', lambda query, params: calls.append((query, params)) or [])
    with client.session_transaction() as session:
        session.update(account_type='staff', staff_id=1, staff_role='Library Administrator')
    monkeypatch.setattr('project.security.one_row', lambda *args, **kwargs: {
        'staff_id': 1, 'is_active': True, 'staff_role': 'Library Administrator'})
    response = client.get(url)
    assert response.status_code == 200
    query, params = calls[0]
    assert id_sql in query
    assert params[0] == 44
    assert len(params) == query.count('%s')


def test_numeric_loan_search_is_exact(monkeypatch, client):
    from project.routes import loans
    calls = []
    monkeypatch.setattr(loans, 'all_rows', lambda sql, params: calls.append((sql, params)) or [])
    with client.session_transaction() as session:
        session.update(account_type='staff', staff_id=1, staff_role='Library Administrator')
    monkeypatch.setattr('project.security.one_row', lambda *args, **kwargs: {
        'staff_id': 1, 'is_active': True, 'staff_role': 'Library Administrator'})
    assert client.get('/api/loans?q=10').status_code == 200
    sql, params = calls[0]
    assert 'f.fine_id=%s' in sql and params == (10,)


def test_text_member_search_still_matches_names(monkeypatch, client):
    calls = []
    monkeypatch.setattr(members, 'all_rows', lambda sql, params: calls.append((sql, params)) or [])
    with client.session_transaction() as session:
        session.update(account_type='staff', staff_id=1, staff_role='Library Administrator')
    monkeypatch.setattr('project.security.one_row', lambda *args, **kwargs: {
        'staff_id': 1, 'is_active': True, 'staff_role': 'Library Administrator'})
    assert client.get('/api/members?q=Manoj').status_code == 200
    assert '%Manoj%' in calls[0][1]


def test_bad_staff_login_clears_previous_identity(monkeypatch, client):
    monkeypatch.setattr(auth, 'one_row', lambda *args: None)
    with client.session_transaction() as s:
        s.update(account_type='staff', staff_id=3, staff_role='Library Administrator', csrf_token='keep-csrf')
    response = client.post('/api/login', json={'email': 'other@example.com', 'password': 'bad'},
                           headers={'X-CSRF-Token': 'keep-csrf'})
    assert response.status_code == 401
    with client.session_transaction() as s:
        assert 'staff_id' not in s
        assert 'account_type' not in s
        assert s['csrf_token'] == 'keep-csrf'


def test_bad_member_login_clears_previous_identity(monkeypatch, client):
    monkeypatch.setattr(member_portal, 'one_row', lambda *args: None)
    with client.session_transaction() as s:
        s.update(account_type='member', member_id=44, csrf_token='keep-csrf')
    response = client.post('/api/member/login', json={'member_id': '45', 'password': 'wrong'},
                           headers={'X-CSRF-Token': 'keep-csrf'})
    assert response.status_code == 401
    with client.session_transaction() as s:
        assert 'member_id' not in s
        assert 'account_type' not in s
        assert s['csrf_token'] == 'keep-csrf'


def test_empty_staff_login_clears_existing_account(client):
    with client.session_transaction() as s:
        s.update(account_type='staff', staff_id=3, staff_role='Library Administrator', csrf_token='keep-csrf')
    response = client.post('/api/login', json={'email': '', 'password': ''},
                           headers={'X-CSRF-Token': 'keep-csrf'})
    assert response.status_code == 400
    with client.session_transaction() as s:
        assert 'staff_id' not in s and 'account_type' not in s


def test_malformed_member_login_clears_existing_account(client):
    with client.session_transaction() as s:
        s.update(account_type='member', member_id=44, csrf_token='keep-csrf')
    response = client.post('/api/member/login', json={'member_id': 'bad', 'password': ''},
                           headers={'X-CSRF-Token': 'keep-csrf'})
    assert response.status_code == 400
    with client.session_transaction() as s:
        assert 'member_id' not in s and 'account_type' not in s
