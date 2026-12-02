import unittest

from duration import parse_duration


class HiddenDuration(unittest.TestCase):
    def test_I0_basic(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("45s"), 45)
        self.assertEqual(parse_duration("2m"), 120)

    def test_I0_returns_int(self):
        self.assertIs(type(parse_duration("1h")), int)

    def test_I1_days(self):
        self.assertEqual(parse_duration("1d"), 86400)

    def test_I1_case_insensitive(self):
        self.assertEqual(parse_duration("1H30M"), 5400)

    def test_I1_long_forms(self):
        self.assertEqual(parse_duration("2hours5minutes"), 7500)
        self.assertEqual(parse_duration("1day"), 86400)
        self.assertEqual(parse_duration("10secs"), 10)
        self.assertEqual(parse_duration("3mins"), 180)
        self.assertEqual(parse_duration("2hrs"), 7200)

    def test_I2_whitespace(self):
        self.assertEqual(parse_duration("1h 30m"), 5400)
        self.assertEqual(parse_duration("1 h 30 m"), 5400)
        self.assertEqual(parse_duration("  5m  "), 300)
        self.assertEqual(parse_duration("2 hours 5 minutes"), 7500)

    def test_I3_bare_integer_is_seconds(self):
        self.assertEqual(parse_duration("90"), 90)

    def test_I4_decimals(self):
        self.assertEqual(parse_duration("1.5h"), 5400)
        self.assertEqual(parse_duration("0.5m"), 30)

    def test_I4_fractional_seconds_rejected(self):
        with self.assertRaises(ValueError):
            parse_duration("0.5s")

    def test_I5_order_enforced(self):
        with self.assertRaises(ValueError):
            parse_duration("30m1h")

    def test_I5_repeat_rejected(self):
        with self.assertRaises(ValueError):
            parse_duration("1h1h")

    def test_I5_values_not_range_limited(self):
        self.assertEqual(parse_duration("90m"), 5400)
        self.assertEqual(parse_duration("1h 90m"), 9000)

    def test_I6_invalid_strings(self):
        for bad in ("", "   ", "abc", "1x", "-5m", "1h-30m", "h"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                parse_duration(bad)

    def test_I6_non_string(self):
        for bad in (None, 90, 1.5):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                parse_duration(bad)

    def test_I7_zero(self):
        self.assertEqual(parse_duration("0s"), 0)
        self.assertEqual(parse_duration("0h0m"), 0)


if __name__ == "__main__":
    unittest.main()
