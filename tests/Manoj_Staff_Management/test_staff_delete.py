"""Check Staff Delete permissions and linked-record safeguards without live MySQL."""
from contextlib import contextmanager

import pytest

flask = pytest.importorskip('flask')
pytest.importorskip('pymysql')
from flask import Flask, session

from project.routes import staff as staff_routes
from project.services import DomainError


class FakeConnection:
    """Record queries and simulate the staff row and linked history."""

    def __init__(self, role='Librarian', referenced=False):
        self.role = role
        self.referenced = referenced
        self.queries = []

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        value = None
        if sql.startswith('SELECT staff_role'):
            value = {'staff_role': self.role} if self.role else None
        elif sql.startswith('SELECT 1') and self.referenced:
            value = {'1': 1}

        class Result:
            def fetchone(self):
                return value
        return Result()


def context(fake, monkeypatch, staff_id=1):
    @contextmanager
    def connect():
        yield fake

    monkeypatch.setattr(staff_routes, 'connect', connect)
    app = Flask(__name__)
    app.secret_key = 'test-secret'
    return app.test_request_context('/api/staff/2/permanent', method='DELETE')


def test_delete_unused_staff(monkeypatch):
    fake = FakeConnection()
    with context(fake, monkeypatch):
        session['staff_id'] = 1
        response = staff_routes.staff_delete.__wrapped__(2)
    assert 'deleted permanently' in response.json['message']
    assert fake.queries[-1] == ('DELETE FROM `Staff` WHERE staff_id=%s', (2,))


def test_delete_referenced_staff_is_rejected(monkeypatch):
    fake = FakeConnection(referenced=True)
    with context(fake, monkeypatch):
        session['staff_id'] = 1
        with pytest.raises(DomainError, match='Deactivate') as exc:
            staff_routes.staff_delete.__wrapped__(2)
    assert exc.value.status == 409
    assert not any(sql.startswith('DELETE') for sql, _ in fake.queries)


def test_delete_administrator_is_rejected(monkeypatch):
    fake = FakeConnection(role='Library Administrator')
    with context(fake, monkeypatch):
        session['staff_id'] = 1
        with pytest.raises(DomainError, match='Administrator accounts') as exc:
            staff_routes.staff_delete.__wrapped__(2)
    assert exc.value.status == 403
    assert not any(sql.startswith('DELETE') for sql, _ in fake.queries)


def test_delete_own_staff_account_is_rejected(monkeypatch):
    fake = FakeConnection()
    with context(fake, monkeypatch):
        session['staff_id'] = 2
        with pytest.raises(DomainError, match='own account') as exc:
            staff_routes.staff_delete.__wrapped__(2)
    assert exc.value.status == 403
    assert not fake.queries
