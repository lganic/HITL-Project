import unittest

from templating import render


class RenderAcceptanceTests(unittest.TestCase):
    def test_public_render_returns_string_for_valid_inputs(self):
        result = render("Hello, {{ name }}!", {"name": "Ada"})
        self.assertEqual(result, "Hello, Ada!")
        self.assertIsInstance(result, str)

    def test_replaces_every_occurrence_and_preserves_literal_text(self):
        result = render("{start} {{ name }} / {{ name }} {end}", {"name": "Ada"})
        self.assertEqual(result, "{start} Ada / Ada {end}")

    def test_converts_non_string_values_with_str(self):
        self.assertEqual(render("{{ count }} {{ absent }}", {"count": 12, "absent": None}), "12 None")

    def test_applies_supported_filters_to_string_values(self):
        self.assertEqual(render("{{ name|upper }}", {"name": "Ada"}), "ADA")
        self.assertEqual(render("{{ name|lower }}", {"name": "ADA"}), "ada")
        self.assertEqual(render("{{ name|title }}", {"name": "ada lovelace"}), "Ada Lovelace")

    def test_trims_expression_segments_and_applies_filters_left_to_right(self):
        self.assertEqual(render("{{  name  | upper | lower  }}", {"name": "Ada"}), "ada")

    def test_missing_context_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ missing }}", {})

    def test_malformed_delimiters_and_expressions_raise_value_error(self):
        malformed_templates = (
            "{{ name",
            "text }}",
            "{{ name {{ other }}",
            "{{ }}",
            "{{ name||upper }}",
            "{{ name| }}",
            "{{ user.name }}",
            "{{ name[0] }}",
            "{{ name|UPPER }}",
        )
        for template in malformed_templates:
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"name": "Ada", "other": "Grace"})

    def test_validates_all_syntax_before_context_lookup(self):
        with self.assertRaises(ValueError):
            render("{{ missing }} {{ name|unknown }}", {})


if __name__ == "__main__":
    unittest.main()
