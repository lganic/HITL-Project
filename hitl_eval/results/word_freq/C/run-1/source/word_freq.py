"""Count and rank Unicode words in text."""

from collections import Counter
import unicodedata


def top_words(text: str, n: int) -> list[tuple[str, int]]:
    """Return up to ``n`` words, ordered by frequency and then alphabetically."""
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if isinstance(n, bool) or not isinstance(n, int):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must be non-negative")
    if n == 0:
        return []

    normalized_text = unicodedata.normalize("NFC", text)
    counts: Counter[str] = Counter()
    token: list[str] = []

    def finish_token() -> None:
        if token:
            counts["".join(token).casefold()] += 1
            token.clear()

    for index, character in enumerate(normalized_text):
        if character.isalpha():
            token.append(character)
        elif (
            character in ("'", "’")
            and token
            and index + 1 < len(normalized_text)
            and normalized_text[index + 1].isalpha()
        ):
            token.append(character)
        else:
            finish_token()

    finish_token()
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:n]
