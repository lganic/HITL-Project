import unittest

from word_freq import top_words


class TopWordsTests(unittest.TestCase):
    def test_counts_words_and_limits_results(self):
        result = top_words("pear apple pear banana pear banana", 2)
        self.assertEqual(result, [("pear", 3), ("banana", 2)])
        self.assertIsInstance(result, list)
        self.assertTrue(all(isinstance(item, tuple) for item in result))

    def test_returns_all_words_when_limit_exceeds_distinct_count(self):
        self.assertEqual(
            top_words("one two one", 10),
            [("one", 2), ("two", 1)],
        )

    def test_ties_are_ordered_by_normalized_word(self):
        self.assertEqual(
            top_words("b a c b a c", 3),
            [("a", 2), ("b", 2), ("c", 2)],
        )

    def test_nfc_normalization_and_casefolding_are_used(self):
        self.assertEqual(
            top_words("CAFÉ cafe\u0301 Straße STRASSE", 10),
            [("café", 2), ("strasse", 2)],
        )

    def test_apostrophes_are_internal_only_and_other_delimiters_split(self):
        self.assertEqual(
            top_words("don't don’t well-known 2024 'edge' rock''n", 20),
            [("don't", 1), ("don’t", 1), ("edge", 1), ("known", 1),
             ("n", 1), ("rock", 1), ("well", 1)],
        )

    def test_unicode_alphabetic_letters_are_words(self):
        self.assertEqual(top_words("café café 猫", 10), [("café", 2), ("猫", 1)])

    def test_empty_and_delimiter_only_text_return_empty_list(self):
        self.assertEqual(top_words("", 5), [])
        self.assertEqual(top_words("--- 2024 ... '' ’", 5), [])

    def test_zero_limit_returns_empty_list(self):
        self.assertEqual(top_words("word another word", 0), [])

    def test_negative_limit_raises_value_error(self):
        with self.assertRaises(ValueError):
            top_words("word", -1)

    def test_non_integer_limit_raises_type_error(self):
        for invalid_n in (1.5, "2", True, False):
            with self.subTest(n=invalid_n):
                with self.assertRaises(TypeError):
                    top_words("word", invalid_n)

    def test_non_string_text_raises_type_error(self):
        for invalid_text in (None, 123, b"word"):
            with self.subTest(text=invalid_text):
                with self.assertRaises(TypeError):
                    top_words(invalid_text, 2)


if __name__ == "__main__":
    unittest.main()
