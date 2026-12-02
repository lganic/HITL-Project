import unittest

from duration import parse_duration


class ParseDurationTests(unittest.TestCase):
    def test_parse_duration_returns_integer_total_for_concatenated_components(self):
        result = parse_duration("1h30m")
        self.assertEqual(result, 5400)
        self.assertIsInstance(result, int)

    def test_parse_duration_converts_each_supported_unit(self):
        self.assertEqual(parse_duration("1s2m3h4d"), 356521)

    def test_parse_duration_accepts_case_insensitive_suffixes(self):
        self.assertEqual(parse_duration("1S2M3H4D"), 356521)

    def test_parse_duration_sums_repeated_units(self):
        self.assertEqual(parse_duration("1h2H"), 10800)

    def test_parse_duration_accepts_ascii_whitespace_between_and_around_components(self):
        for whitespace in (" ", "\\t", "\\n", "\\r", "\\f", "\\v"):
            with self.subTest(whitespace=repr(whitespace)):
                text = f"{whitespace}1h{whitespace}30m{whitespace}"
                self.assertEqual(parse_duration(text), 5400)

    def test_parse_duration_rejects_empty_or_whitespace_only_input(self):
        for text in ("", " \\t\\n\\r\\f\\v"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_parse_duration_rejects_incomplete_or_malformed_components(self):
        for text in ("1", "h", "1x", "1H2", "1 h", "+1s", "-1s", "١s", "\\u00a01s"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_parse_duration_rejects_trailing_or_unconsumed_content(self):
        for text in ("1sxyz", "1s!", "1s 2"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_parse_duration_rejects_non_string_input(self):
        for value in (None, 1, [], object()):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    parse_duration(value)


if __name__ == "__main__":
    unittest.main()
