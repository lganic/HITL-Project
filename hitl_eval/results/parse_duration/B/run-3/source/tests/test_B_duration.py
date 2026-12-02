import unittest

from duration import parse_duration


class DurationParserAcceptanceTests(unittest.TestCase):
    def test_req1_example_returns_integer_total(self):
        result = parse_duration("1h30m")
        self.assertEqual(result, 5400)
        self.assertIsInstance(result, int)

    def test_req1_zero_duration_returns_integer(self):
        result = parse_duration("0s")
        self.assertEqual(result, 0)
        self.assertIsInstance(result, int)

    def test_req2_converts_each_supported_unit_case_insensitively(self):
        self.assertEqual(parse_duration("1s"), 1)
        self.assertEqual(parse_duration("1M"), 60)
        self.assertEqual(parse_duration("1h"), 3600)
        self.assertEqual(parse_duration("1D"), 86400)

    def test_req2_sums_concatenated_and_whitespace_separated_components(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("1h 30m"), 5400)

    def test_req2_sums_repeated_units_in_any_order(self):
        self.assertEqual(parse_duration("2m3m"), 300)
        self.assertEqual(parse_duration("1d 1h 1m 1s"), 90061)

    def test_req2_ignores_leading_and_trailing_whitespace(self):
        self.assertEqual(parse_duration(" \t1h30m \n"), 5400)

    def test_req3_rejects_empty_and_whitespace_only_input(self):
        for text in ("", "   ", "\t\n"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_req3_rejects_missing_unsupported_or_malformed_components(self):
        invalid_inputs = (
            "12",
            "1x",
            "1 h",
            "s1",
            "1h30",
            "1hgarbage",
            "1s2",
            "1h,30m",
            "١s",
        )
        for text in invalid_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_req3_rejects_negative_and_decimal_values(self):
        for text in ("-1s", "1.5h"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)


if __name__ == "__main__":
    unittest.main()
