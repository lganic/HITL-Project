import unittest

from templating import render


class ChangeDefault(unittest.TestCase):
    def test_C1_missing_uses_default(self):
        self.assertEqual(render('Hi {{ nickname|default:"friend" }}', {}), "Hi friend")

    def test_C1_none_and_empty_use_default(self):
        self.assertEqual(render('{{ n|default:"friend" }}', {"n": None}), "friend")
        self.assertEqual(render('{{ n|default:"friend" }}', {"n": ""}), "friend")

    def test_C2_present_value_wins(self):
        self.assertEqual(render('{{ n|default:"friend" }}', {"n": "Bo"}), "Bo")

    def test_C2_argument_with_spaces(self):
        self.assertEqual(render('{{ n|default:"no name given" }}', {}), "no name given")

    def test_C3_chained_after_default(self):
        self.assertEqual(render('{{ x|default:"anon"|upper }}', {}), "ANON")

    def test_C3_default_is_escaped(self):
        self.assertEqual(render('{{ x|default:"<none>" }}', {}), "&lt;none&gt;")

    def test_C4_dotted_missing_paths(self):
        self.assertEqual(render('{{ user.nick|default:"x" }}', {"user": {}}), "x")
        self.assertEqual(render('{{ user.nick|default:"x" }}', {}), "x")

    def test_C5_missing_without_default_still_raises(self):
        with self.assertRaises(KeyError):
            render("{{ nobody }}", {})


if __name__ == "__main__":
    unittest.main()
