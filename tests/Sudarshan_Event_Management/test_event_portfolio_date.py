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

class TestEventDate(unittest.TestCase):
    def test_yesterday_rejected(self):
        yesterday = (date.today() - timedelta(days=1)).isoformat()
        with self.assertRaises(services.DomainError):
            services.clean_event(valid_event(event_date=yesterday))

    def test_today_accepted(self):
        today = date.today()
        self.assertEqual(services.clean_event(valid_event(event_date=today.isoformat()))["event_date"], today)

    def test_tomorrow_accepted(self):
        tomorrow = date.today() + timedelta(days=1)
        self.assertEqual(services.clean_event(valid_event(event_date=tomorrow.isoformat()))["event_date"], tomorrow)

    def test_invalid_calendar_and_types(self):
        for value in ("2026-02-30", "not-a-date", None, 123, ""):
            with self.subTest(value=value), self.assertRaises(services.DomainError):
                services.clean_event(valid_event(event_date=value))

if __name__ == "__main__":
    unittest.main()
