import unittest

from duration import parse_duration


class DurationParserAcceptanceTests(unittest.TestCase):
    def test_supported_units_and_case(self):
        cases = {
            "1s": 1,
            "2m": 120,
            "3h": 10800,
            "4d": 345600,
            "1S": 1,
            "2M": 120,
            "3H": 10800,
            "4D": 345600,
        }
        for text, expected in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_duration(text), expected)

    def test_adjacent_and_repeated_components_are_summed(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("2m3m2s"), 302)

    def test_ascii_whitespace_separators_and_surrounding_whitespace(self):
        self.assertEqual(parse_duration(" \t1h\r\n30m \n"), 5400)
        self.assertEqual(parse_duration("1h\t2m\r3s\n"), 3723)

    def test_large_integer_has_no_extra_size_limit(self):
        amount = "9" * 5000
        self.assertEqual(parse_duration(amount + "s"), 10**5000 - 1)

    def test_empty_and_whitespace_only_input_raise_value_error(self):
        for text in ("", " ", "\t\r\n"):
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_missing_amount_or_unit_raise_value_error(self):
        for text in ("s", "h", "12", "1h 2"):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_malformed_or_unconsumed_text_raises_value_error(self):
        cases = (
            "1.5h",
            "-1h",
            "+1h",
            "1 h",
            "1H30",
            "1h,2m",
            "1hgarbage",
            "1h 2x",
            "1h-2m",
            "١h",
        )
        for text in cases:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)

    def test_only_specified_ascii_whitespace_is_accepted(self):
        for text in ("\v1h", "1h\f2m", "1h\u00a02m", "\u00a01h"):
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    parse_duration(text)


if __name__ == "__main__":
    unittest.main()
