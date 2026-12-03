"""Utilities for turning article titles into URL-friendly slugs."""

import re
import unicodedata


_NON_SLUG_CHARACTERS = re.compile(r"[^a-z0-9]+")
_SPECIAL_LETTERS = str.maketrans(
    {
        "æ": "ae",
        "œ": "oe",
        "ø": "o",
        "ł": "l",
        "đ": "d",
        "ð": "d",
        "þ": "th",
        "ı": "i",
    }
)


def slugify(title, max_length=None):
    """Convert an article title into a lowercase, ASCII URL slug.

    Accented characters are normalized where possible, runs of non-alphanumeric
    characters become a single hyphen, and leading or trailing hyphens are
    removed. If ``max_length`` is provided, the result is truncated to that many
    characters and any trailing hyphen is removed.

    Args:
        title: The title to convert; must be a string.
        max_length: Optional non-negative integer limit on the slug length.

    Returns:
        The slug, which may be empty if the title contains no usable characters.

    Raises:
        TypeError: If ``title`` is not a string or ``max_length`` is not an int.
        ValueError: If ``max_length`` is negative.
    """
    if not isinstance(title, str):
        raise TypeError("title must be a string")

    if max_length is not None:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be a non-negative integer or None")
        if max_length < 0:
            raise ValueError("max_length must be non-negative")

    text = title.casefold().translate(_SPECIAL_LETTERS)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    slug = _NON_SLUG_CHARACTERS.sub("-", text).strip("-")

    if max_length is not None:
        slug = slug[:max_length].rstrip("-")

    return slug
