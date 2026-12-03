"""Count words in text and return the most common ones."""

from collections import Counter


_APOSTROPHES = {"'", "’"}


def _words(text):
    """Yield words made of letters, allowing internal apostrophes."""
    word = []
    length = len(text)

    for index, char in enumerate(text):
        if char.isalpha():
            word.append(char)
        elif (
            char in _APOSTROPHES
            and word
            and index + 1 < length
            and text[index + 1].isalpha()
        ):
            word.append(char)
        elif word:
            yield "".join(word).lower()
            word = []

    if word:
        yield "".join(word).lower()


def top_words(text, n):
    """Return up to *n* (lowercase word, count) pairs, most common first.

    Words are runs of Unicode letters, with apostrophes retained when they
    occur between letters. Counts with equal frequency are ordered
    alphabetically.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must not be negative")
    if n == 0:
        return []

    counts = Counter(_words(text))
    ordered = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ordered[:n]
