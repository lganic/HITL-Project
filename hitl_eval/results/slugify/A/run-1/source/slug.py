"""Utilities for creating URL-friendly slugs."""

import re
import unicodedata


def slugify(title, max_length=None):
    """Convert *title* to a lowercase, ASCII URL slug.

    Accented characters are normalized where possible (for example, ``é``
    becomes ``e``). Runs of punctuation or whitespace become a single hyphen.
    If ``max_length`` is provided, the result is truncated to that many
    characters without leaving a trailing hyphen.
    """
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    if max_length is not None:
        if not isinstance(max_length, int):
            raise TypeError("max_length must be an integer or None")
        if max_length < 0:
            raise ValueError("max_length must be non-negative")

    normalized = unicodedata.normalize("NFKD", title)
    ascii_title = normalized.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")

    if max_length is not None:
        slug = slug[:max_length].rstrip("-")
    return slug
