import unittest

from duration import parse_duration


class ParseDurationTests(unittest.TestCase):
    def test_converts_components_to_seconds_and_returns_int(self):
        result = parse_duration("1h30m")
        self.assertEqual(result, 5400)
        self.assertIs(type(result), int)
        self.assertEqual(parse_duration("2d3h4m5s"), 183845)
        self.assertEqual(parse_duration("0s"), 0)

    def test_accepts_case_insensitive_repeated_units_and_ascii_whitespace(self):
        self.assertEqual(parse_duration("1H30M"), 5400)
        self.assertEqual(parse_duration("1h2h3m4m5s6s"), 11231)
        for whitespace in (" ", "\t", "\n", "\r", "\f", "\v"):
            with self.subTest(whitespace=repr(whitespace)):
                self.assertEqual(parse_duration(f"{whitespace}1h{whitespace}30m{whitespace}"), 5400)

    def test_rejects_empty_and_malformed_strings(self):
        invalid_inputs = (
            "",
            " \t\n",
            "1",
            "h",
            "1x",
            "1hh",
            "1 h",
            "1h30",
            "1h trailing",
            "1h-2m",
            "1.5h",
            "١h",
            "1\u00a0h",
        )
        for text in invalid_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_rejects_non_string_input(self):
        for value in (None, 1, 1.5, b"1h"):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    parse_duration(value)


if __name__ == "__main__":
    unittest.main()
