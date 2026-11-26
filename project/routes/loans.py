# FILE GUIDE: Arati - Borrowing and fines: issues, returns, payments, receipts and edit auditing.
"""Borrowing, returns and fine management (Arati's component)."""

from datetime import date
import json
from flask import Blueprint, jsonify, request, session

from ..db import all_rows, execute, procedure_id, connect, one_row
from ..security import module_required
from ..services import positive_int, valid_date, DomainError

bp = Blueprint('loans', __name__)


# PURPOSE: Handle loans list for this component.
@bp.get('/api/loans')
@module_required('loans')
def loans_list():
    """List loans, with optional search and status filters."""
    search = (request.args.get('q') or '').strip()[:100]
    status = (request.args.get('status') or '').strip()
    start_raw = (request.args.get('from') or '').strip()
    end_raw = (request.args.get('to') or '').strip()
    start = valid_date(start_raw, 'From date') if start_raw else None
    end = valid_date(end_raw, 'To date') if end_raw else None
    if start and end and start > end:
        raise DomainError('From date must not be after To date.')

    # Due date: 14 days after borrowing. The fine is stored in Fine.
    sql = """
        SELECT f.*, m.full_name AS member_name, b.title AS book_title,
               DATE_ADD(f.borrow_date, INTERVAL 14 DAY) AS due_date,
               GREATEST(0, DATEDIFF(
                   COALESCE(f.return_date, CURRENT_DATE),
                   DATE_ADD(f.borrow_date, INTERVAL 14 DAY)
               )) AS days_overdue,
               f.fine_amount AS fine_dkk
        FROM `Fine` f
        JOIN `Member` m ON f.member_id = m.member_id
        JOIN `Book` b ON f.book_id = b.book_id
        WHERE 1=1
    """
    params = []
    # For a numeric search, use the unique loan ID only. This avoids
    # accidental matches in member IDs, dates, and other loan records.
    if search.isdecimal():
        sql += ' AND f.fine_id=%s'
        params.append(int(search))
    elif search:
        pattern = f'%{search}%'
        sql += """ AND (m.full_name LIKE %s OR b.title LIKE %s
            OR DATE_FORMAT(f.borrow_date, '%%Y-%%m-%%d') LIKE %s
            OR DATE_FORMAT(f.return_date, '%%Y-%%m-%%d') LIKE %s) """
        params.extend([pattern]*4)
    # Inclusive date interval filters borrowing history without modifying records.
    if start:
        sql += ' AND f.borrow_date >= %s'
        params.append(start)
    if end:
        sql += ' AND f.borrow_date <= %s'
        params.append(end)

    filters = {
        'open': ' AND NOT f.is_returned',
        'returned': ' AND f.is_returned',
        'unpaid': " AND f.fine_status = 'Unpaid'",
        'paid': " AND f.fine_status = 'Paid'",
        'overdue': ' AND NOT f.is_returned AND CURRENT_DATE > DATE_ADD(f.borrow_date, INTERVAL 14 DAY)',
    }
    sql += filters.get(status, '')
    sql += ' ORDER BY f.fine_id DESC'
    return jsonify(all_rows(sql, tuple(params)))


# PURPOSE: Handle loan issue for this component.
@bp.post('/api/loans')
@module_required('loans')
def loan_issue():
    """Issue a book to a member for 14 days."""
    data = request.get_json(silent=True) or {}
    member_id = positive_int(data.get('member_id'), 'Member ID')
    book_id = positive_int(data.get('book_id'), 'Book ID')
    loan_id = procedure_id('sp_issue_loan', (member_id, book_id))
    return jsonify(id=loan_id, message='Book issued for 14 days.'), 201


# PURPOSE: Handle loan return for this component.
@bp.post('/api/loans/<int:fine_id>/return')
@module_required('loans')
def loan_return(fine_id):
    """Record a return and calculate any overdue fine in MySQL."""
    execute('CALL sp_return_loan(%s)', (fine_id,))
    return jsonify(message='Return recorded; overdue fine calculated.')


# PURPOSE: Handle loan pay for this component.
@bp.post('/api/loans/<int:fine_id>/pay')
@module_required('loans')
def loan_pay(fine_id):
    """Mark a fine as paid (demo only, no payment gateway)."""
    # Payment state and receipt are committed as one MySQL transaction.
    with connect() as conn:
        fine = conn.execute('SELECT fine_amount, fine_status, is_returned FROM `Fine` '
                            'WHERE fine_id=%s FOR UPDATE', (fine_id,)).fetchone()
        if not fine or not fine['is_returned'] or fine['fine_status'] != 'Unpaid' or float(fine['fine_amount']) <= 0:
            raise DomainError('This loan has no unpaid fine to collect.')
        conn.execute('CALL sp_pay_fine(%s)', (fine_id,))
        conn.execute('INSERT INTO `FinePaymentHistory` '
                     '(fine_id, amount_paid, recorded_by_staff_id) VALUES (%s,%s,%s)',
                     (fine_id, fine['fine_amount'], session['staff_id']))
    return jsonify(message='Payment recorded with staff and timestamp (demo; no payment gateway).')


