import unittest

from slug import slugify


class SlugifyAcceptanceTests(unittest.TestCase):
    def test_title_must_be_a_string(self):
        with self.assertRaises(TypeError):
            slugify(123)

    def test_title_is_validated_before_max_length(self):
        with self.assertRaises(TypeError):
            slugify(123, -1)

    def test_nfkd_normalization_and_lowercase(self):
        self.assertEqual(slugify("Café déjà"), "cafe-deja")

    def test_discards_non_ascii_and_collapses_ascii_separators(self):
        self.assertEqual(slugify("A☃B__ C"), "ab-c")

    def test_empty_or_non_alphanumeric_title_returns_empty_slug(self):
        self.assertEqual(slugify(""), "")
        self.assertEqual(slugify("☃"), "")

    def test_unlimited_slug(self):
        title = "a" * 200
        self.assertEqual(slugify(title), title)

    def test_max_length_truncates_completed_slug(self):
        self.assertEqual(slugify("alpha beta", 7), "alpha-b")

    def test_truncation_removes_trailing_hyphen(self):
        self.assertEqual(slugify("alpha beta", 6), "alpha")

    def test_zero_max_length_returns_empty_string(self):
        self.assertEqual(slugify("alpha", 0), "")

    def test_negative_max_length_raises_value_error(self):
        with self.assertRaises(ValueError):
            slugify("alpha", -1)

    def test_non_integer_max_length_raises_type_error(self):
        with self.assertRaises(TypeError):
            slugify("alpha", 1.5)

    def test_boolean_max_length_raises_type_error(self):
        with self.assertRaises(TypeError):
            slugify("alpha", True)


if __name__ == "__main__":
    unittest.main()
