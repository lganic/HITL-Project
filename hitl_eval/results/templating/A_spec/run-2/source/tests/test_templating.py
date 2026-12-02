import unittest

from templating import render


class RenderTests(unittest.TestCase):
    def test_whitespace_and_literal_braces(self):
        self.assertEqual(render("{x} a { b } {{name}}", {"name": "Ada"}), "{x} a { b } Ada")
        self.assertEqual(render("{{   name   }}", {"name": "Ada"}), "Ada")

    def test_dotted_mapping_and_attribute_lookup(self):
        class User:
            name = "Ada"

        self.assertEqual(render("{{ user.name }}", {"user": {"name": "Ada"}}), "Ada")
        self.assertEqual(render("{{ user.name }}", {"user": User()}), "Ada")
        self.assertEqual(render("{{ a.b.c }}", {"a": {"b": {"c": 3}}}), "3")

    def test_missing_name_reports_full_path(self):
        with self.assertRaises(KeyError) as caught:
            render("{{ user.email }}", {"user": {}})
        self.assertIn("user.email", str(caught.exception))

    def test_escaping_and_safe(self):
        context = {"s": '<b "x">&'}
        self.assertEqual(render("{{ s }}", context), "&lt;b &quot;x&quot;&gt;&amp;")
        self.assertEqual(render("{{ s|upper }}", {"s": "<b>"}), "&lt;B&gt;")
        self.assertEqual(render("{{ s|upper|safe }}", {"s": "<b>"}), "<B>")
        self.assertEqual(render("<b>{{ s }}</b>", {"s": "<i>"}), "<b>&lt;i&gt;</b>")

    def test_filters_chain_left_to_right(self):
        self.assertEqual(render("{{ name | lower | title }}", {"name": "ADA LOVELACE"}), "Ada Lovelace")

    def test_none_and_non_string_values(self):
        self.assertEqual(render("{{ a }}:{{ b }}", {"a": None, "b": 42}), ":42")

    def test_unknown_filter_and_malformed_placeholders(self):
        with self.assertRaisesRegex(ValueError, "mystery"):
            render("{{ name|mystery }}", {"name": "Ada"})
        for template in ("{{ name", "{{ }}", "{{   }}"):
            with self.subTest(template=template), self.assertRaises(ValueError):
                render(template, {"name": "Ada"})


if __name__ == "__main__":
    unittest.main()
