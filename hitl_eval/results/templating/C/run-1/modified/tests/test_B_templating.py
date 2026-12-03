import unittest

from templating import render


class TestTemplating(unittest.TestCase):
    def test_import_and_types(self):
        self.assertIsInstance(render("", {}), str)
        with self.assertRaises(TypeError):
            render(None, {})
        with self.assertRaises(TypeError):
            render("hello", [])

    def test_literal_text_single_braces_and_path_whitespace(self):
        self.assertEqual(
            render("{x} {{name}} / {{   name   }}", {"name": "Ada"}),
            "{x} Ada / Ada",
        )
        self.assertEqual(render("<b>literal</b>", {}), "<b>literal</b>")

    def test_dotted_lookup_conversion_and_independent_replacements(self):
        context = {
            "user": {"name": "Ada"},
            "count": 3,
            "nothing": None,
            "value": "{{ user.name }}",
        }
        self.assertEqual(
            render("{{ user.name }} {{count}} {{ nothing }} {{value}}", context),
            "Ada 3  {{ user.name }}",
        )

    def test_filter_order_whitespace_and_title_behavior(self):
        self.assertEqual(
            render("{{ word | lower | title }}", {"word": "hELLO wORLD"}),
            "Hello World",
        )
        self.assertEqual(
            render("{{ word|title }}", {"word": "they're HERE"}),
            "They&#x27;Re Here",
        )

    def test_safe_disables_escaping_regardless_of_position(self):
        context = {"s": "<b>"}
        self.assertEqual(render("{{ s|upper }}", context), "&lt;B&gt;")
        self.assertEqual(render("{{ s|upper|safe }}", context), "<B>")
        self.assertEqual(render("{{ s|safe|upper }}", context), "<B>")

    def test_placeholder_values_are_escaped_with_quotes_by_default(self):
        self.assertEqual(
            render("{{ value }}", {"value": "<a title=\"x'y\">&"}),
            "&lt;a title=&quot;x&#x27;y&quot;&gt;&amp;",
        )
        self.assertEqual(
            render("<i>{{ value }}</i>", {"value": "<b>"}),
            "<i>&lt;b&gt;</i>",
        )

    def test_missing_dotted_path_segment_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ user.name }}", {"user": {}})
        with self.assertRaises(KeyError):
            render("{{ absent }}", {})

    def test_invalid_placeholders_and_delimiters_raise_value_error(self):
        invalid_templates = (
            "{{ }}",
            "{{ user..name }}",
            "{{ user-name }}",
            "{{ naïve }}",
            "{{ name||upper }}",
            "{{ name| }}",
            "{{ |upper }}",
            "{{ name|unknown }}",
            "{{ name",
            "name }}",
            "{{ outer {{ inner }} }}",
        )
        for template in invalid_templates:
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"name": "Ada"})


if __name__ == "__main__":
    unittest.main()
