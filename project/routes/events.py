# FILE GUIDE: Sudharshan - Event Management: events, registration, capacity and cancellations.
from flask import Blueprint, jsonify, request
from ..db import all_rows, one_row, execute, connect
from ..security import module_required
from ..services import clean_event, DomainError
from ..domain import EventManagement

bp = Blueprint('events', __name__)

# PURPOSE: Handle events list for this component.
@bp.get('/api/events')
@module_required('events')
def events_list():
    """Events list."""
    q=(request.args.get('q') or '').strip()[:100]
    status=(request.args.get('status') or '').strip()
    sql='''SELECT e.*,s.full_name AS organiser_name,b.title AS featured_book
       FROM event_availability e JOIN `Staff` s ON e.staff_id=s.staff_id
       LEFT JOIN `Book` b ON e.book_id=b.book_id
       WHERE (%s='' OR e.event_title LIKE %s)'''
    p=[q,'%'+q+'%']
    if status in ('active','inactive'):
        sql+=' AND e.is_active=%s';p.append(status=='active')
    elif status=='upcoming': sql+=' AND e.event_date>=CURRENT_DATE AND e.is_active=TRUE'
    elif status=='completed': sql+=' AND e.event_date<CURRENT_DATE AND e.is_active=TRUE'
    sql+=' ORDER BY e.event_date DESC,e.event_id DESC'
    return jsonify(all_rows(sql,tuple(p)))

# PURPOSE: Handle event options for this component.
@bp.get('/api/events/options')
@module_required('events')
def event_options():
    """Active staff and books for the event form; keep their primary keys unchanged."""
    staff = all_rows('SELECT staff_id AS id, full_name AS name FROM `Staff` WHERE is_active=TRUE ORDER BY full_name')
    books = all_rows('SELECT book_id AS id, title AS name FROM `Book` WHERE is_active=TRUE ORDER BY title')
    return jsonify(staff=staff, books=books)


# PURPOSE: Handle event get for this component.
@bp.get('/api/events/<int:event_id>')
@module_required('events')
def event_get(event_id):
    """Event get."""
    row=one_row('SELECT * FROM event_availability WHERE event_id=%s',(event_id,))
    if not row: raise DomainError('Event not found.',404)
    return jsonify(row)

# PURPOSE: Handle validate references for this component.
def validate_references(conn, d):
    """Validate references."""
    staff=conn.execute('SELECT is_active FROM `Staff` WHERE staff_id=%s',(d['staff_id'],)).fetchone()
    if not staff or not staff['is_active']: raise DomainError('Choose an active event organiser.')
    if d['book_id'] is not None:
        book=conn.execute('SELECT is_active FROM `Book` WHERE book_id=%s',(d['book_id'],)).fetchone()
        if not book or not book['is_active']: raise DomainError('Featured book must be active.')

# PURPOSE: Handle ensure unique event for this component.
def ensure_unique_event(conn, title, event_date, exclude_id=None):
    sql = 'SELECT event_id FROM `EventM` WHERE LOWER(TRIM(event_title))=LOWER(%s) AND event_date=%s'
    params = [title.strip(), event_date]
    if exclude_id is not None:
        sql += ' AND event_id<>%s'
        params.append(exclude_id)
    if conn.execute(sql + ' LIMIT 1', tuple(params)).fetchone():
        raise DomainError('An event with this title and date already exists.', 409)


# PURPOSE: Handle event add for this component.
@bp.post('/api/events')
@module_required('events')
def event_add():
    """Event add."""
    d=clean_event(request.get_json(silent=True) or {})
    with connect() as conn:
        validate_references(conn,d)
        ensure_unique_event(conn,d['event_title'],d['event_date'])
        row=conn.execute('INSERT INTO `EventM`(staff_id,book_id,event_title,event_date,capacity,is_active) VALUES(%s,%s,%s,%s,%s,TRUE) RETURNING event_id',
           (d['staff_id'],d['book_id'],d['event_title'],d['event_date'],d['capacity'])).fetchone()
    return jsonify(id=row['event_id'],message='Event created.'),201

