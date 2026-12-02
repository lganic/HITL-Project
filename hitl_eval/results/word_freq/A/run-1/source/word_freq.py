import re
from collections import Counter


def top_words(text: str, n: int) -> list[tuple[str, int]]:
    """Return the *n* most common case-insensitive words in text.

    Words are sequences of Unicode word characters, with punctuation used as
    separators. Ties retain the order in which words first appear.
    """
    words = re.findall(r"\b\w+\b", text.lower())
    return Counter(words).most_common(n)
