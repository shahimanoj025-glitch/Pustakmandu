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

class TestEventOrganiserId(unittest.TestCase):
    def test_minimum_boundary(self):
        for value in (-10, -1, 0):
            with self.subTest(value=value), self.assertRaises(services.DomainError):
                services.clean_event(valid_event(staff_id=value))
        self.assertEqual(services.clean_event(valid_event(staff_id=1))["staff_id"], 1)
        self.assertEqual(services.clean_event(valid_event(staff_id=2))["staff_id"], 2)

    def test_positive_numeric_ids(self):
        for value in ("5", 50, 2147483647):
            with self.subTest(value=value):
                self.assertEqual(services.clean_event(valid_event(staff_id=value))["staff_id"], int(value))

    def test_invalid_types(self):
        for value in ("ABC", "1.5", 1.5, False, None, ""):
            with self.subTest(value=value), self.assertRaises(services.DomainError):
                services.clean_event(valid_event(staff_id=value))

    def test_id_validation_does_not_check_database_existence(self):
        # A positive integer passes this helper even if no staff row exists.
        self.assertEqual(services.clean_event(valid_event(staff_id=999999))["staff_id"], 999999)

if __name__ == "__main__":
    unittest.main()