# PURPOSE: Handle event edit for this component.
@bp.put('/api/events/<int:event_id>')
@module_required('events')
def event_edit(event_id):
    """Event edit."""
    d=clean_event(request.get_json(silent=True) or {})
    with connect() as conn:
        row=conn.execute('SELECT event_id FROM `EventM` WHERE event_id=%s FOR UPDATE',(event_id,)).fetchone()
        if not row: raise DomainError('Event not found.',404)
        booked=conn.execute('SELECT count(*) AS n FROM `EventR` WHERE event_id=%s AND NOT is_cancelled',(event_id,)).fetchone()['n']
        if not EventManagement.capacity_valid(d['capacity'], booked): raise DomainError('Capacity cannot be less than active registrations.')
        validate_references(conn,d)
        ensure_unique_event(conn,d['event_title'],d['event_date'],event_id)
        conn.execute('UPDATE `EventM` SET staff_id=%s,book_id=%s,event_title=%s,event_date=%s,capacity=%s WHERE event_id=%s',
           (d['staff_id'],d['book_id'],d['event_title'],d['event_date'],d['capacity'],event_id))
    return jsonify(message='Event updated.')

# PURPOSE: Handle event cancel for this component.
@bp.delete('/api/events/<int:event_id>')
@module_required('events')
def event_cancel(event_id):
    """Event cancel."""
    execute('CALL sp_cancel_event(%s)',(event_id,))
    return jsonify(message='Event cancelled (history retained).')

# PURPOSE: Delete an event permanently only when it has no registrations.
@bp.delete('/api/events/<int:event_id>/permanent')
@module_required('events')
def event_delete(event_id):
    """Delete an unused event; keep events with registration history."""
    with connect() as conn:
        # Lock the event while checking its registration history.
        event = conn.execute(
            'SELECT event_id FROM `EventM` WHERE event_id=%s FOR UPDATE',
            (event_id,),
        ).fetchone()
        if not event:
            raise DomainError('Event not found.', 404)

        # Cancelled registrations count as history and must also be retained.
        registration = conn.execute(
            'SELECT registration_id FROM `EventR` WHERE event_id=%s LIMIT 1',
            (event_id,),
        ).fetchone()
        if registration:
            raise DomainError(
                'This event has registration history. Cancel it instead of deleting it.',
                409,
            )

        conn.execute('DELETE FROM `EventM` WHERE event_id=%s', (event_id,))
    return jsonify(message='Event deleted permanently.')


# PURPOSE: Handle event activate for this component.
@bp.post('/api/events/<int:event_id>/activate')
@module_required('events')
def event_activate(event_id):
    """Event activate."""
    if not execute('UPDATE `EventM` SET is_active=TRUE WHERE event_id=%s AND event_date>=CURRENT_DATE',(event_id,)):
        raise DomainError('Cannot reactivate missing or past event.')
    return jsonify(message='Event activated.')

# PURPOSE: Handle registrations for this component.
@bp.get('/api/events/<int:event_id>/registrations')
@module_required('events')
def registrations(event_id):
    """Registrations."""
    if not one_row('SELECT event_id FROM `EventM` WHERE event_id=%s',(event_id,)):
        raise DomainError('Event not found.',404)
    sql='''SELECT r.*,m.full_name AS member_name,m.email AS member_email
       FROM `EventR` r LEFT JOIN `Member` m ON r.member_id=m.member_id
       WHERE r.event_id=%s ORDER BY r.registration_id DESC'''
    return jsonify(all_rows(sql,(event_id,)))

# PURPOSE: Handle cancel registration for this component.
@bp.post('/api/registrations/<int:reg_id>/cancel')
@module_required('events')
def cancel_registration(reg_id):
    """Cancel registration."""
    execute('CALL sp_cancel_registration(%s)',(reg_id,))
    return jsonify(message='Registration cancelled.')
