"""Unit tests for each component's business rules. No running database required."""
import unittest
from datetime import date
from pathlib import Path
import importlib.util

ROOT=Path(__file__).resolve().parents[2]

def load_module(filename, name):
    """Load module."""
    spec=importlib.util.spec_from_file_location(name, ROOT/'project'/filename)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

rules=load_module('services.py','pustakmandu_rules')
classes=load_module('domain.py','pustakmandu_domain')

class TestValidation(unittest.TestCase):
    def test_valid_email_is_normalised(self):
        """Check valid email is normalised."""
        self.assertEqual(rules.valid_email('  MANOJ@Example.com  '),'manoj@example.com')

    def test_bad_email_is_rejected(self):
        """Check bad email is rejected."""
        with self.assertRaises(rules.DomainError): rules.valid_email('bad-email')

    def test_required_field_is_rejected(self):
        """Check required field is rejected."""
        with self.assertRaises(rules.DomainError): rules.required('  ','Name')

    def test_member_expiry_must_follow_join(self):
        """Check member expiry must follow join."""
        with self.assertRaises(rules.DomainError):
            rules.clean_member({'full_name':'Test','email':'test@example.com','join_date':'2026-11-10','expiry_date':'2025-01-01'})

    def test_negative_stock_rejected(self):
        """Check negative stock rejected."""
        with self.assertRaises(rules.DomainError):
            rules.clean_book({'isbn':'123','title':'Book','author':'Author','total_copies':-2,'catalogued_on':'2026-01-01'})

    def test_event_requires_positive_capacity(self):
        """Check event requires positive capacity."""
        with self.assertRaises(rules.DomainError):
            rules.clean_event({'event_title':'Test','event_date':'2026-12-01','capacity':0,'staff_id':1})

    def test_date_format_validation(self):
        """Check date format validation."""
        with self.assertRaises(rules.DomainError): rules.valid_date('not-a-date','Date')

    def test_loans_due_in_14_days(self):
        """Check loans due in 14 days."""
        self.assertEqual(classes.FineManagement.due_date(date(2026,10,1)),date(2026,10,15))

    def test_overdue_fine(self):
        """Check overdue fine."""
        self.assertEqual(classes.FineManagement.calculate_amount(date(2026,10,1),date(2026,10,18)),15)
        self.assertEqual(classes.FineManagement.calculate_amount(date(2026,10,1),date(2026,10,12)),0)

    def test_book_availability(self):
        """Check book availability."""
        self.assertEqual(classes.BookManagement.available_copies(5,3),2)
        self.assertFalse(classes.BookManagement.allowed_total_copies(2,3))

    def test_member_eligibility(self):
        """Check member eligibility."""
        today=date(2026,11,10)
        self.assertTrue(classes.MemberManagement.may_borrow(True,date(2026,1,1),date(2027,1,1),today))
        self.assertFalse(classes.MemberManagement.may_borrow(False,date(2026,1,1),date(2027,1,1),today))
        self.assertFalse(classes.MemberManagement.may_borrow(True,date(2026,1,1),date(2026,11,9),today))

    def test_staff_permissions(self):
        """Check staff permissions."""
        self.assertTrue(classes.StaffManagement.may_manage_staff('Library Administrator'))
        self.assertFalse(classes.StaffManagement.may_manage_staff('Librarian'))
        self.assertFalse(classes.StaffManagement.may_deactivate(4,4))

    def test_event_capacity(self):
        """Check event capacity."""
        self.assertTrue(classes.EventManagement.capacity_valid(20,19))
        self.assertFalse(classes.EventManagement.capacity_valid(19,20))
        self.assertEqual(classes.EventManagement.places_remaining(20,19),1)

if __name__ == '__main__': unittest.main()

