# Manoj — Staff Management: code and explanation guide

## Seven-column Staff table

`staff_id` (primary key), `full_name`, `email` (unique), `staff_role`, `hire_date`, `is_active` (boolean), `password_hash`.

## How the feature works

- `project/routes/staff.py`: list, search, role/status filters, get, add, edit, deactivate and reactivate staff.
- `project/services.py` → `clean_staff`: validates staff input before database writes.
- `project/security.py`: password hashing and administrator access checks.
- `project/domain.py` → `StaffManagement`: prevents a staff member from deactivating their own account.
- `project/db.py`: executes parameterised MySQL queries and commits/rolls back transactions.
- `sql/01_RUN_THIS_ON_NEW_DATABASE.sql`: the `staff` table, its relationships, and the `sp_deactivate_staff` procedure (search within the file).

## Example use cases to present

1. **Add staff:** an authorised administrator enters a valid name, unique email, role, hire date and password; the system validates the details and stores a password hash.
2. **Find and filter staff:** authorised administrator searches by name/email or identifier and filters by role or active state.
3. **Update staff:** authorised administrator changes permitted fields; the system checks role restrictions.
4. **Deactivate staff:** authorised administrator deactivates another staff account; the record remains for referential integrity.
5. **View staff:** authorised administrator loads a staff record; password hashes are not returned in the staff listing.

## Demonstration checklist

Show the working screens, expected validation messages and permission checks. Use screenshots or test evidence you personally recorded; do not label unexecuted steps as passed tests.
