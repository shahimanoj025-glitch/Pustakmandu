# FILE GUIDE: Member portal: authentication and member-facing library functions.

"""Member-only portal endpoints.

Members sign in using their Member ID and password.
All member-specific queries use the authenticated Member ID.
"""

import secrets

from flask import Blueprint, jsonify, request, session

from ..db import one_row, all_rows, procedure_id, execute
from ..security import verify_password, member_required
from ..services import DomainError


bp = Blueprint('member_portal', __name__)


# ========================================
# 1. MEMBER LOGIN USING MEMBER ID
# ========================================

# PURPOSE: Handle member login for this component.
@bp.post('/api/member/login')
def member_login():
    """Member login."""
    data = request.get_json(silent=True) or {}

    member_id = str(data.get('member_id') or '').strip()
    password = data.get('password') or ''


    # A login form is an account switch. Never retain the previous account's
    # authorization if the new credentials fail. Keep CSRF so retry works.
    for key in ('staff_id', 'staff_role', 'member_id', 'account_type'):
        session.pop(key, None)
    if not member_id.isdigit() or int(member_id) <= 0 or not isinstance(password, str) or not password:
        raise DomainError('Valid Member ID and password are required.')
    row = one_row(
        '''
        SELECT
            m.member_id,
            m.full_name,
            m.email,
            m.is_active,
            a.password_hash
        FROM `Member` m
        JOIN `MemberAuth` a
            ON a.member_id = m.member_id
        WHERE m.member_id = %s
        ''',
        (int(member_id),)
    )

    if (
        not row
        or not row['is_active']
        or not verify_password(row['password_hash'], password)
    ):
        return jsonify(
            error='Incorrect member credentials or inactive membership.'
        ), 401

    session.clear()

    session['account_type'] = 'member'
    session['member_id'] = row['member_id']
    session['csrf_token'] = secrets.token_urlsafe(32)

    return jsonify(
        member={
            'member_id': row['member_id'],
            'name': row['full_name']
        },
        csrf_token=session['csrf_token']
    )


# ========================================
# 2. MEMBER SESSION
# ========================================

# PURPOSE: Handle member session for this component.
@bp.get('/api/member/session')
def member_session():

    if not session.get('csrf_token'):
        session['csrf_token'] = secrets.token_urlsafe(32)

    member = None

    if (
        session.get('account_type') == 'member'
        and session.get('member_id')
    ):
        row = one_row(
            '''
            SELECT
                member_id,
                full_name,
                email,
                join_date,
                expiry_date,
                is_active
            FROM `Member`
            WHERE member_id = %s
            ''',
            (session['member_id'],)
        )

        if row and row['is_active']:
            member = {
                'id': row['member_id'],
                'member_id': row['member_id'],
                'name': row['full_name'],
                'email': row['email'],
                'expiry_date': row['expiry_date']
            }

        else:
            session.clear()
            session['csrf_token'] = secrets.token_urlsafe(32)

    return jsonify(
        member=member,
        csrf_token=session['csrf_token']
    )


# ========================================
# 3. MEMBER DASHBOARD
# ========================================

# PURPOSE: Handle member dashboard for this component.
@bp.get('/api/member/dashboard')
@member_required
def member_dashboard():

    member_id = session['member_id']

    # Member profile
    profile = one_row(
        '''
        SELECT
            member_id,
            full_name,
            email,
            join_date,
            expiry_date,
            is_active
        FROM `Member`
        WHERE member_id = %s
        ''',
        (member_id,)
    )

    # Borrowed books and fines
    loans = all_rows(
        '''
        SELECT
            f.fine_id,
            b.title,
            b.author,
            f.borrow_date,

            DATE_ADD(
                f.borrow_date,
                INTERVAL 14 DAY
            ) AS due_date,

            f.return_date,
            f.is_returned,
            f.fine_status,

            CASE WHEN f.is_returned THEN f.fine_amount ELSE
                GREATEST(0, DATEDIFF(CURRENT_DATE, DATE_ADD(f.borrow_date, INTERVAL 14 DAY))) * 5
            END AS fine_dkk

        FROM `Fine` f

        JOIN `Book` b
            ON b.book_id = f.book_id

        WHERE f.member_id = %s

        ORDER BY
            f.borrow_date DESC,
            f.fine_id DESC
        ''',
        (member_id,)
    )

    # Member event registrations
    registrations = all_rows(
        '''
        SELECT
            r.registration_id,
            e.event_title,
            e.event_date,
            r.registration_date,
            r.is_cancelled,
            e.is_active

        FROM `EventR` r

        JOIN `EventM` e
            ON e.event_id = r.event_id

        WHERE r.member_id = %s

        ORDER BY e.event_date DESC
        ''',
        (member_id,)
    )

    return jsonify(
        profile=profile,
        loans=loans,
        registrations=registrations
    )


# ========================================
# 4. MEMBER EVENT REGISTRATION
# ========================================

# PURPOSE: Handle member event register for this component.
@bp.post('/api/member/events/<int:event_id>/register')
@member_required
def member_event_register(event_id):

    row = one_row(
        '''
        SELECT email
        FROM `Member`
        WHERE member_id = %s
        ''',
        (session['member_id'],)
    )

    if not row:
        raise DomainError('Member not found.', 404)

    registration_id = procedure_id(
        'sp_register_event',
        (
            event_id,
            session['member_id'],
            None,
            row['email']
        )
    )

    return jsonify(
        id=registration_id,
        message='Event registration confirmed.'
    ), 201


# ========================================
# 5. CANCEL EVENT REGISTRATION
# ========================================

# PURPOSE: Handle member registration cancel for this component.
@bp.post('/api/member/registrations/<int:registration_id>/cancel')
@member_required
def member_registration_cancel(registration_id):

    row = one_row(
        '''
        SELECT registration_id
        FROM `EventR`
        WHERE registration_id = %s
          AND member_id = %s
          AND is_cancelled = FALSE
        ''',
        (
            registration_id,
            session['member_id']
        )
    )

    if not row:
        raise DomainError(
            'Active registration not found for this member.',
            404
        )

    execute(
        'CALL sp_cancel_registration(%s)',
        (registration_id,)
    )

    return jsonify(
        message='Registration cancelled.'
    )


# ========================================
# 6. MEMBER LOGOUT
# ========================================

# PURPOSE: Handle member logout for this component.
@bp.post('/api/member/logout')
def member_logout():

    session.clear()

    session['csrf_token'] = secrets.token_urlsafe(32)

    return jsonify(
        message='Signed out.',
        csrf_token=session['csrf_token']
    )
