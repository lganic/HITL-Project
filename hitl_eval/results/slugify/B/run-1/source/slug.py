import re
import unicodedata


def slugify(title, max_length=None):
    """Normalize a title into a lowercase ASCII URL slug."""
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    if max_length is not None:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be None or an integer")
        if max_length < 0:
            raise ValueError("max_length must be nonnegative")

    normalized = unicodedata.normalize("NFKD", title)
    without_marks = "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )
    lowered = without_marks.lower()
    slug = re.sub(r"[^a-z0-9]+", "-", lowered).strip("-")

    if max_length is not None:
        slug = slug[:max_length].rstrip("-")
    return slug
