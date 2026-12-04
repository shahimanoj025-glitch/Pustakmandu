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

class TestEventCapacity(unittest.TestCase):
    def test_minimum_boundary(self):
        for value in (-100, -1, 0):
            with self.subTest(value=value), self.assertRaises(services.DomainError):
                services.clean_event(valid_event(capacity=value))
        self.assertEqual(services.clean_event(valid_event(capacity=1))["capacity"], 1)
        self.assertEqual(services.clean_event(valid_event(capacity=2))["capacity"], 2)

    def test_typical_and_large_positive_values(self):
        for value in (20, 100, 2147483647):
            with self.subTest(value=value):
                self.assertEqual(services.clean_event(valid_event(capacity=value))["capacity"], value)

    def test_invalid_types(self):
        for value in ("abc", "1.5", 1.5, True, None, ""):
            with self.subTest(value=value), self.assertRaises(services.DomainError):
                services.clean_event(valid_event(capacity=value))

    def test_large_value_is_not_database_proof(self):
        # The current Python helper has no upper bound; MySQL INT range is separate.
        self.assertEqual(services.clean_event(valid_event(capacity=2147483648))["capacity"], 2147483648)

if __name__ == "__main__":
    unittest.main()
