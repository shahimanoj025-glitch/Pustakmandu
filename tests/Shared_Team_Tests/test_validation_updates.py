"""Regression tests for form and API business validation (no database required)."""
import unittest
from datetime import date, timedelta
from pathlib import Path
import importlib.util

spec = importlib.util.spec_from_file_location('validation_services', Path(__file__).resolve().parents[2] / 'project' / 'services.py')
rules = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rules)
DomainError, clean_book, clean_member, clean_staff = (rules.DomainError, rules.clean_book, rules.clean_member, rules.clean_staff)
clean_event, person_name, valid_isbn = rules.clean_event, rules.person_name, rules.valid_isbn

TODAY = date.today()

def book(**overrides):
    d = dict(isbn='9780132350882', title='Clean Code', author='Robert Martin',
             total_copies=3, catalogued_on=TODAY.isoformat(), category='Technology')
    d.update(overrides)
    return d

def member(**overrides):
    d = dict(full_name='Bibek Thapa', email='bibek@example.com',
             join_date=TODAY.isoformat(), expiry_date=(TODAY+timedelta(days=365)).isoformat())
    d.update(overrides)
    return d

class TestUpdatedValidation(unittest.TestCase):
    def rejects(self, fn, *args, **kwargs):
        with self.assertRaises(DomainError): fn(*args, **kwargs)

    def test_book_valid(self):
        self.assertEqual(clean_book(book())['total_copies'], 3)

    def test_book_isbn_length(self):
        self.rejects(clean_book, book(isbn='1234'))
        self.rejects(clean_book, book(isbn='abcdefghijklm'))
        self.assertEqual(valid_isbn('0306406152'), '0306406152')

    def test_book_author_no_digits(self):
        self.rejects(clean_book, book(author='Robert123'))

    def test_book_date_not_future(self):
        self.rejects(clean_book, book(catalogued_on=(TODAY+timedelta(days=1)).isoformat()))

    def test_book_positive_copies(self):
        self.rejects(clean_book, book(total_copies=0))
        self.rejects(clean_book, book(total_copies=-1))

    def test_member_name_no_digits(self):
        self.rejects(clean_member, member(full_name='Bibek123'))

    def test_member_join_not_backdated(self):
        self.rejects(clean_member, member(join_date=(TODAY-timedelta(days=1)).isoformat()))

    def test_member_expiry_not_past(self):
        self.rejects(clean_member, member(expiry_date=(TODAY-timedelta(days=1)).isoformat()))

    def test_member_edit_historic_date_allowed(self):
        self.assertEqual(clean_member(member(join_date=(TODAY-timedelta(days=30)).isoformat()), create=False)['join_date'], TODAY-timedelta(days=30))

    def test_staff_name_no_digits(self):
        self.rejects(person_name, 'Manoj55')

    def test_staff_future_hire_rejected(self):
        self.rejects(rules.not_future, (TODAY+timedelta(days=1)).isoformat(), 'Hire date')

    def test_event_date_not_past(self):
        self.rejects(clean_event, dict(event_title='Book Club', event_date=(TODAY-timedelta(days=1)).isoformat(),
            capacity=20, staff_id=1))

    def test_event_title_short_rejected(self):
        self.rejects(clean_event, dict(event_title='AB', event_date=TODAY.isoformat(), capacity=10, staff_id=1))

    def test_event_title_long_rejected(self):
        self.rejects(clean_event, dict(event_title='X' * 101, event_date=TODAY.isoformat(), capacity=10, staff_id=1))

    def test_event_title_valid(self):
        self.assertEqual(clean_event(dict(event_title='Book Club', event_date=TODAY.isoformat(), capacity=10, staff_id=1))['event_title'], 'Book Club')

    def test_event_capacity_positive(self):
        self.rejects(clean_event, dict(event_title='Book Club', event_date=TODAY.isoformat(),
            capacity=0, staff_id=1))

if __name__ == '__main__': unittest.main()

