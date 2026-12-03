"""Check Fine Delete safeguards without connecting to a live MySQL server."""
from contextlib import contextmanager

import pytest

pytest.importorskip('flask')
pytest.importorskip('pymysql')
from flask import Flask

from project.routes import loans as loan_routes
from project.services import DomainError


class FakeConnection:
    def __init__(self, loan=None, payment=False, audit=False):
        self.loan = loan
        self.payment = payment
        self.audit = audit
        self.queries = []

    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        result = None
        if 'FROM `Fine`' in sql and sql.startswith('SELECT'):
            result = self.loan
        elif 'FROM `FinePaymentHistory`' in sql and self.payment:
            result = {'fine_id': params[0]}
        elif 'FROM `FineEditAudit`' in sql and self.audit:
            result = {'fine_id': params[0]}

        class Cursor:
            def fetchone(self):
                return result
        return Cursor()


def context(monkeypatch, fake):
    @contextmanager
    def fake_connect():
        yield fake
    monkeypatch.setattr(loan_routes, 'connect', fake_connect)
    app = Flask(__name__)
    return app.test_request_context('/api/loans/7/permanent', method='DELETE')


def no_fine(returned=True, status='No fine', amount=0):
    return {'is_returned': returned, 'fine_status': status, 'fine_amount': amount}


def deletes(fake):
    return [q for q, params in fake.queries if q.startswith('DELETE')]


def test_delete_returned_record_with_no_history(monkeypatch):
    fake = FakeConnection(loan=no_fine())
    with context(monkeypatch, fake):
        response = loan_routes.loan_delete.__wrapped__(7)
    assert 'deleted permanently' in response.json['message']
    assert fake.queries[-1] == ('DELETE FROM `Fine` WHERE fine_id=%s', (7,))


@pytest.mark.parametrize('loan,message', [
    (None, 'not found'),
    (no_fine(returned=False), 'Return this book'),
    (no_fine(status='Unpaid', amount=5), 'fine or payment'),
    (no_fine(status='Paid', amount=5), 'fine or payment'),
])
def test_blocks_missing_open_and_fined_records(monkeypatch, loan, message):
    fake = FakeConnection(loan=loan)
    with context(monkeypatch, fake):
        with pytest.raises(DomainError, match=message):
            loan_routes.loan_delete.__wrapped__(7)
    assert not deletes(fake)


@pytest.mark.parametrize('history', ['payment', 'audit'])
def test_preserves_history(monkeypatch, history):
    fake = FakeConnection(loan=no_fine(), **{history: True})
    with context(monkeypatch, fake):
        with pytest.raises(DomainError, match='history') as error:
            loan_routes.loan_delete.__wrapped__(7)
    assert error.value.status == 409
    assert not deletes(fake)
