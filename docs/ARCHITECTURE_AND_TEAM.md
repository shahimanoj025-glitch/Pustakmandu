# PustakMandu: components and three-layer design

## Team responsibilities

| Component | Person | Main tables | Route module |
|---|---|---|---|
| Staff Management | Manoj | Staff | `project/routes/staff.py` |
| Book Management | Sandhya | Book | `project/routes/books.py` |
| Member Management | Bibek | Member, MemberAuth | `project/routes/members.py`, `member_portal.py` |
| Borrow, Return and Fines | Arati | Fine, FinePaymentHistory, FineEditAudit | `project/routes/loans.py` |
| Event Management | Sudharshan | EventM, EventR | `project/routes/events.py` |

## Three-layer architecture

1. **Presentation:** HTML (`project/templates`) and CSS/JavaScript (`project/static`) handle display, form entry and user interaction.
2. **Application:** Flask routes (`project/routes`) receive requests; `services.py` validates inputs; `domain.py` applies calculations and rules; `security.py` handles authentication and access control.
3. **Data:** `project/db.py` connects to MySQL using `.env`, and the SQL scripts define tables, keys, procedures and views.

Typical request: Browser form → Flask route → validation/rule → database query/procedure → JSON response → browser update.

## Data relationships to explain

- Staff register members and can organise events.
- Books are referenced by borrowing records and optionally events.
- Members are associated with borrowing and event registrations.
- FinePaymentHistory and FineEditAudit record payments and edits without adding attributes to the main Fine component table.

**Assessment evidence:** Provide your approved ERD, full UML/class diagram, individual use cases, five sprint journals, completed test logs and ethics risk register as required by your lecturer. This file is an overview, not a substitute for those deliverables.
