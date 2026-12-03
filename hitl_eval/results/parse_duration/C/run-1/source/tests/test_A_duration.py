import unittest

from duration import parse_duration


class ParseDurationAcceptanceTests(unittest.TestCase):
    def test_REQ_1_returns_total_seconds_as_int(self):
        cases = [
            ("1h30m", 5400),
            ("90", 90),
            ("1h2m", 3720),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                result = parse_duration(text)
                self.assertEqual(result, expected)
                self.assertIs(type(result), int)

    def test_REQ_2_supports_units_aliases_case_and_repetition(self):
        cases = [
            ("1s", 1),
            ("1second", 1),
            ("1seconds", 1),
            ("1m", 60),
            ("1minute", 60),
            ("1minutes", 60),
            ("1h", 3600),
            ("1hour", 3600),
            ("1hours", 3600),
            ("1d", 86400),
            ("1day", 86400),
            ("1days", 86400),
            ("1d2d", 259200),
            ("1H30M", 5400),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(parse_duration(text), expected)

    def test_REQ_2_accepts_component_whitespace_and_whole_second_decimals(self):
        cases = [
            (" 1 h 30 m ", 5400),
            ("1.5h", 5400),
            ("0.5m", 30),
        ]
        for text, expected in cases:
            with self.subTest(text=text):
                self.assertEqual(parse_duration(text), expected)

    def test_REQ_2_rejects_invalid_duration_strings(self):
        invalid_inputs = [
            "",
            " ",
            "-1s",
            "1w",
            "1.5",
            "1h30",
            "0.5s",
            "1..5h",
            "1e3s",
            "1_0s",
            "1h-2m",
        ]
        for text in invalid_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_REQ_2_non_string_input_raises_type_error(self):
        for value in (None, 90, []):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    parse_duration(value)


if __name__ == "__main__":
    unittest.main()
