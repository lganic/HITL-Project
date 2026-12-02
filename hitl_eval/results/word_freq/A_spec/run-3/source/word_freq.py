"""Count and rank words in text."""

from collections import Counter
import re


# Match Unicode letters, optionally joined by internal apostrophes. Digits and
# underscores are excluded from words; hyphens and other punctuation separate
# them. The curly apostrophe is accepted alongside the ASCII apostrophe.
_WORD_RE = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*", re.UNICODE)


def top_words(text, n):
    """Return up to *n* words, ordered by descending count then alphabetically.

    Words are matched case-insensitively and returned in lowercase. A word is
    a run of Unicode letters, with internal apostrophes allowed.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must not be negative")
    if n == 0:
        return []

    counts = Counter(word.lower() for word in _WORD_RE.findall(text))
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]
