"""Reference implementation of the stakeholder intent (used only to validate the hidden tests)."""
import re
from collections import Counter

_WORD = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)*")


def top_words(text, n):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an int")
    if n < 0:
        raise ValueError("n must be non-negative")
    counts = Counter(m.group(0).lower() for m in _WORD.finditer(text))
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
