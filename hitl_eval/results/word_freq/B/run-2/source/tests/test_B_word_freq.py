import unittest

from word_freq import top_words


class TopWordsTests(unittest.TestCase):
    def test_returns_ranked_two_element_tuples(self):
        result = top_words("pear apple pear", 2)
        self.assertEqual(result, [("pear", 2), ("apple", 1)])
        for item in result:
            self.assertIsInstance(item, tuple)
            self.assertEqual(len(item), 2)
            self.assertIsInstance(item[0], str)
            self.assertIsInstance(item[1], int)

    def test_casefolds_unicode_and_splits_on_nonletters(self):
        result = top_words("Straße123STRASSE—Pear,apple!", 10)
        self.assertEqual(result, [("strasse", 2), ("pear", 1), ("apple", 1)])

    def test_equal_counts_keep_first_appearance_order(self):
        self.assertEqual(
            top_words("b a c a b d", 3),
            [("b", 2), ("a", 2), ("c", 1)],
        )

    def test_returns_all_distinct_words_when_limit_exceeds_count(self):
        self.assertEqual(
            top_words("pear apple", 5),
            [("pear", 1), ("apple", 1)],
        )

    def test_nonpositive_limit_returns_empty_list(self):
        self.assertEqual(top_words("pear apple", 0), [])
        self.assertEqual(top_words("pear apple", -1), [])

    def test_input_without_alphabetic_words_returns_empty_list(self):
        self.assertEqual(top_words("123 !!! —", 3), [])


if __name__ == "__main__":
    unittest.main()
