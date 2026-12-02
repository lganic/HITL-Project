import unittest

from slug import slugify


class SlugifyAcceptanceTests(unittest.TestCase):
    def test_public_function_returns_string(self):
        self.assertIsInstance(slugify("Hello World"), str)

    def test_normalizes_title_and_trims_separators(self):
        self.assertEqual(slugify("  Hello, World! "), "hello-world")

    def test_collapses_runs_of_non_alphanumeric_characters(self):
        self.assertEqual(slugify("one  --..  two"), "one-two")

    def test_empty_and_non_alphanumeric_titles_return_empty_string(self):
        for title in ("", "   ", "--- ... !!!"):
            with self.subTest(title=title):
                self.assertEqual(slugify(title), "")

    def test_retains_unicode_letters_and_digits_without_transliteration(self):
        self.assertEqual(slugify("Café 東京 １２"), "café-東京-１２")

    def test_truncation_removes_trailing_hyphen(self):
        self.assertEqual(slugify("red fox", max_length=4), "red")

    def test_truncation_may_cut_off_a_word_and_respects_length(self):
        result = slugify("red fox", max_length=5)
        self.assertEqual(result, "red-f")
        self.assertLessEqual(len(result), 5)

    def test_zero_length_limit_returns_empty_string(self):
        self.assertEqual(slugify("red fox", max_length=0), "")

    def test_non_string_title_raises_type_error(self):
        for title in (None, 42):
            with self.subTest(title=title):
                with self.assertRaises(TypeError):
                    slugify(title)

    def test_invalid_max_length_types_raise_type_error(self):
        for max_length in (True, False, 1.5, "3"):
            with self.subTest(max_length=max_length):
                with self.assertRaises(TypeError):
                    slugify("title", max_length=max_length)

    def test_negative_max_length_raises_value_error(self):
        with self.assertRaises(ValueError):
            slugify("title", max_length=-1)


if __name__ == "__main__":
    unittest.main()
