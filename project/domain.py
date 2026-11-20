# FILE GUIDE: Domain layer: reusable library business rules and calculations, independent of the website.
"""Testable application-layer classes corresponding to the five team components.

Complex state transitions (loans, event capacity) are rechecked transactionally by
PostgreSQL routines. These classes perform application-level decisions before SQL.
"""
from datetime import date, timedelta

class StaffManagement:
    """Manoj: staff role/access and account lifecycle policies."""
    # PURPOSE: Provide may manage staff functionality.
    @staticmethod
    def may_manage_staff(role):
        """May manage staff."""
        return role == 'Library Administrator'

    # PURPOSE: Provide may deactivate functionality.
    @staticmethod
    def may_deactivate(actor_staff_id, target_staff_id):
        """May deactivate."""
        return actor_staff_id != target_staff_id

class BookManagement:
    """Sandhaya: book copy-count policy."""
    # PURPOSE: Provide allowed total copies functionality.
    @staticmethod
    def allowed_total_copies(new_total, currently_borrowed):
        """Allowed total copies."""
        return isinstance(new_total,int) and new_total >= currently_borrowed >= 0

    # PURPOSE: Provide available copies functionality.
    @staticmethod
    def available_copies(total, open_loans):
        """Available copies."""
        return max(0, total - open_loans)

class MemberManagement:
    """Bibek: current membership eligibility."""
    # PURPOSE: Provide may borrow functionality.
    @staticmethod
    def may_borrow(active, joined, expiry, today=None):
        """May borrow."""
        now=today or date.today()
        return bool(active) and joined <= now <= expiry

class FineManagement:
    """Arati: proposed loan duration and overdue charge."""
    # PURPOSE: Provide due date functionality.
    @staticmethod
    def due_date(borrow_date):
        """Due date."""
        return borrow_date + timedelta(days=14)

    # PURPOSE: Provide calculate amount functionality.
    @staticmethod
    def calculate_amount(borrow_date, returned_on):
        """Calculate amount."""
        return max(0, (returned_on - FineManagement.due_date(borrow_date)).days) * 5

class EventManagement:
    """Sudharshan: registration capacity and optional featured book policy."""
    # PURPOSE: Provide capacity valid functionality.
    @staticmethod
    def capacity_valid(capacity, active_registrations):
        """Capacity valid."""
        return isinstance(capacity, int) and capacity > 0 and capacity >= active_registrations

    # PURPOSE: Provide places remaining functionality.
    @staticmethod
    def places_remaining(capacity, active_registrations):
        """Places remaining."""
        return max(0, capacity - active_registrations)
