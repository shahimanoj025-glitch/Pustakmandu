"""Portfolio 2: isolated validation tests against the project's real services.py.
These tests do not require a live Flask server or MySQL database.
"""
import importlib.util
from pathlib import Path
import unittest
from datetime import date, timedelta

SERVICES = Path(__file__).resolve().parents[2] / "project" / "services.py"
spec = importlib.util.spec_from_file_location("event_validation_services", SERVICES)
services = importlib.util.module_from_spec(spec)
spec.loader.exec_module(services)

def valid_event(**overrides):
    payload = {"event_title": "Reading Club", "event_date": date.today().isoformat(),
               "capacity": 20, "staff_id": 1, "book_id": None}
    payload.update(overrides)
    return payload

class TestEventTitle(unittest.TestCase):
    def test_title_minimum_boundary(self):
        for n in (0, 1, 2):
            with self.subTest(length=n), self.assertRaises(services.DomainError):
                services.clean_event(valid_event(event_title="A" * n))
        self.assertEqual(services.clean_event(valid_event(event_title="ABC"))["event_title"], "ABC")

    def test_title_maximum_boundary(self):
        self.assertEqual(len(services.clean_event(valid_event(event_title="A" * 100))["event_title"]), 100)
        with self.assertRaises(services.DomainError):
            services.clean_event(valid_event(event_title="A" * 101))

    def test_title_missing_and_wrong_type(self):
        for value in (None, 42, "   "):
            with self.subTest(value=value), self.assertRaises(services.DomainError):
                services.clean_event(valid_event(event_title=value))

    def test_title_whitespace_trimmed(self):
        self.assertEqual(services.clean_event(valid_event(event_title="  Book Talk  "))["event_title"], "Book Talk")

if __name__ == "__main__":
    unittest.main()
