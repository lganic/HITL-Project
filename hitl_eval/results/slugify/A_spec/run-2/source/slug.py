import unicodedata


def slugify(title, max_length=None):
    """Turn an article title into a lowercase, ASCII URL slug.

    Accented characters are decomposed and their combining marks removed.
    Characters that do not normalize to ASCII letters or digits act as word
    separators. Apostrophes are removed, while ampersands become the word
    ``and``.
    """
    if not isinstance(title, str):
        raise TypeError("title must be a string")

    if max_length is not None:
        if max_length < 1:
            raise ValueError("max_length must be at least 1")
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be an integer or None")

    title = title.replace("'", "").replace("’", "").replace("&", " and ")
    normalized = unicodedata.normalize("NFKD", title.casefold())

    words = []
    current = []
    for char in normalized:
        if unicodedata.category(char).startswith("M"):
            # A combining accent belongs to the preceding base character.
            continue
        if "a" <= char <= "z" or "0" <= char <= "9":
            current.append(char)
        else:
            if current:
                words.append("".join(current))
                current = []
    if current:
        words.append("".join(current))

    if not words:
        raise ValueError("title does not contain any usable characters")

    if max_length is None:
        return "-".join(words)

    result = []
    length = 0
    for word in words:
        added_length = len(word) + (1 if result else 0)
        if length + added_length <= max_length:
            result.append(word)
            length += added_length
        elif not result:
            # Only the first word may be cut, as specified.
            return word[:max_length]
        else:
            break

    return "-".join(result)
