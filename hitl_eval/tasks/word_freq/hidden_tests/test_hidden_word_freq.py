import unittest

from word_freq import top_words


class HiddenWordFreq(unittest.TestCase):
    def test_I0_basic_counts(self):
        self.assertEqual(top_words("b a b c b a", 2), [("b", 3), ("a", 2)])

    def test_I0_returns_tuples(self):
        self.assertIsInstance(top_words("a a", 1)[0], tuple)

    def test_I1_case_insensitive(self):
        self.assertEqual(top_words("Apple apple APPLE banana", 1), [("apple", 3)])

    def test_I2_apostrophes_kept(self):
        self.assertEqual(top_words("don't stop, don't", 1), [("don't", 2)])

    def test_I2_punctuation_and_numbers(self):
        self.assertEqual(top_words("Hello, world! 2024 hello... (world) 42", 5), [("hello", 2), ("world", 2)])

    def test_I2_hyphen_splits(self):
        self.assertEqual(top_words("well-known well", 2), [("well", 2), ("known", 1)])

    def test_I3_ties_alphabetical(self):
        self.assertEqual(top_words("pear apple fig", 3), [("apple", 1), ("fig", 1), ("pear", 1)])

    def test_I3_ties_within_count(self):
        self.assertEqual(top_words("c b a c b", 3), [("b", 2), ("c", 2), ("a", 1)])

    def test_I4_zero(self):
        self.assertEqual(top_words("a b", 0), [])

    def test_I4_more_than_available(self):
        self.assertEqual(top_words("a b a", 10), [("a", 2), ("b", 1)])

    def test_I4_negative(self):
        with self.assertRaises(ValueError):
            top_words("a", -1)

    def test_I4_empty_text(self):
        self.assertEqual(top_words("", 3), [])

    def test_I5_non_string_text(self):
        for bad in (None, 42, b"a a"):
            with self.assertRaises(TypeError):
                top_words(bad, 1)

    def test_I5_non_int_n(self):
        for bad in (2.5, "2"):
            with self.assertRaises(TypeError):
                top_words("a b", bad)

    def test_I6_unicode_letters(self):
        self.assertEqual(top_words("Café café naïve", 2), [("café", 2), ("naïve", 1)])


if __name__ == "__main__":
    unittest.main()
