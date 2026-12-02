import unittest

from word_freq import top_words


class TopWordsAcceptanceTests(unittest.TestCase):
    def test_public_function_accepts_text_and_n_returns_list_of_tuples(self):
        result = top_words("pear pear plum", 2)

        self.assertIsInstance(result, list)
        self.assertEqual(result, [("pear", 2), ("plum", 1)])
        self.assertTrue(all(isinstance(item, tuple) and len(item) == 2 for item in result))

    def test_normalizes_to_lowercase_and_counts_distinct_words(self):
        self.assertEqual(
            top_words("Apple apple APPLE, banana!", 10),
            [("apple", 3), ("banana", 1)],
        )

    def test_non_alphanumeric_characters_separate_unicode_tokens(self):
        self.assertEqual(
            top_words("café, 猫! 42", 10),
            [("café", 1), ("猫", 1), ("42", 1)],
        )

    def test_equal_counts_are_ordered_by_first_appearance(self):
        self.assertEqual(
            top_words("z a z a m", 10),
            [("z", 2), ("a", 2), ("m", 1)],
        )

    def test_positive_limit_returns_at_most_n_entries(self):
        self.assertEqual(top_words("a b a c", 2), [("a", 2), ("b", 1)])

    def test_limit_larger_than_distinct_word_count_returns_all_words(self):
        self.assertEqual(top_words("a b a", 10), [("a", 2), ("b", 1)])

    def test_empty_whitespace_and_tokenless_text_return_empty_list(self):
        self.assertEqual(top_words("", 3), [])
        self.assertEqual(top_words(" \t\n", 3), [])
        self.assertEqual(top_words("... !!!", 3), [])

    def test_non_positive_limit_returns_empty_list(self):
        self.assertEqual(top_words("a b a", 0), [])
        self.assertEqual(top_words("a b a", -1), [])


if __name__ == "__main__":
    unittest.main()
