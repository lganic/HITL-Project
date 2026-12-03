import unittest

from templating import render


class RenderAcceptanceTests(unittest.TestCase):
    def test_req1_returns_rendered_string_and_preserves_literal_text(self):
        result = render("Hello {{ name }}!", {"name": "Ada"})
        self.assertEqual(result, "Hello Ada!")
        self.assertIsInstance(result, str)

    def test_req1_empty_template_returns_empty_string(self):
        self.assertEqual(render("", {}), "")

    def test_req1_does_not_transform_literal_or_inserted_text(self):
        self.assertEqual(
            render("<b>{{ value }}</b> {literal}", {"value": "<Ada>"}),
            "<b><Ada></b> {literal}",
        )

    def test_req2_renders_multiple_identifiers_and_ignores_surrounding_whitespace(self):
        self.assertEqual(
            render("{{ first }} and {{  second  }}", {"first": "A", "second": "B"}),
            "A and B",
        )

    def test_req2_accepts_dict_subclasses(self):
        class Context(dict):
            pass

        self.assertEqual(render("{{ name }}", Context(name="Ada")), "Ada")

    def test_req2_rejects_dotted_and_indexed_lookup(self):
        for template in ("{{ user.name }}", "{{ items[0] }}"):
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"user.name": "Ada", "items[0]": "first"})

    def test_req3_supports_each_filter_and_applies_chains_in_order(self):
        context = {"upper_value": "hello world", "lower_value": "HELLO", "chain": "hELLO wORLD"}
        self.assertEqual(render("{{ upper_value|upper }}", context), "HELLO WORLD")
        self.assertEqual(render("{{ lower_value|lower }}", context), "hello")
        self.assertEqual(render("{{ upper_value|title }}", context), "Hello World")
        self.assertEqual(render("{{ chain|lower|title }}", context), "Hello World")

    def test_req3_converts_context_values_to_strings_before_filtering(self):
        self.assertEqual(render("{{ count|upper }}", {"count": 42}), "42")

    def test_req3_ignores_whitespace_around_filter_names(self):
        self.assertEqual(render("{{ name | upper | lower }}", {"name": "Ada"}), "ada")

    def test_req4_rejects_non_string_template_and_non_dict_context(self):
        with self.assertRaises(TypeError):
            render(12, {})
        with self.assertRaises(TypeError):
            render("{{ name }}", [("name", "Ada")])

    def test_req4_missing_context_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ missing }}", {})

    def test_req4_rejects_malformed_placeholders_and_delimiters(self):
        malformed = (
            "{{ name",
            "name }}",
            "{{}}",
            "{{ |upper }}",
            "{{ name||upper }}",
            "{{ outer {{ inner }} }}",
            "{{ name|unknown }}",
        )
        for template in malformed:
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"name": "Ada", "outer": "x", "inner": "y"})

    def test_req4_parses_entire_template_before_looking_up_values(self):
        with self.assertRaises(ValueError):
            render("{{ missing }} {{ name|unknown }}", {})


if __name__ == "__main__":
    unittest.main()
