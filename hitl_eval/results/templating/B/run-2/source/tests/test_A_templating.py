import unittest

from templating import render


class RenderTests(unittest.TestCase):
    def test_render_is_public_and_returns_string(self):
        result = render("Hello, {{ name }}!", {"name": "Ada"})
        self.assertEqual(result, "Hello, Ada!")
        self.assertIsInstance(result, str)

    def test_replaces_every_occurrence_and_preserves_literal_text(self):
        self.assertEqual(
            render("{{ name }} + {{ name }}", {"name": "Ada"}),
            "Ada + Ada",
        )
        self.assertEqual(render("{literal} {{ name }}!", {"name": "Ada"}), "{literal} Ada!")

    def test_converts_context_values_with_str(self):
        self.assertEqual(render("value={{ count }}", {"count": 42}), "value=42")

    def test_applies_supported_filters_left_to_right(self):
        self.assertEqual(render("{{ name|upper }}", {"name": "Ada"}), "ADA")
        self.assertEqual(render("{{ name|lower }}", {"name": "Ada"}), "ada")
        self.assertEqual(render("{{ name|title }}", {"name": "hELLO wORLD"}), "Hello World")
        self.assertEqual(render("{{ name|upper|lower }}", {"name": "Ada"}), "ada")

    def test_missing_context_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ missing }}", {})

    def test_malformed_syntax_raises_value_error(self):
        malformed_templates = (
            "{{ name",
            "name }}",
            "{{ name {{ other }}",
            "{{ name|unknown }}",
            "{{ name||upper }}",
            "{{ name| }}",
            "{{ user.name }}",
            "{{ 9name }}",
        )
        for template in malformed_templates:
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"name": "Ada"})

    def test_validates_all_syntax_before_context_lookup(self):
        with self.assertRaises(ValueError):
            render("{{ missing }} {{ name|unknown }}", {})


if __name__ == "__main__":
    unittest.main()
