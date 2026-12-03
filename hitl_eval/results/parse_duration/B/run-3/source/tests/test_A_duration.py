import unittest

from duration import parse_duration


class ParseDurationTests(unittest.TestCase):
    def test_req_1_returns_integer_total_seconds(self):
        result = parse_duration("1h30m")
        self.assertEqual(result, 5400)
        self.assertIs(type(result), int)

    def test_req_1_accepts_zero_duration(self):
        result = parse_duration("0s")
        self.assertEqual(result, 0)
        self.assertIs(type(result), int)

    def test_req_2_sums_supported_units_and_component_forms(self):
        cases = (
            ("1s", 1),
            ("2m", 120),
            ("3h", 10800),
            ("1d", 86400),
            ("1h30m", 5400),
            ("1d 2h\t3m\n4s", 93784),
            ("1m2H3d4S", 266464),
            ("2h1h2h", 18000),
            ("30s1d2m", 86550),
        )
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(parse_duration(text), expected)

    def test_req_3_ignores_leading_and_trailing_whitespace(self):
        self.assertEqual(parse_duration(" \t1h30m\n "), 5400)

    def test_req_3_rejects_empty_and_malformed_or_partially_valid_text(self):
        invalid_inputs = (
            "",
            " \t\n",
            "1",
            "1x",
            "-1s",
            "+1s",
            "1.5h",
            "1 h",
            "1h30",
            "1h junk",
            "1h!",
            "١s",
        )
        for text in invalid_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)


if __name__ == "__main__":
    unittest.main()
