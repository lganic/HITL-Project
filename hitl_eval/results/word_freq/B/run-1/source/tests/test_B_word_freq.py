import unittest

from word_freq import top_words


class TestTopWordsResults(unittest.TestCase):
    def test_frequency_order_ties_and_result_shape(self):
        result = top_words("zeta beta alpha zeta beta alpha pear", 4)

        self.assertEqual(result, [("alpha", 2), ("beta", 2), ("zeta", 2), ("pear", 1)])
        self.assertIsInstance(result, list)
        for item in result:
            self.assertIsInstance(item, tuple)
            self.assertEqual(len(item), 2)
            self.assertIsInstance(item[0], str)
            self.assertIsInstance(item[1], int)

    def test_zero_and_more_than_distinct_word_limit(self):
        self.assertEqual(top_words("one two one", 0), [])
        self.assertEqual(top_words("one two one", 10), [("one", 2), ("two", 1)])
        self.assertEqual(top_words("", 3), [])


class TestTopWordsTokenization(unittest.TestCase):
    def test_nonletters_separate_tokens_and_are_excluded(self):
        result = top_words("ab12cd ef_gh O'Neil x-y", 20)
        self.assertEqual(
            result,
            [("ab", 1), ("cd", 1), ("ef", 1), ("gh", 1), ("neil", 1), ("o", 1), ("x", 1), ("y", 1)],
        )

    def test_casefolding_and_unicode_letters(self):
        self.assertEqual(top_words("Straße STRASSE ÉCOLE école", 10), [("strasse", 2), ("école", 2)])

    def test_combining_marks_separate_tokens_without_normalization(self):
        self.assertEqual(top_words("cafe\u0301 café", 10), [("cafe", 1), ("café", 1)])


class TestTopWordsValidation(unittest.TestCase):
    def test_rejects_invalid_text_types(self):
        for text in (None, 1, False):
            with self.subTest(text=text):
                with self.assertRaises(TypeError):
                    top_words(text, 1)

    def test_rejects_invalid_n_types_including_bool(self):
        for n in (True, False, 1.0, "1"):
            with self.subTest(n=n):
                with self.assertRaises(TypeError):
                    top_words("word", n)

    def test_rejects_negative_n(self):
        with self.assertRaises(ValueError):
            top_words("word", -1)

    def test_accepts_str_and_int_subclasses(self):
        class TextSubclass(str):
            pass

        class IntSubclass(int):
            pass

        self.assertEqual(top_words(TextSubclass("A a"), IntSubclass(1)), [("a", 2)])


if __name__ == "__main__":
    unittest.main()
