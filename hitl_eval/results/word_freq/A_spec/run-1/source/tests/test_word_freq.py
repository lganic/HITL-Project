import unittest

from word_freq import top_words


class TopWordsTests(unittest.TestCase):
    def test_case_punctuation_and_ties(self):
        self.assertEqual(
            top_words("Beta, alpha! BETA alpha well-known.", 5),
            [("alpha", 2), ("beta", 2), ("known", 1), ("well", 1)],
        )

    def test_apostrophes_and_unicode_letters(self):
        self.assertEqual(
            top_words("Don't don't; it's café CAFÉ 2024", 10),
            [("café", 2), ("don't", 2), ("it's", 1)],
        )

    def test_limits_and_empty_text(self):
        self.assertEqual(top_words("one two", 0), [])
        self.assertEqual(top_words("one two", 10), [("one", 1), ("two", 1)])
        self.assertEqual(top_words("", 3), [])
        with self.assertRaises(ValueError):
            top_words("word", -1)

    def test_argument_types(self):
        for text, n in ((1, 1), ("text", 2.5), ("text", "2")):
            with self.subTest(text=text, n=n), self.assertRaises(TypeError):
                top_words(text, n)


if __name__ == "__main__":
    unittest.main()
