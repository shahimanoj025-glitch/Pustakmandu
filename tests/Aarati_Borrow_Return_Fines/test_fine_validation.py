"""Check invalid loan requests are rejected before database access."""
from datetime import date, timedelta
from unittest.mock import Mock
import pytest
from flask import Flask
from project.routes import loans
from project.services import DomainError

@pytest.fixture
def app():
    return Flask(__name__)

@pytest.mark.parametrize('field', ['member_id', 'book_id'])
@pytest.mark.parametrize('value', [0, -1, 'abc', 1.5, '', None, True])
def test_invalid_issue_id(app, monkeypatch, field, value):
    procedure = Mock()
    monkeypatch.setattr(loans, 'procedure_id', procedure)
    data = {'member_id': 2, 'book_id': 5}
    data[field] = value
    with app.test_request_context(json=data):
        with pytest.raises(DomainError):
            loans.loan_issue.__wrapped__()
    procedure.assert_not_called()

@pytest.mark.parametrize('borrowed,returned,message', [
    ('2026-02-30', None, 'valid YYYY-MM-DD'),
    ('2020-01-01', 'bad-date', 'valid YYYY-MM-DD'),
    ('2020-01-02', '2020-01-01', 'before borrow date'),
    ((date.today()+timedelta(days=1)).isoformat(), None, 'future'),
    ('2020-01-01', (date.today()+timedelta(days=1)).isoformat(), 'future'),
])
def test_invalid_edit_dates(app, monkeypatch, borrowed, returned, message):
    connect = Mock()
    monkeypatch.setattr(loans, 'connect', connect)
    data = {'member_id': 2, 'book_id': 5, 'borrow_date': borrowed, 'return_date': returned}
    with app.test_request_context(json=data):
        with pytest.raises(DomainError, match=message):
            loans.edit_loan.__wrapped__(11)
    connect.assert_not_called()

def test_invalid_filter_date_order(app, monkeypatch):
    rows = Mock()
    monkeypatch.setattr(loans, 'all_rows', rows)
    with app.test_request_context('/?from=2020-02-01&to=2020-01-01'):
        with pytest.raises(DomainError, match='From date must not be after To date'):
            loans.loans_list.__wrapped__()
    rows.assert_not_called()
