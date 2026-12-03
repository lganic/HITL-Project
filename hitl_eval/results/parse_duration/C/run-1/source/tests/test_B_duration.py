import unittest

from duration import parse_duration


class ParseDurationTests(unittest.TestCase):
    def test_non_string_inputs_raise_type_error(self):
        for value in (None, 90, 1.5, [], object()):
            with self.subTest(value=value):
                with self.assertRaises(TypeError):
                    parse_duration(value)

    def test_invalid_inputs_raise_value_error(self):
        invalid_inputs = (
            "",
            "   ",
            ".5h",
            "1.",
            "1..5h",
            "1e2s",
            "1_000s",
            "+1h",
            "-1h",
            "1w",
            "1x",
            "1.5",
            "1h2",
            "1h -2m",
            "0.5s",
        )
        for value in invalid_inputs:
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    parse_duration(value)

    def test_standalone_integer_is_seconds(self):
        for value, expected in (("90", 90), ("  0  ", 0), ("0007", 7)):
            with self.subTest(value=value):
                result = parse_duration(value)
                self.assertEqual(result, expected)
                self.assertIs(type(result), int)

    def test_unit_aliases_case_and_multipliers(self):
        cases = (
            ("1s", 1),
            ("1 second", 1),
            ("1 SECONDS", 1),
            ("1m", 60),
            ("1 minute", 60),
            ("1 MINUTES", 60),
            ("1h", 3600),
            ("1 hour", 3600),
            ("1 HOURS", 3600),
            ("1d", 86400),
            ("1 day", 86400),
            ("1 DAYS", 86400),
        )
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(parse_duration(value), expected)

    def test_components_add_with_adjacency_whitespace_and_repetition(self):
        cases = (
            ("1h30m", 5400),
            ("1h 30m", 5400),
            ("1 h 30 m", 5400),
            ("1h\t30m", 5400),
            ("1d2d", 259200),
            ("2m3m", 300),
            ("1d 2h 3m 4s", 93784),
        )
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(parse_duration(value), expected)

    def test_decimal_components_and_exact_whole_second_total(self):
        cases = (
            ("1.5h", 5400),
            ("0.5m", 30),
            ("1.25s", 1.25),
            ("0.5s0.5s", 1),
            ("0.1m", 6),
            ("0.0001d", 8.64),
        )
        for value, expected in cases:
            with self.subTest(value=value):
                if expected == int(expected):
                    result = parse_duration(value)
                    self.assertEqual(result, int(expected))
                    self.assertIs(type(result), int)
                else:
                    with self.assertRaises(ValueError):
                        parse_duration(value)


if __name__ == "__main__":
    unittest.main()