# PURPOSE: Handle loan details for this component.
@bp.get('/api/loans/<int:fine_id>/details')
@module_required('loans')
def loan_details(fine_id):
    """Retrieve receipt details; historical paid entries may predate tracking."""
    row = one_row('''SELECT f.fine_id, f.fine_status, h.amount_paid,
                h.paid_at, s.full_name AS recorded_by
                FROM `Fine` f
                LEFT JOIN `FinePaymentHistory` h ON h.fine_id=f.fine_id
                LEFT JOIN `Staff` s ON s.staff_id=h.recorded_by_staff_id
                WHERE f.fine_id=%s ORDER BY h.paid_at DESC, h.payment_id DESC LIMIT 1''', (fine_id,))
    if not row:
        raise DomainError('Borrowing record not found.', 404)
    receipt = None
    if row['paid_at']:
        receipt = {'amount_paid': row['amount_paid'], 'paid_at': row['paid_at'],
                   'recorded_by': row['recorded_by']}
    return jsonify(payment=receipt, fine_status=row['fine_status'])


# PURPOSE: Handle edit loan for this component.
@bp.put('/api/loans/<int:fine_id>')
@module_required('loans')
def edit_loan(fine_id):
    """Edit any loan, protecting paid receipts and recording an audit trail."""
    data = request.get_json(silent=True) or {}
    member_id = positive_int(data.get('member_id'), 'Member ID')
    book_id = positive_int(data.get('book_id'), 'Book ID')
    borrowed = valid_date(data.get('borrow_date'), 'Borrowed date')
    returned = valid_date(data['return_date'], 'Returned date') if data.get('return_date') else None
    if borrowed > date.today() or (returned and returned > date.today()):
        raise DomainError('Borrowing and return dates cannot be in the future.')
    if returned and returned < borrowed:
        raise DomainError('Return date cannot be before borrow date.')
    late = max(0, (returned - borrowed).days - 14) if returned else 0
    amount = late * 5
    with connect() as conn:
        old = conn.execute('SELECT * FROM `Fine` WHERE fine_id=%s FOR UPDATE', (fine_id,)).fetchone()
        if not old:
            raise DomainError('Borrowing record not found.', 404)
        member = conn.execute('SELECT member_id FROM `Member` WHERE member_id=%s', (member_id,)).fetchone()
        book = conn.execute('SELECT book_id, total_copies FROM `Book` WHERE book_id=%s', (book_id,)).fetchone()
        if not member or not book:
            raise DomainError('Select an existing member and book.')
        if old['fine_status'] == 'Paid':
            if not returned or amount != float(old['fine_amount']):
                raise DomainError('Paid financial history is protected. You may edit the member/book or dates only if the fine amount stays unchanged.')
            status = 'Paid'
        else:
            status = 'Unpaid' if returned and amount > 0 else 'No fine'
        if not returned:
            open_count = conn.execute('''SELECT COUNT(*) AS total FROM `Fine`
                 WHERE book_id=%s AND is_returned=FALSE AND fine_id<>%s''',
                 (book_id, fine_id)).fetchone()['total']
            if open_count >= book['total_copies']:
                raise DomainError('This edit would exceed available book copies.')
        conn.execute('''UPDATE `Fine` SET member_id=%s, book_id=%s, borrow_date=%s,
            return_date=%s, is_returned=%s, fine_amount=%s, fine_status=%s WHERE fine_id=%s''',
            (member_id, book_id, borrowed, returned, returned is not None, amount, status, fine_id))
        previous = {k: str(old[k]) if old[k] is not None else None for k in
                    ('member_id', 'book_id', 'borrow_date', 'return_date', 'fine_amount', 'fine_status')}
        updated = {'member_id': member_id, 'book_id': book_id, 'borrow_date': str(borrowed),
                   'return_date': str(returned) if returned else None, 'fine_amount': amount,
                   'fine_status': status}
        conn.execute('''INSERT INTO `FineEditAudit` (fine_id, edited_by_staff_id,
            previous_values, new_values) VALUES (%s,%s,%s,%s)''',
            (fine_id, session['staff_id'], json.dumps(previous), json.dumps(updated)))
    return jsonify(message='Loan updated; edit recorded in audit history.')


# PURPOSE: Remove only completed, non-financial borrowing records with no audit history.
@bp.delete('/api/loans/<int:fine_id>/permanent')
@module_required('loans')
def loan_delete(fine_id):
    """Permanently delete an unused, returned loan with no fine or history."""
    with connect() as conn:
        # Lock the borrowing record to prevent competing edits while deleting.
        loan = conn.execute(
            'SELECT is_returned, fine_status, fine_amount FROM `Fine` '
            'WHERE fine_id=%s FOR UPDATE', (fine_id,)
        ).fetchone()
        if not loan:
            raise DomainError('Borrowing record not found.', 404)

        # Open loans must be returned before removal. Unpaid or paid amounts
        # must stay in the database for accurate financial records.
        if not loan['is_returned']:
            raise DomainError('Return this book before deleting its borrowing record.', 409)
        if loan['fine_status'] != 'No fine' or float(loan['fine_amount']) != 0:
            raise DomainError('A record with a fine or payment status cannot be deleted.', 409)

        # Both history tables reference Fine through foreign keys; keep their
        # records and reject deletion instead of removing the audit trail.
        for table in ('FinePaymentHistory', 'FineEditAudit'):
            history = conn.execute(
                f'SELECT fine_id FROM `{table}` WHERE fine_id=%s LIMIT 1',
                (fine_id,)
            ).fetchone()
            if history:
                raise DomainError('This borrowing record has payment or edit history and cannot be deleted.', 409)

        conn.execute('DELETE FROM `Fine` WHERE fine_id=%s', (fine_id,))
    return jsonify(message='Borrowing record deleted permanently.')
