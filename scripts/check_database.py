# FILE GUIDE: Utility script: check database (run only when needed).
"""Read-only MySQL compatibility check. Run: python -m scripts.check_database"""
from dotenv import load_dotenv
from project.db import connect

EXPECTED = {
    'Staff': {'staff_id', 'full_name', 'email', 'staff_role', 'hire_date', 'is_active', 'password_hash'},
    'Book': {'book_id', 'isbn', 'title', 'author', 'category', 'catalogued_on', 'total_copies', 'is_active'},
    'Member': {'member_id', 'full_name', 'email', 'join_date', 'expiry_date', 'is_active', 'registered_by_staff_id'},
    'MemberAuth': {'member_id', 'password_hash'},
    'Fine': {'fine_id', 'member_id', 'book_id', 'borrow_date', 'return_date', 'fine_status', 'is_returned', 'fine_amount'},
    'FinePaymentHistory': {'payment_id', 'fine_id', 'amount_paid', 'recorded_by_staff_id', 'paid_at'},
    'FineEditAudit': {'audit_id', 'fine_id', 'edited_by_staff_id', 'edited_at', 'previous_values', 'new_values'},
    'EventM': {'event_id', 'staff_id', 'book_id', 'event_title', 'event_date', 'capacity', 'is_active'},
    'EventR': {'registration_id', 'event_id', 'member_id', 'visitor_name', 'visitor_email', 'registration_date', 'is_cancelled'},
}
VIEWS = {'book_availability', 'event_availability'}
PROCEDURES = {'sp_issue_loan', 'sp_return_loan', 'sp_pay_fine', 'sp_deactivate_book', 'sp_deactivate_member', 'sp_deactivate_staff', 'sp_cancel_event', 'sp_register_event', 'sp_cancel_registration'}


# PURPOSE: Provide main functionality.
def main():
    load_dotenv()
    problems = []
    with connect() as conn:
        rows = conn.execute('''SELECT TABLE_NAME AS name, TABLE_TYPE AS type
            FROM information_schema.TABLES WHERE TABLE_SCHEMA=DATABASE()''').fetchall()
        tables = {r['name'].lower(): r['type'] for r in rows}
        for table, required in EXPECTED.items():
            if table.lower() not in tables:
                problems.append(f'Missing table: {table}')
                continue
            cols = conn.execute('''SELECT COLUMN_NAME AS name FROM information_schema.COLUMNS
                WHERE TABLE_SCHEMA=DATABASE() AND TABLE_NAME=%s''', (table,)).fetchall()
            actual = {r['name'].lower() for r in cols}
            for col in sorted(required - actual):
                problems.append(f'Missing column: {table}.{col}')
        for view in sorted(VIEWS):
            if tables.get(view.lower()) != 'VIEW':
                problems.append(f'Missing view: {view}')
        routines = conn.execute('''SELECT ROUTINE_NAME AS name FROM information_schema.ROUTINES
            WHERE ROUTINE_SCHEMA=DATABASE() AND ROUTINE_TYPE='PROCEDURE' ''').fetchall()
        available = {r['name'].lower() for r in routines}
        for procedure in sorted(PROCEDURES):
            if procedure.lower() not in available:
                problems.append(f'Missing procedure: {procedure}')
        if 'memberauth' in tables:
            row = conn.execute('SELECT COUNT(*) AS total FROM `MemberAuth`').fetchone()
            print('Member login credentials provisioned:', row['total'])
    if problems:
        print('Database compatibility issues:')
        for issue in problems:
            print(' -', issue)
        print('Back up MySQL and review any required schema upgrade. Do not run the fresh-install SQL on a populated database.')
        return 1
    print('Database structure: OK. This does not verify every stored procedure or website feature.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
