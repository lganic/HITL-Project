import unittest

from templating import render


class RenderTests(unittest.TestCase):
    def test_valid_inputs_preserve_literals_and_do_not_mutate_inputs(self):
        template = "Hello, {{ name }}! Count: {{ count }}."
        context = {"name": "Ada", "count": 3}
        original_context = context.copy()

        self.assertEqual(render(template, context), "Hello, Ada! Count: 3.")
        self.assertEqual(template, "Hello, {{ name }}! Count: {{ count }}.")
        self.assertEqual(context, original_context)

    def test_key_substitution_ignores_surrounding_whitespace(self):
        self.assertEqual(render("{{  name  }}", {"name": "Ada"}), "Ada")

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ missing }}", {})

    def test_builtin_filters_apply_left_to_right_to_stringified_values(self):
        self.assertEqual(render("{{ name| upper |lower }}", {"name": "Ada"}), "ada")
        self.assertEqual(render("{{ number|upper }}", {"number": 12}), "12")

    def test_unknown_filter_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("{{ name|unknown }}", {"name": "Ada"})

    def test_invalid_input_types_raise_type_error(self):
        with self.assertRaises(TypeError):
            render(123, {})
        with self.assertRaises(TypeError):
            render("text", [])

    def test_malformed_placeholders_raise_value_error(self):
        malformed_templates = (
            "{{ name",
            "name }}",
            "{{ }}",
            "{{ name..part }}",
            "{{ name||upper }}",
            "{{ name| }}",
            "{{ {{ name }} }}",
        )
        for template in malformed_templates:
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"name": "Ada"})

    def test_all_placeholder_syntax_and_filters_are_validated_before_key_lookup(self):
        with self.assertRaises(ValueError):
            render("{{ missing }} {{ name|unknown }}", {"name": "Ada"})
        with self.assertRaises(ValueError):
            render("{{ missing }} {{ unfinished", {})

    def test_substituted_values_are_not_recursively_rendered(self):
        self.assertEqual(
            render("{{ value }}", {"value": "{{ other }}", "other": "expanded"}),
            "{{ other }}",
        )


if __name__ == "__main__":
    unittest.main()
