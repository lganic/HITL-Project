"""Convert article titles into URL-friendly slugs."""

import re
import unicodedata


# A few common letters do not decompose into ASCII equivalents under NFKD.
_TRANSLITERATION = str.maketrans({
    "æ": "ae",
    "ð": "d",
    "ø": "o",
    "ł": "l",
    "đ": "d",
    "ħ": "h",
    "ı": "i",
    "þ": "th",
    "œ": "oe",
})


def slugify(title, max_length=None):
    """Return an ASCII, lowercase, hyphen-separated slug for *title*.

    Unicode characters are normalized and transliterated where possible.
    Runs of punctuation, whitespace, and other non-alphanumeric characters
    become a single hyphen. If ``max_length`` is given, the result is limited
    to that many characters; truncation prefers a word boundary when possible.

    Args:
        title: The article title to convert. Must be a string.
        max_length: Optional non-negative integer limit for the slug length.

    Raises:
        TypeError: If ``title`` is not a string or ``max_length`` is not an
            integer (or is a boolean).
        ValueError: If ``max_length`` is negative.
    """
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    if max_length is not None:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be an integer or None")
        if max_length < 0:
            raise ValueError("max_length must be non-negative")

    text = title.casefold().translate(_TRANSLITERATION)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", text).strip("-")

    if max_length is None or len(slug) <= max_length:
        return slug
    if max_length == 0:
        return ""

    shortened = slug[:max_length].rstrip("-")
    # Keep complete words if truncation has reached a word boundary. If the
    # first word alone is too long, retain as much of it as the limit allows.
    if "-" in shortened:
        shortened = shortened.rsplit("-", 1)[0]
    return shortened
