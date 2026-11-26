"""Check permanent event deletion and preservation of registrations."""
from contextlib import contextmanager

import pytest

pytest.importorskip('flask')
pytest.importorskip('pymysql')
from flask import Flask

from project.routes import events as event_routes
from project.services import DomainError


class FakeConnection:
    def __init__(self, exists=True, has_registrations=False):
        self.exists = exists
        self.has_registrations = has_registrations
        self.queries = []

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        result = None
        if sql.startswith('SELECT event_id FROM'):
            result = {'event_id': params[0]} if self.exists else None
        elif sql.startswith('SELECT registration_id FROM'):
            result = {'registration_id': 1} if self.has_registrations else None

        class Cursor:
            def fetchone(self):
                return result

        return Cursor()


def request_context(monkeypatch, fake):
    @contextmanager
    def fake_connect():
        yield fake

    monkeypatch.setattr(event_routes, 'connect', fake_connect)
    app = Flask(__name__)
    return app.test_request_context('/api/events/5/permanent', method='DELETE')


def test_event_without_registrations_can_be_deleted(monkeypatch):
    fake = FakeConnection()
    with request_context(monkeypatch, fake):
        response = event_routes.event_delete.__wrapped__(5)
    assert response.json['message'] == 'Event deleted permanently.'
    assert fake.queries[-1] == ('DELETE FROM `EventM` WHERE event_id=%s', (5,))


def test_registered_event_cannot_be_deleted(monkeypatch):
    fake = FakeConnection(has_registrations=True)
    with request_context(monkeypatch, fake):
        with pytest.raises(DomainError, match='registration history') as error:
            event_routes.event_delete.__wrapped__(5)
    assert error.value.status == 409
    assert not any(q.startswith('DELETE') for q, _ in fake.queries)


def test_missing_event_returns_404(monkeypatch):
    fake = FakeConnection(exists=False)
    with request_context(monkeypatch, fake):
        with pytest.raises(DomainError, match='Event not found') as error:
            event_routes.event_delete.__wrapped__(5)
    assert error.value.status == 404
    assert not any(q.startswith('DELETE') for q, _ in fake.queries)
