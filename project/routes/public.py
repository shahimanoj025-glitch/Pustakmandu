# FILE GUIDE: Public endpoints: catalogue and event discovery/registration.
"""Public catalogue and event endpoints (no staff login required)."""

from flask import Blueprint, jsonify, request

from ..db import all_rows, one_row, procedure_id
from ..services import person_name, valid_email

bp = Blueprint('public', __name__)


# PURPOSE: Handle public event list for this component.
@bp.get('/api/public/events')
def public_event_list():
    """Return upcoming active events and their remaining places."""
    sql = '''
        SELECT event_id, event_title, event_date, capacity, remaining_places
        FROM event_availability
        WHERE is_active = TRUE AND event_date >= CURRENT_DATE
        ORDER BY event_date, event_id
    '''
    return jsonify(all_rows(sql))


# PURPOSE: Handle public register for this component.
@bp.post('/api/public/events/<int:event_id>/register')
def public_register(event_id):
    """Allow visitors to register for an event without a member account."""
    data = request.get_json(silent=True) or {}
    email = valid_email(data.get('email'))
    name = person_name(data.get('name'), 'Name')

    # Visitors have no member ID. Member registration uses a separate endpoint.
    registration_id = procedure_id(
        'sp_register_event',
        (event_id, None, name, email),
    )
    return jsonify(id=registration_id, message='Registration successful.'), 201


# PURPOSE: Handle public books for this component.
@bp.get('/api/public/books')
def public_books():
    """Return active books with current available-copy counts.

    An empty search shows the full catalogue, up to 120 books.
    This route must appear in `python -m flask --app run.py routes`.
    """
    query = (request.args.get('q') or '').strip()[:100]
    pattern = f'%{query}%'

    sql = '''
        SELECT book_id, isbn, title, author, total_copies, available_copies
        FROM book_availability
        WHERE is_active = TRUE
          AND (%s = '' OR title LIKE %s OR author LIKE %s OR isbn LIKE %s OR CAST(book_id AS CHAR) LIKE %s)
        ORDER BY title
        LIMIT 120
    '''
    return jsonify(all_rows(sql, (query, pattern, pattern, pattern, pattern)))


# PURPOSE: Handle public book details for this component.
@bp.get('/api/public/books/<int:book_id>')
def public_book_details(book_id):
    """Return one active book or a 404 response if it is unavailable."""
    sql = '''
        SELECT book_id, isbn, title, author, total_copies, available_copies
        FROM book_availability
        WHERE book_id = %s AND is_active = TRUE
    '''
    book = one_row(sql, (book_id,))

    if not book:
        return jsonify(error='Book not found.'), 404

    return jsonify(book)
