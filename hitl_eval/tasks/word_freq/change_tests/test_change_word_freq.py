import unittest

from word_freq import top_words


class ChangeStopwords(unittest.TestCase):
    def test_C1_stopwords_excluded_case_insensitive(self):
        self.assertEqual(top_words("The cat the hat THE cat", 2, stopwords=["the"]), [("cat", 2), ("hat", 1)])

    def test_C1_stopwords_uppercase_entries(self):
        self.assertEqual(top_words("the dog", 5, stopwords={"THE"}), [("dog", 1)])

    def test_C2_any_iterable(self):
        self.assertEqual(top_words("a b b", 5, stopwords=(w for w in ["a"])), [("b", 2)])

    def test_C3_default_unchanged(self):
        self.assertEqual(top_words("b a b", 2), [("b", 2), ("a", 1)])
        self.assertEqual(top_words("b a b", 2, stopwords=None), [("b", 2), ("a", 1)])


if __name__ == "__main__":
    unittest.main()
