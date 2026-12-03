"""Book Management route and domain tests using simulated database responses."""
from contextlib import contextmanager
from datetime import date
import pytest
from flask import Flask
from project.routes import books as routes
from project.services import DomainError
from project.domain import BookManagement

class FakeConnection:
    def __init__(self, exists=True, duplicate=False, history=False, featured=False, open_loans=0):
        self.exists, self.duplicate = exists, duplicate
        self.history, self.featured, self.open_loans = history, featured, open_loans
        self.queries = []
    def execute(self, sql, params=()):
        self.queries.append((sql, params))
        result = None
        if sql.startswith('SELECT book_id FROM `Book` WHERE LOWER'):
            result = {'book_id': 9} if self.duplicate else None
        elif sql.startswith('SELECT book_id FROM'):
            result = {'book_id': params[0]} if self.exists else None
        elif sql.startswith('SELECT count(*)'):
            result = {'n': self.open_loans}
        elif sql.startswith('SELECT fine_id'):
            result = {'fine_id': 1} if self.history else None
        elif sql.startswith('SELECT event_id'):
            result = {'event_id': 1} if self.featured else None
        elif sql.startswith('INSERT'):
            result = {'book_id': 51}
        class Cursor:
            def fetchone(self):
                return result
        return Cursor()

@pytest.fixture
def app():
    return Flask(__name__)

@pytest.fixture
def payload():
    return dict(isbn='9780132350882', title='Test Book', author='Robert Martin', total_copies=3, catalogued_on=date.today().isoformat(), category='Technology')

def install(monkeypatch, fake):
    @contextmanager
    def connect():
        yield fake
    monkeypatch.setattr(routes, 'connect', connect)

def test_add_returns_generated_id_and_active_default(app, monkeypatch, payload):
    fake = FakeConnection()
    install(monkeypatch, fake)
    with app.test_request_context('/api/books', method='POST', json=payload):
        response, status = routes.book_add.__wrapped__()
    assert status == 201
    assert response.json['id'] == 51
    assert 'TRUE) RETURNING book_id' in fake.queries[-1][0]

def test_duplicate_title(app, monkeypatch, payload):
    fake = FakeConnection(duplicate=True)
    install(monkeypatch, fake)
    with app.test_request_context('/api/books', method='POST', json=payload):
        with pytest.raises(DomainError) as error:
            routes.book_add.__wrapped__()
    assert error.value.status == 409
    assert not any(q.startswith('INSERT') for q, _ in fake.queries)

@pytest.mark.parametrize('exists', [True, False])
def test_get_id(app, monkeypatch, exists):
    def one(sql, params):
        assert params == (44,)
        return {'book_id': 44} if exists else None
    monkeypatch.setattr(routes, 'one_row', one)
    with app.test_request_context('/api/books/44'):
        if exists:
            assert routes.book_get.__wrapped__(44).json['book_id'] == 44
        else:
            with pytest.raises(DomainError) as error:
                routes.book_get.__wrapped__(44)
            assert error.value.status == 404

@pytest.mark.parametrize('value', ['-1', 'abc', '1.5'])
def test_invalid_id_route(app, value):
    app.register_blueprint(routes.bp)
    assert app.test_client().get('/api/books/' + value).status_code == 404

@pytest.mark.parametrize('status, expected', [('active', True), ('inactive', False)])
def test_status_filter(app, monkeypatch, status, expected):
    def rows(sql, params):
        assert 'is_active=%s' in sql
        assert params == (expected,)
        return []
    monkeypatch.setattr(routes, 'all_rows', rows)
    with app.test_request_context('/api/books?status=' + status):
        assert routes.books_list.__wrapped__().json == []

def test_archive_calls_procedure(app, monkeypatch):
    calls = []
    monkeypatch.setattr(routes, 'execute', lambda sql, params: calls.append((sql, params)))
    with app.test_request_context('/api/books/44', method='DELETE'):
        assert 'archived' in routes.book_deactivate.__wrapped__(44).json['message']
    assert calls == [('CALL sp_deactivate_book(%s)', (44,))]

@pytest.mark.parametrize('count', [0, 1])
def test_activate(app, monkeypatch, count):
    def execute(sql, params):
        assert 'SET is_active=TRUE' in sql
        assert params == (44,)
        return count
    monkeypatch.setattr(routes, 'execute', execute)
    with app.test_request_context('/api/books/44/activate', method='POST'):
        if count:
            assert routes.book_activate.__wrapped__(44).json['message'] == 'Book activated.'
        else:
            with pytest.raises(DomainError) as error:
                routes.book_activate.__wrapped__(44)
            assert error.value.status == 404

@pytest.mark.parametrize('exists,history,featured,status', [(True,False,False,200),(False,False,False,404),(True,True,False,409),(True,False,True,409)])
def test_permanent_delete(app, monkeypatch, exists, history, featured, status):
    fake = FakeConnection(exists=exists, history=history, featured=featured)
    install(monkeypatch, fake)
    with app.test_request_context('/api/books/44/permanent', method='DELETE'):
        if status == 200:
            assert 'deleted permanently' in routes.book_delete.__wrapped__(44).json['message']
        else:
            with pytest.raises(DomainError) as error:
                routes.book_delete.__wrapped__(44)
            assert error.value.status == status
    assert any(q.startswith('DELETE') for q, _ in fake.queries) == (status == 200)

@pytest.mark.parametrize('copies,allowed', [(1,False),(2,True),(3,True)])
def test_edit_stock(app, monkeypatch, payload, copies, allowed):
    fake = FakeConnection(open_loans=2)
    install(monkeypatch, fake)
    payload['total_copies'] = copies
    with app.test_request_context('/api/books/44', method='PUT', json=payload):
        if allowed:
            assert routes.book_edit.__wrapped__(44).json['message'] == 'Book updated.'
        else:
            with pytest.raises(DomainError, match='below current open loans'):
                routes.book_edit.__wrapped__(44)
    assert any(q.startswith('UPDATE') for q, _ in fake.queries) == allowed

@pytest.mark.parametrize('query,fragment,params', [('q=44','book_id=%s',(44,)),('q=Clean','title LIKE %s',('%Clean%',)*4),('category=Fiction','category=%s',('Fiction',)),('status=available','available_copies>0 AND is_active=TRUE',())])
def test_search_filters(app, monkeypatch, query, fragment, params):
    def rows(sql, actual):
        assert fragment in sql
        assert actual == params
        assert sql.endswith('ORDER BY book_id DESC')
        return []
    monkeypatch.setattr(routes, 'all_rows', rows)
    with app.test_request_context('/api/books?' + query):
        assert routes.books_list.__wrapped__().json == []

@pytest.mark.parametrize('total,borrowed,expected', [(0,0,True),(1,2,False),(2,2,True),(3,2,True),(-1,0,False),(3,-1,False),(1.5,0,False)])
def test_allowed_total_copies(total, borrowed, expected):
    assert BookManagement.allowed_total_copies(total, borrowed) is expected

@pytest.mark.parametrize('total,loans,expected', [(0,0,0),(5,0,5),(5,2,3),(5,5,0),(2,5,0)])
def test_available_copies(total, loans, expected):
    assert BookManagement.available_copies(total, loans) == expected
