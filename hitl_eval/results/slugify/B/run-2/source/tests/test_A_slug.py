import inspect
import unittest

import slug


class SlugifyAcceptanceTests(unittest.TestCase):
    def test_req1_public_signature_and_string_result(self):
        signature = inspect.signature(slug.slugify)
        self.assertEqual(list(signature.parameters), ["title", "max_length"])
        self.assertIsNone(signature.parameters["max_length"].default)

        title = "A Simple Title"
        result = slug.slugify(title)
        self.assertIsInstance(result, str)
        self.assertEqual(title, "A Simple Title")

    def test_req1_non_string_title_raises_type_error(self):
        for title in (None, 42, b"title"):
            with self.subTest(title=title):
                with self.assertRaises(TypeError):
                    slug.slugify(title)

    def test_req1_title_validation_precedes_max_length_validation(self):
        with self.assertRaises(TypeError):
            slug.slugify(None, -1)

    def test_req2_normalizes_and_collapses_separators(self):
        self.assertEqual(
            slug.slugify("  Crème___BRÛLÉE: 50% off!  "),
            "creme-brulee-50-off",
        )

    def test_req2_discards_non_ascii_characters(self):
        self.assertEqual(slug.slugify("a☃b"), "ab")

    def test_req2_omits_edge_separators_and_empty_results(self):
        self.assertEqual(slug.slugify("---Hello---"), "hello")
        self.assertEqual(slug.slugify(""), "")
        self.assertEqual(slug.slugify("☃✨"), "")

    def test_req3_unlimited_and_bounded_lengths(self):
        self.assertEqual(slug.slugify("alpha beta"), "alpha-beta")
        self.assertEqual(slug.slugify("alpha beta", 7), "alpha-b")

    def test_req3_removes_trailing_hyphen_after_truncation(self):
        self.assertEqual(slug.slugify("alpha beta", 6), "alpha")

    def test_req3_zero_length_returns_empty_string(self):
        self.assertEqual(slug.slugify("alpha", 0), "")

    def test_req3_invalid_max_length_values_raise(self):
        for max_length in (True, False, 1.5, "2"):
            with self.subTest(max_length=max_length):
                with self.assertRaises(TypeError):
                    slug.slugify("title", max_length)

        with self.assertRaises(ValueError):
            slug.slugify("title", -1)


if __name__ == "__main__":
    unittest.main()
