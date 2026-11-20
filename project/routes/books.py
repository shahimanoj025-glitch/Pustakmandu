# FILE GUIDE: Sandhya - Book Management endpoints: catalogue search, updates, and archive controls.
from flask import Blueprint, jsonify, request
from ..db import all_rows, one_row, execute, connect
from ..security import module_required
from ..services import clean_book, DomainError
from ..domain import BookManagement

bp = Blueprint('books', __name__)
SELECT = 'SELECT * FROM book_availability'

# PURPOSE: Handle books list for this component.
@bp.get('/api/books')
@module_required('books')
def books_list():
    """Books list."""
    q = (request.args.get('q') or '').strip()[:100]
    status = (request.args.get('status') or '').strip()
    category = (request.args.get('category') or '').strip()
    sql = SELECT + ' WHERE 1=1'
    params = []
    # Numeric terms match book IDs exactly, not partial ISBN/date/copy values.
    if q.isdecimal():
        sql += ' AND book_id=%s'; params.append(int(q))
    elif q:
        sql += ' AND (title LIKE %s OR author LIKE %s OR isbn LIKE %s OR category LIKE %s)'
        params.extend(['%'+q+'%']*4)
    if category:
        sql += ' AND category=%s'; params.append(category)
    if status in ('active','inactive'):
        sql += ' AND is_active=%s'; params.append(status=='active')
    if status == 'available': sql += ' AND available_copies>0 AND is_active=TRUE'
    sql += ' ORDER BY book_id DESC'
    return jsonify(all_rows(sql, tuple(params)))

# PURPOSE: Handle book get for this component.
@bp.get('/api/books/<int:book_id>')
@module_required('books')
def book_get(book_id):
    """Book get."""
    row=one_row(SELECT+' WHERE book_id=%s',(book_id,))
    if not row: raise DomainError('Book not found.',404)
    return jsonify(row)

# PURPOSE: Handle ensure unique title for this component.
def ensure_unique_title(conn, title, exclude_id=None):
    """Reject duplicate titles, ignoring case and surrounding spaces."""
    sql = 'SELECT book_id FROM `Book` WHERE LOWER(TRIM(title))=LOWER(%s)'
    params = [title.strip()]
    if exclude_id is not None:
        sql += ' AND book_id<>%s'
        params.append(exclude_id)
    if conn.execute(sql + ' LIMIT 1', tuple(params)).fetchone():
        raise DomainError('A book with this title already exists.', 409)


# PURPOSE: Handle book add for this component.
@bp.post('/api/books')
@module_required('books')
def book_add():
    """Book add."""
    b=clean_book(request.get_json(silent=True) or {})
    with connect() as conn:
        ensure_unique_title(conn, b['title'])
        row=conn.execute('INSERT INTO `Book` (isbn,title,author,total_copies,catalogued_on,category,is_active) VALUES (%s,%s,%s,%s,%s,%s,TRUE) RETURNING book_id',
          (b['isbn'],b['title'],b['author'],b['total_copies'],b['catalogued_on'],b['category'])).fetchone()
    return jsonify(id=row['book_id'], message='Book added.'),201

# PURPOSE: Handle book edit for this component.
@bp.put('/api/books/<int:book_id>')
@module_required('books')
def book_edit(book_id):
    """Book edit."""
    b=clean_book(request.get_json(silent=True) or {})
    with connect() as conn:
        row=conn.execute('SELECT book_id FROM `Book` WHERE book_id=%s FOR UPDATE',(book_id,)).fetchone()
        if not row: raise DomainError('Book not found.',404)
        ensure_unique_title(conn, b['title'], book_id)
        open_count=conn.execute('SELECT count(*) AS n FROM `Fine` WHERE book_id=%s AND NOT is_returned',(book_id,)).fetchone()['n']
        if not BookManagement.allowed_total_copies(b['total_copies'], open_count): raise DomainError('Total copies cannot be below current open loans.')
        conn.execute('UPDATE `Book` SET isbn=%s,title=%s,author=%s,total_copies=%s,catalogued_on=%s,category=%s WHERE book_id=%s',
          (b['isbn'],b['title'],b['author'],b['total_copies'],b['catalogued_on'],b['category'],book_id))
    return jsonify(message='Book updated.')

# PURPOSE: Handle book deactivate for this component.
@bp.delete('/api/books/<int:book_id>')
@module_required('books')
def book_deactivate(book_id):
    """Book deactivate."""
    execute('CALL sp_deactivate_book(%s)',(book_id,))
    return jsonify(message='Book archived. It remains in library history.')

# PURPOSE: Handle book activate for this component.
@bp.post('/api/books/<int:book_id>/activate')
@module_required('books')
def book_activate(book_id):
    """Book activate."""
    if not execute('UPDATE `Book` SET is_active=TRUE WHERE book_id=%s',(book_id,)):
        raise DomainError('Book not found.',404)
    return jsonify(message='Book activated.')


# PURPOSE: Handle book delete for this component.
@bp.delete('/api/books/<int:book_id>/permanent')
@module_required('books')
def book_delete(book_id):
    """Delete only unused books; otherwise archive to preserve history."""
    with connect() as conn:
        row = conn.execute('SELECT book_id FROM `Book` WHERE book_id=%s FOR UPDATE', (book_id,)).fetchone()
        if not row:
            raise DomainError('Book not found.', 404)
        history = conn.execute('SELECT fine_id FROM `Fine` WHERE book_id=%s LIMIT 1', (book_id,)).fetchone()
        featured = conn.execute('SELECT event_id FROM `EventM` WHERE book_id=%s LIMIT 1', (book_id,)).fetchone()
        if history or featured:
            raise DomainError('Cannot delete a book used in loans or events. Archive it instead.', 409)
        conn.execute('DELETE FROM `Book` WHERE book_id=%s', (book_id,))
    return jsonify(message='Unused book deleted permanently.')
