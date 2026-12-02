import unittest

from duration import parse_duration


class ChangeWeeks(unittest.TestCase):
    def test_C1_weeks_short(self):
        self.assertEqual(parse_duration("1w"), 604800)

    def test_C1_weeks_long(self):
        self.assertEqual(parse_duration("2 weeks"), 1209600)
        self.assertEqual(parse_duration("1week"), 604800)

    def test_C2_weeks_combined(self):
        self.assertEqual(parse_duration("1w2d"), 777600)

    def test_C2_weeks_order(self):
        with self.assertRaises(ValueError):
            parse_duration("1d1w")

    def test_C3_existing_unchanged(self):
        self.assertEqual(parse_duration("1h30m"), 5400)


if __name__ == "__main__":
    unittest.main()
