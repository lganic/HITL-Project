import unittest
from types import SimpleNamespace

from templating import render


class HiddenTemplating(unittest.TestCase):
    def test_I0_basic(self):
        self.assertEqual(render("Hello {{ name }}!", {"name": "Ada"}), "Hello Ada!")

    def test_I0_multiple_placeholders(self):
        self.assertEqual(render("{{ a }}-{{ b }}", {"a": "x", "b": "y"}), "x-y")

    def test_I1_whitespace_optional(self):
        self.assertEqual(render("{{name}}", {"name": "Ada"}), "Ada")
        self.assertEqual(render("{{   name   }}", {"name": "Ada"}), "Ada")

    def test_I1_single_braces_untouched(self):
        self.assertEqual(render("a { b } c", {}), "a { b } c")
        self.assertEqual(render("{x} {{ x }}", {"x": 1}), "{x} 1")

    def test_I2_dotted_dict(self):
        self.assertEqual(render("{{ user.name }}", {"user": {"name": "Ada"}}), "Ada")

    def test_I2_dotted_attribute(self):
        self.assertEqual(render("{{ user.name }}", {"user": SimpleNamespace(name="Bo")}), "Bo")

    def test_I2_deep_mixed(self):
        context = {"a": SimpleNamespace(b={"c": "deep"})}
        self.assertEqual(render("{{ a.b.c }}", context), "deep")

    def test_I3_missing_raises_with_name(self):
        with self.assertRaises(KeyError) as cm:
            render("{{ user.email }}", {"user": {"name": "x"}})
        self.assertIn("user.email", str(cm.exception))

    def test_I3_missing_top_level(self):
        with self.assertRaises(KeyError):
            render("Hi {{ nobody }}", {})

    def test_I4_escaped_by_default(self):
        self.assertEqual(render("{{ x }}", {"x": '<b>Tom & "Jerry"</b>'}),
                         "&lt;b&gt;Tom &amp; &quot;Jerry&quot;&lt;/b&gt;")

    def test_I4_safe_filter(self):
        self.assertEqual(render("{{ x|safe }}", {"x": "<b>hi</b>"}), "<b>hi</b>")

    def test_I4_template_text_not_escaped(self):
        self.assertEqual(render("<p>{{ x }}</p>", {"x": "a"}), "<p>a</p>")

    def test_I5_filters(self):
        self.assertEqual(render("{{ x|upper }} {{ x|lower }} {{ x|title }}", {"x": "hELLO wORLD"}),
                         "HELLO WORLD hello world Hello World")

    def test_I5_chained_with_spaces(self):
        self.assertEqual(render("{{ name | lower | title }}", {"name": "aDA lOVELACE"}), "Ada Lovelace")

    def test_I5_unknown_filter(self):
        with self.assertRaises(ValueError) as cm:
            render("{{ x|shout }}", {"x": "hi"})
        self.assertIn("shout", str(cm.exception))

    def test_I6_non_strings(self):
        self.assertEqual(render("{{ n }} {{ f }}", {"n": 42, "f": 3.5}), "42 3.5")

    def test_I6_none_is_empty(self):
        self.assertEqual(render("[{{ n }}]", {"n": None}), "[]")

    def test_I7_unterminated(self):
        with self.assertRaises(ValueError):
            render("Hello {{ name", {"name": "Ada"})

    def test_I7_empty_placeholder(self):
        with self.assertRaises(ValueError):
            render("Hello {{ }}", {})

    def test_I8_filters_before_escaping(self):
        self.assertEqual(render("{{ s|upper }}", {"s": "<b>"}), "&lt;B&gt;")
        self.assertEqual(render("{{ s|upper|safe }}", {"s": "<b>"}), "<B>")


if __name__ == "__main__":
    unittest.main()
