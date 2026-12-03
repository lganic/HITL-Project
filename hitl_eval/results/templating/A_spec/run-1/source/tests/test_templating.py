import unittest

from templating import render


class RenderTests(unittest.TestCase):
    def test_whitespace_and_literal_braces(self):
        self.assertEqual(render("{x} a { b } {{name}}/{{   name   }}", {"name": "N"}),
                         "{x} a { b } N/N")

    def test_dotted_mapping_and_attributes(self):
        class User:
            name = "Ada"

        self.assertEqual(render("{{ user.name }} {{ data.deep.value }}", {
            "user": User(), "data": {"deep": {"value": 4}}
        }), "Ada 4")

    def test_missing_name_reports_full_path(self):
        with self.assertRaisesRegex(KeyError, "user.email"):
            render("{{ user.email }}", {"user": {}})

    def test_filters_escaping_and_safe(self):
        context = {"s": '<b "X">', "name": "jANE DOE"}
        self.assertEqual(render("{{ s|upper }}", context), "&lt;B &quot;X&quot;&gt;")
        self.assertEqual(render("{{ s|upper|safe }}", context), '<B "X">')
        self.assertEqual(render("{{ name | lower | title }}", context), "Jane Doe")

    def test_none_and_non_string_values(self):
        self.assertEqual(render("{{ none }}:{{ number }}", {
            "none": None, "number": 12
        }), ":12")

    def test_invalid_placeholders_and_filters(self):
        for template in ("{{ name", "{{ }}"):
            with self.subTest(template=template), self.assertRaises(ValueError):
                render(template, {"name": "x"})
        with self.assertRaisesRegex(ValueError, "mystery"):
            render("{{ name|mystery }}", {"name": "x"})


if __name__ == "__main__":
    unittest.main()
