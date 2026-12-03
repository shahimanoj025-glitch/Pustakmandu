"""Staff route and domain tests using simulated database responses, not live SQL."""
from datetime import date
import pytest
from flask import Flask, jsonify
from project import db
from project.routes import staff
from project.services import DomainError
from project.domain import StaffManagement
from project.security import hash_password, verify_password

BASE = dict(full_name='Test Staff', email='staff@example.com',
            staff_role='Librarian', hire_date=date.today().isoformat(),
            password='ExamplePass123!')

@pytest.fixture
def client(monkeypatch):
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY='test-only')
    app.register_blueprint(staff.bp)
    app.register_error_handler(DomainError, lambda e: (jsonify(error=str(e)), e.status))
    # Test the route's actual authorization wrappers; simulate account lookup.
    monkeypatch.setattr(db, 'one_row', lambda *a: dict(staff_id=1, staff_role='Library Administrator', is_active=True))
    with app.test_client() as c:
        with c.session_transaction() as s:
            s.update(account_type='staff', staff_id=1, staff_role='Library Administrator')
        yield c

def test_add_staff_hashes_password(client, monkeypatch):
    calls = []
    def execute(sql, params, **kwargs):
        calls.append((sql, params))
        return {'staff_id': 51}
    monkeypatch.setattr(staff, 'execute', execute)
    response = client.post('/api/staff', json=BASE)
    assert response.status_code == 201
    assert response.json['id'] == 51
    assert 'INSERT' in calls[0][0]
    hashed = calls[0][1][-1]
    assert hashed != BASE['password']
    assert verify_password(hashed, BASE['password'])

def test_add_admin_rejected(client, monkeypatch):
    monkeypatch.setattr(staff, 'execute', lambda *a, **k: pytest.fail('Unexpected write'))
    assert client.post('/api/staff', json={**BASE, 'staff_role':'Library Administrator'}).status_code == 403

def test_edit_without_password(client, monkeypatch):
    monkeypatch.setattr(staff, 'one_row', lambda *a: {'staff_role':'Librarian'})
    calls = []
    monkeypatch.setattr(staff, 'execute', lambda sql, params: calls.append((sql, params)) or 1)
    assert client.put('/api/staff/2', json={**BASE, 'password':''}).status_code == 200
    assert 'password_hash' not in calls[0][0]
    assert calls[0][1][-1] == 2

def test_edit_admin_escalation_rejected(client, monkeypatch):
    monkeypatch.setattr(staff, 'one_row', lambda *a: {'staff_role':'Librarian'})
    monkeypatch.setattr(staff, 'execute', lambda *a, **k: pytest.fail('Unexpected write'))
    assert client.put('/api/staff/2', json={**BASE, 'staff_role':'Library Administrator'}).status_code == 403

@pytest.mark.parametrize('query,expected', [('q=44',(44,)), ('q=Test',('%Test%','%Test%')), ('role=Librarian&status=inactive',('Librarian',False))])
def test_staff_search_filters(client, monkeypatch, query, expected):
    calls = []
    monkeypatch.setattr(staff, 'all_rows', lambda sql, params: calls.append((sql,params)) or [])
    assert client.get('/api/staff?'+query).status_code == 200
    assert calls[0][1] == expected
    assert 'password_hash' not in calls[0][0]

def test_staff_get_missing(client, monkeypatch):
    monkeypatch.setattr(staff, 'one_row', lambda *a: None)
    assert client.get('/api/staff/999999').status_code == 404

@pytest.mark.parametrize('identifier', ['abc','1.5','-1'])
def test_staff_invalid_route_id(client, identifier):
    assert client.get('/api/staff/'+identifier).status_code == 404

def test_staff_self_deactivation(client, monkeypatch):
    monkeypatch.setattr(staff, 'execute', lambda *a: pytest.fail('Unexpected write'))
    assert client.delete('/api/staff/1').status_code == 400

def test_staff_deactivation(client, monkeypatch):
    calls = []
    monkeypatch.setattr(staff, 'execute', lambda sql, params: calls.append((sql,params)) or 1)
    assert client.delete('/api/staff/2').status_code == 200
    assert 'sp_deactivate_staff' in calls[0][0]
    assert calls[0][1] == (2,)

def test_staff_activation(client, monkeypatch):
    calls = []
    monkeypatch.setattr(staff, 'execute', lambda sql, params: calls.append((sql,params)) or 1)
    assert client.post('/api/staff/2/activate').status_code == 200
    assert 'is_active=TRUE' in calls[0][0]
    assert calls[0][1] == (2,)

def test_non_admin_denied(client, monkeypatch):
    monkeypatch.setattr(db, 'one_row', lambda *a: dict(staff_id=1, staff_role='Librarian', is_active=True))
    monkeypatch.setattr(staff, 'all_rows', lambda *a: pytest.fail('Unexpected data access'))
    assert client.get('/api/staff').status_code == 403

def test_inactive_staff_denied(client, monkeypatch):
    monkeypatch.setattr(db, 'one_row', lambda *a: dict(staff_id=1, staff_role='Library Administrator', is_active=False))
    assert client.get('/api/staff').status_code == 401

def test_anonymous_denied(client):
    with client.session_transaction() as s:
        s.clear()
    assert client.get('/api/staff').status_code == 401

def test_staff_domain_permissions():
    assert StaffManagement.may_manage_staff('Library Administrator')
    assert not StaffManagement.may_manage_staff('Librarian')
    assert not StaffManagement.may_deactivate(1,1)
    assert StaffManagement.may_deactivate(1,2)

def test_password_verification():
    hashed = hash_password(BASE['password'])
    assert hashed != BASE['password']
    assert verify_password(hashed, BASE['password'])
    assert not verify_password(hashed, 'incorrect-password')
