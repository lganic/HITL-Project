import unittest

from templating import render


class RenderTests(unittest.TestCase):
    def test_whitespace_and_literal_braces(self):
        self.assertEqual(render("{x} {{name}} a { b }", {"name": "N"}), "{x} N a { b }")
        self.assertEqual(render("{{   name   }}", {"name": "N"}), "N")

    def test_dotted_dict_and_attribute_lookup(self):
        class User:
            name = "Ada"

        self.assertEqual(render("{{ user.name }}", {"user": {"name": "Lin"}}), "Lin")
        self.assertEqual(render("{{ user.name }}", {"user": User()}), "Ada")
        self.assertEqual(render("{{ a.b.c }}", {"a": {"b": {"c": 7}}}), "7")

    def test_missing_name_reports_full_path(self):
        with self.assertRaises(KeyError) as error:
            render("{{ user.email }}", {"user": {}})
        self.assertIn("user.email", str(error.exception))

    def test_escaping_and_safe(self):
        context = {"s": '<b title="x">&'}
        self.assertEqual(render("{{ s }}", context), "&lt;b title=&quot;x&quot;&gt;&amp;")
        self.assertEqual(render("{{ s|upper }}", {"s": "<b>"}), "&lt;B&gt;")
        self.assertEqual(render("{{ s|upper|safe }}", {"s": "<b>"}), "<B>")
        self.assertEqual(render("<b>{{ s|safe }}</b>", {"s": "<i>"}), "<b><i></b>")

    def test_filter_chaining(self):
        self.assertEqual(render("{{ name | lower | title }}", {"name": "hELLO wORLD"}), "Hello World")
        with self.assertRaisesRegex(ValueError, "wat"):
            render("{{ name|wat }}", {"name": "x"})

    def test_none_and_malformed_placeholders(self):
        self.assertEqual(render("A{{ value }}B", {"value": None}), "AB")
        for template in ("{{ name", "{{ }}", "{{   }}"):
            with self.subTest(template=template), self.assertRaises(ValueError):
                render(template, {"name": "x"})


if __name__ == "__main__":
    unittest.main()
