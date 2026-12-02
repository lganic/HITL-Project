import unittest

from word_freq import top_words


class TestTopWords(unittest.TestCase):
    def test_public_interface_returns_word_count_tuples(self):
        result = top_words("Hello hello", 2)
        self.assertIsInstance(result, list)
        self.assertEqual(result, [("hello", 2)])
        self.assertTrue(all(isinstance(item, tuple) and len(item) == 2 for item in result))

    def test_unicode_alphanumeric_tokens_are_lowercased(self):
        self.assertEqual(
            top_words("Été été 123 12-3", 10),
            [("été", 2), ("123", 1), ("12", 1), ("3", 1)],
        )

    def test_frequency_limit_and_first_appearance_tie_breaking(self):
        self.assertEqual(
            top_words("beta alpha beta gamma alpha delta beta", 3),
            [("beta", 3), ("alpha", 2), ("gamma", 1)],
        )

    def test_limit_above_distinct_word_count_returns_all_distinct_words(self):
        self.assertEqual(
            top_words("one two one", 10),
            [("one", 2), ("two", 1)],
        )

    def test_empty_or_whitespace_text_returns_empty_list(self):
        self.assertEqual(top_words("", 3), [])
        self.assertEqual(top_words(" \t\n", 3), [])

    def test_non_positive_limit_returns_empty_list(self):
        self.assertEqual(top_words("word word", 0), [])
        self.assertEqual(top_words("word word", -1), [])


if __name__ == "__main__":
    unittest.main()
