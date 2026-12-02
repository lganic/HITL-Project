import unittest

from templating import render


class RenderTests(unittest.TestCase):
    def test_substitution_and_filters(self):
        self.assertEqual(
            render("Hello, {{ name | upper }}!", {"name": "Ada"}),
            "Hello, ADA!",
        )

    def test_missing_values_and_none(self):
        self.assertEqual(render("{{ missing }}:{{ value }}", {"value": None}), ":")

    def test_nested_mapping_and_sequence_index(self):
        context = {"user": {"name": "Ada"}, "items": ["first", "second"]}
        self.assertEqual(render("{{ user.name }} {{ items[1] }}", context), "Ada second")

    def test_filters_with_arguments(self):
        self.assertEqual(render("{{ name|default('Guest') }}", {"name": ""}), "Guest")
        self.assertEqual(render("{{ words|join(', ') }}", {"words": ["a", "b"]}), "a, b")
        self.assertEqual(render("{{ text|replace('a', 'o') }}", {"text": "cat"}), "cot")

    def test_unmatched_braces_are_preserved(self):
        self.assertEqual(render("before {{ name", {"name": "Ada"}), "before {{ name")

    def test_unknown_filter_raises(self):
        with self.assertRaises(ValueError):
            render("{{ name|unknown }}", {"name": "Ada"})


if __name__ == "__main__":
    unittest.main()
