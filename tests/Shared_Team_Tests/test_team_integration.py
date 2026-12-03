"""Offline regression tests for shared-component requirements (no MySQL needed)."""
import importlib.util
from datetime import date, timedelta
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]

def load(rel, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

s = load('project/services.py', 'pm_integration_services')

class TeamIntegrationTests(unittest.TestCase):
    def test_author_cannot_have_digits(self):
        with self.assertRaisesRegex(s.DomainError, 'letters'):
            s.person_name('Roald123 Dahl', 'Author')

    def test_member_cannot_have_digits(self):
        with self.assertRaises(s.DomainError):
            s.person_name('Bibek007')

    def test_isbn_10_and_13(self):
        self.assertEqual(s.valid_isbn('0306406152'), '0306406152')
        self.assertEqual(s.valid_isbn('9780132350882'), '9780132350882')
        for invalid in ('123', 'x'*13, '12345678901234'):
            with self.subTest(invalid=invalid), self.assertRaises(s.DomainError):
                s.valid_isbn(invalid)

    def test_future_book_date_rejected(self):
        with self.assertRaises(s.DomainError):
            s.not_future((date.today()+timedelta(days=1)).isoformat(), 'Date added')

    def test_new_member_backdate_rejected(self):
        with self.assertRaises(s.DomainError):
            s.clean_member({'full_name':'Bibek Thapa','email':'bibek@example.org',
                'join_date':(date.today()-timedelta(days=1)).isoformat(),
                'expiry_date':(date.today()+timedelta(days=20)).isoformat()})

    def test_positive_copies(self):
        with self.assertRaises(s.DomainError):
            s.positive_int(0,'Copies')
        self.assertEqual(s.positive_int(4,'Copies'), 4)

    def test_overdue_fine(self):
        self.assertEqual(s.fine_amount('2026-10-01','2026-10-18'), 15)
        self.assertEqual(s.fine_amount('2026-10-01','2026-10-15'), 0)

    def test_past_event_rejected(self):
        with self.assertRaises(s.DomainError):
            s.not_past((date.today()-timedelta(days=1)).isoformat(),'Event date')

    def test_route_contracts(self):
        files = {name: (ROOT/'project/routes'/f'{name}.py').read_text(encoding='utf-8')
                 for name in ('books','members','loans','events','auth','member_portal')}
        self.assertIn("'/api/books/<int:book_id>/permanent'", files['books'])
        self.assertIn("'/api/members/<int:member_id>/permanent'", files['members'])
        self.assertIn('m.member_id=%s', files['members'])
        self.assertIn('DATE_FORMAT(f.borrow_date', files['loans'])
        self.assertIn("'overdue'", files['loans'])
        self.assertIn('MemberAuth', files['member_portal'])
        self.assertIn('member_id', files['member_portal'])
        self.assertIn('ensure_unique_event', files['events'])

if __name__ == '__main__':
    unittest.main()

