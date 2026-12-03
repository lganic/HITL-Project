import unittest

from templating import render


class RenderInputTests(unittest.TestCase):
    def test_rejects_non_string_template(self):
        with self.assertRaises(TypeError):
            render(1, {})

    def test_rejects_non_dict_context(self):
        with self.assertRaises(TypeError):
            render("plain text", [])

    def test_validates_types_before_template_syntax(self):
        with self.assertRaises(TypeError):
            render("{{", [])


class RenderSubstitutionTests(unittest.TestCase):
    def test_preserves_literals_and_renders_placeholder(self):
        self.assertEqual(render("Hello, {{ name }}!", {"name": "Ada"}), "Hello, Ada!")

    def test_preserves_template_without_placeholders(self):
        self.assertEqual(render("literal text", {}), "literal text")

    def test_renders_multiple_placeholders_independently(self):
        self.assertEqual(
            render("{{ first }} and {{ second }}", {"first": "one", "second": "two"}),
            "one and two",
        )

    def test_stringifies_context_values(self):
        self.assertEqual(render("{{ count }}", {"count": 42}), "42")

    def test_ignores_whitespace_around_key(self):
        self.assertEqual(render("{{   name   }}", {"name": "Ada"}), "Ada")

    def test_missing_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ absent }}", {})

    def test_does_not_recursively_render_substituted_value(self):
        self.assertEqual(render("{{ value }}", {"value": "{{ other }}", "other": "resolved"}), "{{ other }}")

    def test_does_not_mutate_inputs(self):
        template = "{{ name }}"
        context = {"name": "Ada"}
        original_context = context.copy()
        render(template, context)
        self.assertEqual(template, "{{ name }}")
        self.assertEqual(context, original_context)


class RenderFilterTests(unittest.TestCase):
    def test_applies_upper_filter(self):
        self.assertEqual(render("{{ name|upper }}", {"name": "Ada"}), "ADA")

    def test_applies_filters_left_to_right(self):
        self.assertEqual(render("{{ name|upper|lower }}", {"name": "Ada"}), "ada")

    def test_ignores_whitespace_around_filter_names(self):
        self.assertEqual(render("{{ name | upper }}", {"name": "Ada"}), "ADA")

    def test_unknown_filter_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("{{ name|unknown }}", {"name": "Ada"})

    def test_empty_filter_name_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("{{ name| }}", {"name": "Ada"})


class RenderMalformedTemplateTests(unittest.TestCase):
    def test_unterminated_opening_delimiter_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("before {{ name", {"name": "Ada"})

    def test_unmatched_closing_delimiter_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("name }}", {"name": "Ada"})

    def test_empty_placeholder_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("{{ }}", {})

    def test_nested_delimiters_raise_value_error(self):
        with self.assertRaises(ValueError):
            render("{{ outer {{ inner }} }}", {"outer": "x", "inner": "y"})

    def test_invalid_identifier_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("{{ invalid-name }}", {"invalid-name": "x"})

    def test_expression_syntax_is_rejected(self):
        with self.assertRaises(ValueError):
            render("{{ user.name }}", {"user.name": "x"})

    def test_validates_all_syntax_and_filters_before_key_lookup(self):
        with self.assertRaises(ValueError):
            render("{{ absent }} {{ name|unknown }}", {"name": "Ada"})


if __name__ == "__main__":
    unittest.main()
