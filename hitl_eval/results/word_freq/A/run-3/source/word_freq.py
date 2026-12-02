import re
from collections import Counter


_WORD_PATTERN = re.compile(r"\b\w+\b", re.UNICODE)


def top_words(text, n):
    """Return the *n* most frequent words in text as (word, count) pairs.

    Words are case-insensitive; punctuation separates words. Ties retain the
    order in which each word first appeared.
    """
    if n <= 0:
        return []

    words = _WORD_PATTERN.findall(text.lower())
    return Counter(words).most_common(n)
