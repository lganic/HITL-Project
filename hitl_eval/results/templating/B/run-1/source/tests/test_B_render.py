import unittest

from templating import render


class RenderAcceptanceTests(unittest.TestCase):
    def test_req1_returns_rendered_string_and_preserves_literal_text(self):
        result = render("before {single} {{ name }} after", {"name": "Ada"})
        self.assertIsInstance(result, str)
        self.assertEqual(result, "before {single} Ada after")

    def test_req1_empty_template_returns_empty_string(self):
        self.assertEqual(render("", {}), "")

    def test_req2_renders_multiple_placeholders_and_trims_identifier(self):
        self.assertEqual(
            render("{{ first }} and {{second}}", {"first": "Ada", "second": "Lin"}),
            "Ada and Lin",
        )

    def test_req2_accepts_dict_subclass_and_uses_identifier_as_single_key(self):
        class Context(dict):
            pass

        self.assertEqual(render("{{ _name }}", Context({"_name": "value"})), "value")

    def test_req3_applies_filters_in_written_order(self):
        self.assertEqual(
            render("{{ name | lower | title }}", {"name": "hELLo wORLD"}),
            "Hello World",
        )
        self.assertEqual(
            render("{{ name|upper }} / {{ name|lower }} / {{ name|title }}", {"name": "aDa lIN"}),
            "ADA LIN / ada lin / Ada Lin",
        )

    def test_req3_converts_values_to_strings_and_does_not_escape_output(self):
        self.assertEqual(render("<{{ value }}>", {"value": "<Hi&>"}), "<<Hi&>>")
        self.assertEqual(render("{{ value }}", {"value": 42}), "42")

    def test_req4_rejects_non_string_template_and_non_dict_context(self):
        with self.assertRaises(TypeError):
            render(123, {})
        with self.assertRaises(TypeError):
            render("plain text", [])

    def test_req4_type_validation_precedes_template_parsing(self):
        with self.assertRaises(TypeError):
            render("{{ unmatched", [])

    def test_req4_missing_context_key_raises_key_error(self):
        with self.assertRaises(KeyError):
            render("{{ missing }}", {})

    def test_req4_rejects_invalid_placeholder_syntax_and_delimiters(self):
        malformed_templates = [
            "{{}}",
            "{{name|}}",
            "{{|upper}}",
            "{{user.name}}",
            "{{user[0]}}",
            "{{name",
            "name}}",
            "{{na{{me}}}",
        ]
        for template in malformed_templates:
            with self.subTest(template=template):
                with self.assertRaises(ValueError):
                    render(template, {"name": "value"})

    def test_req4_rejects_unsupported_filter(self):
        with self.assertRaises(ValueError):
            render("{{ name|unknown }}", {"name": "value"})

    def test_req4_parses_entire_template_before_looking_up_values(self):
        with self.assertRaises(ValueError):
            render("{{ missing }} then {{ unmatched", {})


if __name__ == "__main__":
    unittest.main()
