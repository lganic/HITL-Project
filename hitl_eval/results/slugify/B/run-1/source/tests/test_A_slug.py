import re
import unittest

from slug import slugify


class SlugifyTests(unittest.TestCase):
    def test_returns_string_and_handles_empty_or_punctuation_only_titles(self):
        self.assertEqual(slugify(""), "")
        self.assertEqual(slugify(" !!! ... "), "")
        self.assertIsInstance(slugify("Hello, world!"), str)

    def test_normalizes_unicode_and_uses_single_ascii_hyphen_separators(self):
        result = slugify("Crème brûlée — 東京")
        self.assertEqual(result, "creme-brulee")
        self.assertIsNotNone(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", result))

    def test_normalizes_compatibility_characters(self):
        self.assertEqual(slugify("ＡＢＣ １２３"), "abc-123")

    def test_unlimited_slug_has_only_allowed_characters_and_no_edge_hyphens(self):
        result = slugify("  Alpha___Beta  42  ")
        self.assertEqual(result, "alpha-beta-42")
        self.assertTrue(all(character in "abcdefghijklmnopqrstuvwxyz0123456789-" for character in result))
        self.assertFalse(result.startswith("-"))
        self.assertFalse(result.endswith("-"))

    def test_max_length_limits_output_and_zero_returns_empty_string(self):
        self.assertEqual(slugify("Alpha Beta", max_length=0), "")
        self.assertEqual(slugify("Alpha Beta", max_length=5), "alpha")
        self.assertLessEqual(len(slugify("Alpha Beta", max_length=5)), 5)

    def test_truncation_removes_trailing_hyphen_and_may_cut_within_a_word(self):
        self.assertEqual(slugify("Alpha Beta", max_length=6), "alpha")
        self.assertEqual(slugify("Alpha Beta", max_length=7), "alpha-b")

    def test_rejects_non_string_titles(self):
        for title in (None, 1, b"title", ["title"]):
            with self.subTest(title=title):
                with self.assertRaises(TypeError):
                    slugify(title)

    def test_rejects_invalid_max_length_types_including_boolean(self):
        for max_length in (True, False, 1.5, "3", []):
            with self.subTest(max_length=max_length):
                with self.assertRaises(TypeError):
                    slugify("title", max_length=max_length)

    def test_rejects_negative_max_length(self):
        with self.assertRaises(ValueError):
            slugify("title", max_length=-1)


if __name__ == "__main__":
    unittest.main()
