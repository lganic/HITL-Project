import unittest

from word_freq import top_words


class TopWordsTests(unittest.TestCase):
    def test_returns_word_count_tuples_in_descending_frequency_order(self):
        result = top_words("pear apple pear", 2)

        self.assertEqual(result, [("pear", 2), ("apple", 1)])
        self.assertTrue(all(isinstance(item, tuple) and len(item) == 2 for item in result))

    def test_separators_and_case_folding(self):
        self.assertEqual(
            top_words("Pear, apple pear! 123", 10),
            [("pear", 2), ("apple", 1)],
        )

    def test_unicode_alphabetic_words_are_case_folded(self):
        self.assertEqual(top_words("Äpfel äPFEL", 10), [("äpfel", 2)])
        self.assertEqual(top_words("Straße STRASSE", 10), [("strasse", 2)])

    def test_equal_counts_follow_first_appearance(self):
        self.assertEqual(
            top_words("pear apple plum apple pear", 3),
            [("pear", 2), ("apple", 2), ("plum", 1)],
        )

    def test_returns_at_most_n_distinct_words(self):
        self.assertEqual(top_words("pear apple plum", 2), [("pear", 1), ("apple", 1)])
        self.assertEqual(
            top_words("pear apple", 10),
            [("pear", 1), ("apple", 1)],
        )

    def test_nonpositive_n_returns_empty_list(self):
        self.assertEqual(top_words("pear apple", 0), [])
        self.assertEqual(top_words("pear apple", -1), [])

    def test_input_without_words_returns_empty_list(self):
        self.assertEqual(top_words("123 !? --", 5), [])


if __name__ == "__main__":
    unittest.main()
