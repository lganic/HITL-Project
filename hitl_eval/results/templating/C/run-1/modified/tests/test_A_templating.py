import unittest

from templating import render


class RenderAcceptanceTests(unittest.TestCase):
    def test_returns_string_for_string_template_and_dict_context(self):
        result = render("Hello {{ name }}", {"name": "Ada"})
        self.assertIsInstance(result, str)
        self.assertEqual(result, "Hello Ada")

    def test_preserves_literal_text_and_single_braces(self):
        self.assertEqual(
            render("<b>{x}</b> {{ name }}!", {"name": "Ada"}),
            "<b>{x}</b> Ada!",
        )

    def test_ignores_path_whitespace_and_resolves_dotted_names(self):
        context = {"user": {"name": "Ada"}}
        self.assertEqual(render("{{user.name}}", context), "Ada")
        self.assertEqual(render("{{   user.name   }}", context), "Ada")

    def test_converts_values_to_strings_and_renders_none_as_empty(self):
        self.assertEqual(
            render("{{ number }}|{{ empty }}", {"number": 42, "empty": None}),
            "42|",
        )

    def test_renders_multiple_placeholders_without_reparsing_values(self):
        self.assertEqual(
            render(
                "{{ first }} {{ second }}",
                {"first": "{{ second }}", "second": "done"},
            ),
            "{{ second }} done",
        )

    def test_applies_filters_in_order_and_ignores_filter_whitespace(self):
        self.assertEqual(
            render("{{ value | upper | lower | title }}", {"value": "mIXed cASE"}),
            "Mixed Case",
        )

    def test_title_uses_python_title_then_default_escaping(self):
        self.assertEqual(
            render("{{ value|title }}", {"value": "they're HERE"}),
            "They&#x27;Re Here",
        )

    def test_escapes_placeholder_values_by_default_but_not_literal_text(self):
        self.assertEqual(
            render('<i title="literal">{{ value }}</i>', {"value": '<b title="x">&\''}),
            '<i title="literal">&lt;b title=&quot;x&quot;&gt;&amp;&#x27;</i>',
        )

    def test_safe_disables_escaping_regardless_of_filter_position(self):
        self.assertEqual(render("{{ s|upper }}", {"s": "<b>"}), "&lt;B&gt;")
        self.assertEqual(render("{{ s|upper|safe }}", {"s": "<b>"}), "<B>")
        self.assertEqual(render("{{ s|safe|upper }}", {"s": "<b>"}), "<B>")

    def test_wrong_input_types_raise_type_error(self):
        with self.assertRaises(TypeError):
            render(1, {})
        with self.assertRaises(TypeError):
            render("{{ name }}", [])

    def test_missing_path_segment_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ user.name }}", {"user": {}})

    def test_invalid_placeholders_raise_value_error(self):
        invalid_templates = (
            "{{ }}",
            "{{ name| }}",
            "{{ name||upper }}",
            "{{ name|unknown }}",
            "{{ bad-name }}",
            "{{ user..name }}",
            "{{ outer {{ inner }} }}",
            "before {{ name",
            "before name }}",
        )
        for template in invalid_templates:
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"name": "Ada", "outer": "x", "inner": "y"})


if __name__ == "__main__":
    unittest.main()
