"""Route-level tests with mocked database calls; no live MySQL writes."""
from contextlib import contextmanager
from unittest.mock import Mock
import pytest
from flask import Flask, session
from project.routes import loans
from project.services import DomainError

@pytest.fixture
def app():
    app = Flask(__name__)
    app.secret_key = 'test-only'
    return app

def test_issue_book(app, monkeypatch):
    procedure = Mock(return_value=11)
    monkeypatch.setattr(loans, 'procedure_id', procedure)
    with app.test_request_context(json={'member_id': 2, 'book_id': 5}):
        response, status = loans.loan_issue.__wrapped__()
    assert status == 201
    assert response.json['id'] == 11
    procedure.assert_called_once_with('sp_issue_loan', (2, 5))

def test_return_book(app, monkeypatch):
    execute = Mock()
    monkeypatch.setattr(loans, 'execute', execute)
    with app.test_request_context():
        response = loans.loan_return.__wrapped__(11)
    execute.assert_called_once_with('CALL sp_return_loan(%s)', (11,))
    assert 'Return recorded' in response.json['message']

@pytest.mark.parametrize('status', ['paid', 'unpaid', 'overdue'])
def test_search_and_filter(app, monkeypatch, status):
    rows = Mock(return_value=[{'fine_id': 11}])
    monkeypatch.setattr(loans, 'all_rows', rows)
    with app.test_request_context('/?q=11&status='+status):
        response = loans.loans_list.__wrapped__()
    sql, params = rows.call_args.args
    assert 'f.fine_id=%s' in sql
    assert params == (11,)
    assert {'paid': "f.fine_status = 'Paid'", 'unpaid': "f.fine_status = 'Unpaid'", 'overdue': 'CURRENT_DATE > DATE_ADD'}[status] in sql
    assert response.json == [{'fine_id': 11}]

@pytest.mark.parametrize('fine,allowed', [({'fine_amount':80,'fine_status':'Unpaid','is_returned':True}, True), ({'fine_amount':80,'fine_status':'Paid','is_returned':True}, False), ({'fine_amount':0,'fine_status':'No fine','is_returned':True}, False), (None, False)])
def test_payment(app, monkeypatch, fine, allowed):
    conn = Mock()
    conn.execute.return_value.fetchone.return_value = fine
    @contextmanager
    def connect():
        yield conn
    monkeypatch.setattr(loans, 'connect', connect)
    with app.test_request_context():
        session['staff_id'] = 5
        if allowed:
            response = loans.loan_pay.__wrapped__(11)
            assert 'Payment recorded' in response.json['message']
            conn.execute.assert_any_call('CALL sp_pay_fine(%s)', (11,))
            sql, params = conn.execute.call_args.args
            assert 'INSERT INTO `FinePaymentHistory`' in sql
            assert params == (11, 80, 5)
        else:
            with pytest.raises(DomainError, match='no unpaid fine'):
                loans.loan_pay.__wrapped__(11)
            assert conn.execute.call_count == 1
