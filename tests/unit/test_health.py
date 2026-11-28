import unittest

from app.main import health


class HealthUnitTest(unittest.TestCase):
    def test_health_returns_canonical_response(self):
        self.assertEqual(health(), {"status": "healthy"})


if __name__ == "__main__":
    unittest.main()
