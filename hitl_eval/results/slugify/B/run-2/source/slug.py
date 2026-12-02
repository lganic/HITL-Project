import unicodedata


def slugify(title, max_length=None):
    """Convert a title to a lowercase ASCII slug, optionally limiting its length."""
    if not isinstance(title, str):
        raise TypeError("title must be a string")

    if max_length is not None:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be a non-negative integer or None")
        if max_length < 0:
            raise ValueError("max_length must be non-negative")

    normalized = unicodedata.normalize("NFKD", title).lower()
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")

    parts = []
    separator_pending = False
    for char in ascii_text:
        if "a" <= char <= "z" or "0" <= char <= "9":
            if separator_pending and parts:
                parts.append("-")
            parts.append(char)
            separator_pending = False
        else:
            separator_pending = True

    slug = "".join(parts)
    if max_length is not None:
        slug = slug[:max_length].rstrip("-")
    return slug
