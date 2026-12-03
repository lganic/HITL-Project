import unittest

from slug import slugify


class SlugifyAcceptanceTests(unittest.TestCase):
    def test_public_function_returns_string(self):
        result = slugify("Hello, World!")
        self.assertIsInstance(result, str)
        self.assertEqual(result, "hello-world")

    def test_normalizes_and_collapses_runs_of_separators(self):
        self.assertEqual(slugify("  Hello, World! "), "hello-world")
        self.assertEqual(slugify("A   --!! B"), "a-b")

    def test_empty_and_non_alphanumeric_titles_return_empty_string(self):
        self.assertEqual(slugify(""), "")
        self.assertEqual(slugify("!!! -- "), "")

    def test_retains_unicode_letters_and_digits_without_transliteration(self):
        self.assertEqual(slugify("CAFÉ １２"), "café-１２")

    def test_truncation_respects_limit_and_removes_trailing_hyphen(self):
        for limit in range(8):
            with self.subTest(limit=limit):
                result = slugify("alpha beta", max_length=limit)
                self.assertLessEqual(len(result), limit)
                self.assertFalse(result.endswith("-"))
        self.assertEqual(slugify("alpha beta", max_length=6), "alpha")
        self.assertEqual(slugify("alpha beta", max_length=0), "")

    def test_invalid_title_and_max_length_types_raise_type_error(self):
        for title in (None, 123):
            with self.subTest(title=title):
                with self.assertRaises(TypeError):
                    slugify(title)

        for max_length in (1.5, "2", True):
            with self.subTest(max_length=max_length):
                with self.assertRaises(TypeError):
                    slugify("title", max_length=max_length)

    def test_negative_max_length_raises_value_error(self):
        with self.assertRaises(ValueError):
            slugify("title", max_length=-1)


if __name__ == "__main__":
    unittest.main()
