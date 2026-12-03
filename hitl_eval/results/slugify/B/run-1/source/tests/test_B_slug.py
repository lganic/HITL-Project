import unittest

from slug import slugify


class SlugifyAcceptanceTests(unittest.TestCase):
    def test_returns_string_and_handles_empty_or_punctuation_only_titles(self):
        self.assertEqual(slugify(""), "")
        self.assertEqual(slugify(" --...___ "), "")
        self.assertIsInstance(slugify("A title"), str)

    def test_normalizes_decomposed_accents_and_lowercases(self):
        self.assertEqual(slugify("Café Cafe\u0301"), "cafe-cafe")
        self.assertEqual(slugify("Déjà vu"), "deja-vu")

    def test_collapses_ascii_and_unicode_separators(self):
        self.assertEqual(slugify("  Hello,,, world!!  "), "hello-world")
        self.assertEqual(slugify("one___two"), "one-two")
        self.assertEqual(slugify("A—B"), "a-b")

    def test_output_contains_only_allowed_characters_without_boundary_hyphens(self):
        result = slugify("Café + tea / 42")
        self.assertEqual(result, "cafe-tea-42")
        self.assertTrue(all(character in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in result))
        self.assertFalse(result.startswith("-"))
        self.assertFalse(result.endswith("-"))

    def test_max_length_truncates_and_removes_trailing_hyphen(self):
        self.assertEqual(slugify("alpha beta", max_length=6), "alpha")
        self.assertEqual(slugify("alphabet", max_length=3), "alp")
        self.assertLessEqual(len(slugify("alpha beta", max_length=6)), 6)

    def test_zero_max_length_returns_empty_string(self):
        self.assertEqual(slugify("a title", max_length=0), "")

    def test_non_string_title_raises_type_error(self):
        for title in (None, 1, b"title"):
            with self.subTest(title=title):
                with self.assertRaises(TypeError):
                    slugify(title)

    def test_invalid_max_length_types_raise_type_error(self):
        for max_length in (True, False, 1.5, "3", []):
            with self.subTest(max_length=max_length):
                with self.assertRaises(TypeError):
                    slugify("title", max_length=max_length)

    def test_negative_max_length_raises_value_error(self):
        with self.assertRaises(ValueError):
            slugify("title", max_length=-1)


if __name__ == "__main__":
    unittest.main()
