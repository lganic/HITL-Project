import unittest

from slug import slugify


class HiddenSlug(unittest.TestCase):
    def test_I0_basic(self):
        self.assertEqual(slugify("Hello World"), "hello-world")

    def test_I1_collapse_and_trim(self):
        self.assertEqual(slugify("  Hello,   World!! "), "hello-world")
        self.assertEqual(slugify("a--b__c"), "a-b-c")

    def test_I1_digits_kept(self):
        self.assertEqual(slugify("Top 10 Tips"), "top-10-tips")

    def test_I2_transliterate_accents(self):
        self.assertEqual(slugify("Café Niño über"), "cafe-nino-uber")

    def test_I2_non_ascii_is_separator(self):
        self.assertEqual(slugify("Tokyo 東京 guide"), "tokyo-guide")
        self.assertEqual(slugify("a東b"), "a-b")

    def test_I3_apostrophes_removed(self):
        self.assertEqual(slugify("Don't Panic"), "dont-panic")
        self.assertEqual(slugify("Rock’n’Roll"), "rocknroll")

    def test_I4_word_boundary(self):
        self.assertEqual(slugify("The quick brown fox", max_length=15), "the-quick-brown")
        self.assertEqual(slugify("The quick brown fox", max_length=14), "the-quick")
        self.assertEqual(slugify("The quick brown fox", max_length=4), "the")

    def test_I4_long_first_word_cut(self):
        self.assertEqual(slugify("Supercalifragilistic word", max_length=5), "super")

    def test_I4_none_is_unlimited(self):
        self.assertEqual(slugify("The quick brown fox", max_length=None), "the-quick-brown-fox")

    def test_I4_invalid_max_length(self):
        with self.assertRaises(ValueError):
            slugify("abc", max_length=0)

    def test_I5_empty_result_rejected(self):
        for bad in ("!!!", "", "東京"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                slugify(bad)

    def test_I6_non_string(self):
        for bad in (None, 42):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                slugify(bad)

    def test_I7_ampersand(self):
        self.assertEqual(slugify("Salt & Pepper"), "salt-and-pepper")
        self.assertEqual(slugify("R&D"), "r-and-d")


if __name__ == "__main__":
    unittest.main()
