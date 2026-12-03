import unittest

from word_freq import top_words


class TopWordsTests(unittest.TestCase):
    def test_counts_and_frequency_order(self):
        self.assertEqual(
            top_words("Banana apple APPLE banana pear", 3),
            [("apple", 2), ("banana", 2), ("pear", 1)],
        )

    def test_ties_use_unicode_lexical_order(self):
        self.assertEqual(top_words("ä z a", 3), [("a", 1), ("z", 1), ("ä", 1)])

    def test_casefolding_merges_tokens(self):
        self.assertEqual(top_words("Straße STRASSE", 1), [("strasse", 2)])

    def test_nonletters_separate_and_are_excluded(self):
        self.assertEqual(
            top_words("can't foo_bar a1b x-y", 20),
            [("a", 1), ("b", 1), ("bar", 1), ("can", 1), ("foo", 1),
             ("t", 1), ("x", 1), ("y", 1)],
        )

    def test_combining_mark_separates_tokens(self):
        self.assertEqual(top_words("cafe\u0301 café", 5), [("cafe", 1), ("café", 1)])

    def test_zero_limit_returns_empty_list(self):
        self.assertEqual(top_words("one two", 0), [])

    def test_limit_larger_than_distinct_word_count_returns_all(self):
        self.assertEqual(top_words("one two one", 10), [("one", 2), ("two", 1)])

    def test_invalid_text_type_raises_type_error(self):
        for text in (None, 1, b"word"):
            with self.subTest(text=text):
                with self.assertRaises(TypeError):
                    top_words(text, 1)

    def test_invalid_n_type_and_bool_raise_type_error(self):
        for n in ("1", 1.0, True, False):
            with self.subTest(n=n):
                with self.assertRaises(TypeError):
                    top_words("word", n)

    def test_negative_n_raises_value_error(self):
        with self.assertRaises(ValueError):
            top_words("word", -1)


if __name__ == "__main__":
    unittest.main()
