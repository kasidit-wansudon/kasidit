import unittest

from dates import days_in_february, is_leap_year


class TestDates(unittest.TestCase):
    def test_common_leap_year(self):
        self.assertTrue(is_leap_year(2024))

    def test_common_year(self):
        self.assertFalse(is_leap_year(2023))

    def test_february_length(self):
        self.assertEqual(days_in_february(2024), 29)


if __name__ == "__main__":
    unittest.main()
