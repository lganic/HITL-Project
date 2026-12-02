"""Create URL-friendly slugs from article titles."""

import unicodedata


# A few common Latin letters do not decompose to ASCII under Unicode
# normalization, but have conventional ASCII transliterations.
_LATIN_TRANSLITERATIONS = {
    "ß": "ss",
    "ẞ": "ss",
    "æ": "ae",
    "Æ": "ae",
    "œ": "oe",
    "Œ": "oe",
    "ø": "o",
    "Ø": "o",
    "ł": "l",
    "Ł": "l",
    "đ": "d",
    "Đ": "d",
    "ð": "d",
    "Ð": "d",
    "þ": "th",
    "Þ": "th",
    "ı": "i",
}

_APOSTROPHES = {"'", "’"}


def slugify(title, max_length=None):
    """Return a lowercase ASCII slug for *title*.

    Words are separated by single hyphens. If ``max_length`` is supplied,
    the slug is shortened at a word boundary, except that an overlong first
    word is cut to fit.

    Raises:
        TypeError: If ``title`` is not a string or ``max_length`` is not an
            integer (excluding booleans).
        ValueError: If ``max_length`` is less than one, or the title contains
            no usable characters.
    """
    if not isinstance(title, str):
        raise TypeError("title must be a string")

    if max_length is not None:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be an integer or None")
        if max_length < 1:
            raise ValueError("max_length must be at least 1")

    output = []

    def add_separator():
        if output and output[-1] != "-":
            output.append("-")

    for char in title:
        if char in _APOSTROPHES:
            continue
        if char == "&":
            add_separator()
            output.extend("and")
            output.append("-")
            continue

        normalized = _LATIN_TRANSLITERATIONS.get(char)
        if normalized is None:
            normalized = unicodedata.normalize("NFKD", char)

        emitted = False
        for part in normalized:
            # Combining marks are part of the preceding letter, not word
            # separators (for example, an accent supplied as a separate code
            # point after "e").
            if unicodedata.category(part).startswith("M"):
                continue
            if part.isascii() and part.isalnum():
                output.append(part.lower())
                emitted = True
            else:
                add_separator()
        if not emitted and not normalized:
            add_separator()

    slug = "".join(output).strip("-")
    if not slug:
        raise ValueError("title does not contain any usable characters")

    if max_length is None or len(slug) <= max_length:
        return slug

    words = slug.split("-")
    selected = []
    current_length = 0
    for word in words:
        added_length = len(word) + (1 if selected else 0)
        if current_length + added_length <= max_length:
            selected.append(word)
            current_length += added_length
            continue
        if not selected:
            return word[:max_length]
        break

    return "-".join(selected)
