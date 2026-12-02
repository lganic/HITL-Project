import unittest

from duration import parse_duration


class ParseDurationTests(unittest.TestCase):
    def test_valid_components_convert_and_sum(self):
        self.assertEqual(parse_duration("1h30m"), 5400)
        self.assertEqual(parse_duration("1s 2m 3h 4d"), 356521)

    def test_suffixes_are_case_insensitive_and_repeated_units_are_summed(self):
        self.assertEqual(parse_duration("1S 2M 3H 4D"), 356521)
        self.assertEqual(parse_duration("1h30m30s1H"), 9030)

    def test_ascii_whitespace_separators_and_surrounding_whitespace(self):
        self.assertEqual(parse_duration(" \t1h\r\n30m \t"), 5400)
        self.assertEqual(parse_duration("\r1h\n 2s\t"), 3602)

    def test_large_component_returns_integer_total(self):
        amount = 999999999999999999999999
        self.assertEqual(parse_duration(f"{amount}d"), amount * 86400)

    def test_empty_and_malformed_input_raise_value_error(self):
        invalid_inputs = [
            "",
            " \t\r\n",
            "1",
            "h",
            "1x",
            "1.5h",
            "1 h",
            "1h30",
            "1h!30m",
        ]
        for text in invalid_inputs:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    parse_duration(text)


if __name__ == "__main__":
    unittest.main()
