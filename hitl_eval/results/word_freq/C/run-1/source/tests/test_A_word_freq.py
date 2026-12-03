import unittest

from word_freq import top_words


class TopWordsTests(unittest.TestCase):
    def test_counts_and_result_limit(self):
        self.assertEqual(top_words("pear apple pear plum pear apple", 2), [("pear", 3), ("apple", 2)])
        self.assertEqual(top_words("pear apple", 5), [("apple", 1), ("pear", 1)])

    def test_unicode_normalization_and_casefolding(self):
        self.assertEqual(top_words("Cafe\u0301 CAFÉ Straße STRASSE", 10), [("café", 2), ("strasse", 2)])

    def test_word_boundaries_and_apostrophes(self):
        result = top_words("don't don’t well-known 2024 rock'n'roll", 10)
        self.assertEqual(result, [("don't", 1), ("don’t", 1), ("known", 1), ("rock'n'roll", 1), ("well", 1)])

    def test_frequency_then_alphabetical_order(self):
        self.assertEqual(top_words("pear plum apple plum pear", 3), [("pear", 2), ("plum", 2), ("apple", 1)])
        self.assertEqual(top_words("pear plum apple", 3), [("apple", 1), ("pear", 1), ("plum", 1)])

    def test_empty_delimiter_only_and_zero_limit(self):
        self.assertEqual(top_words("", 5), [])
        self.assertEqual(top_words("--- 2024 !!!", 5), [])
        self.assertEqual(top_words("word", 0), [])

    def test_invalid_arguments(self):
        for text in (None, 123):
            with self.subTest(text=text):
                with self.assertRaises(TypeError):
                    top_words(text, 1)

        for n in ("1", 1.5, True):
            with self.subTest(n=n):
                with self.assertRaises(TypeError):
                    top_words("word", n)

        with self.assertRaises(ValueError):
            top_words("word", -1)


if __name__ == "__main__":
    unittest.main()
