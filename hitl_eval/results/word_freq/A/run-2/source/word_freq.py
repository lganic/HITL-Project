import re
from collections import Counter


_WORD_RE = re.compile(r"[^\W\d_]+", re.UNICODE)


def top_words(text: str, n: int) -> list[tuple[str, int]]:
    """Return the ``n`` most frequent words, case-insensitively.

    Words are sequences of Unicode letters; punctuation, digits, and
    underscores separate words. Ties retain the order of first appearance.
    """
    words = _WORD_RE.findall(text.casefold())
    return Counter(words).most_common(n)
