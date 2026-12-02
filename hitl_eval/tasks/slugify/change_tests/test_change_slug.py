import unittest

from slug import slugify


class ChangeSeparator(unittest.TestCase):
    def test_C1_custom_separator(self):
        self.assertEqual(slugify("Hello World", separator="_"), "hello_world")

    def test_C1_multichar_separator_with_max_length(self):
        self.assertEqual(slugify("The quick brown", max_length=11, separator="--"), "the--quick")

    def test_C2_empty_separator_rejected(self):
        with self.assertRaises(ValueError):
            slugify("Hello World", separator="")

    def test_C3_default_unchanged(self):
        self.assertEqual(slugify("Hello World"), "hello-world")
        self.assertEqual(slugify("The quick brown fox", max_length=14), "the-quick")


if __name__ == "__main__":
    unittest.main()
