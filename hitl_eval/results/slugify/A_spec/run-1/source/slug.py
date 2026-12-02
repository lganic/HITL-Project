"""Convert article titles into URL-friendly slugs."""

import unicodedata


# Characters that do not decompose to ASCII through Unicode normalization,
# but have a conventional Latin transliteration.
_TRANSLITERATIONS = {
    "æ": "ae",
    "ð": "d",
    "đ": "d",
    "ħ": "h",
    "ı": "i",
    "ł": "l",
    "ŋ": "n",
    "ø": "o",
    "œ": "oe",
    "ß": "ss",
    "þ": "th",
    "ŧ": "t",
}


def _ascii_alphanumeric(character):
    """Return the ASCII transliteration of a character, or an empty string."""
    normalized = unicodedata.normalize("NFKD", character.casefold())
    result = []

    for part in normalized:
        if unicodedata.combining(part):
            continue

        replacement = _TRANSLITERATIONS.get(part)
        if replacement is not None:
            result.append(replacement)
        elif part.isascii() and part.isalnum():
            result.append(part)
        # Anything else is handled as a separator by the caller.

    return "".join(result)


def slugify(title, max_length=None):
    """Return a lowercase ASCII slug for *title*.

    Runs of non-alphanumeric characters become one hyphen. Apostrophes are
    removed, and ampersands are expanded to the word ``and``. If provided,
    ``max_length`` limits the result at a word boundary (except when the first
    word itself is longer than the limit).

    Raises:
        TypeError: If ``title`` is not a string, or ``max_length`` is not an
            integer or ``None``.
        ValueError: If the title has no usable characters or the length limit
            is less than one.
    """
    if not isinstance(title, str):
        raise TypeError("title must be a string")

    if max_length is not None:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be an integer or None")
        if max_length < 1:
            raise ValueError("max_length must be at least 1")

    words = []
    current = []

    def finish_word():
        if current:
            words.append("".join(current))
            current.clear()

    for character in title:
        if character in ("'", "’"):
            continue
        if character == "&":
            finish_word()
            words.append("and")
            continue

        transliterated = _ascii_alphanumeric(character)
        if transliterated:
            current.append(transliterated)
        else:
            finish_word()

    finish_word()

    if not words:
        raise ValueError("title does not contain usable characters")

    if max_length is None:
        return "-".join(words)

    selected = []
    length = 0
    for word in words:
        separator_length = 1 if selected else 0
        available = max_length - length - separator_length
        if len(word) <= available:
            selected.append(word)
            length += separator_length + len(word)
            continue

        if not selected:
            return word[:max_length]
        break

    return "-".join(selected)
