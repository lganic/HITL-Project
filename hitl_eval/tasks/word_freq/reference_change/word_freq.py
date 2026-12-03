"""Reference implementation after the change request (validates the change tests)."""
import re
from collections import Counter

_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*")


def top_words(text, n, stopwords=None):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an int")
    if n < 0:
        raise ValueError("n must be non-negative")
    skip = {w.lower() for w in stopwords} if stopwords is not None else set()
    counts = Counter(w for w in (m.group(0).lower() for m in _WORD.finditer(text)) if w not in skip)
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
