def slugify(title, max_length=None):
    """Normalize a title into a lowercase slug, optionally limiting its length."""
    if not isinstance(title, str):
        raise TypeError("title must be a string")

    if max_length is not None:
        if isinstance(max_length, bool) or not isinstance(max_length, int):
            raise TypeError("max_length must be None or an integer")
        if max_length < 0:
            raise ValueError("max_length must be non-negative")

    characters = []
    separator_pending = False
    for character in title:
        if character.isalnum():
            if separator_pending and characters:
                characters.append("-")
            characters.append(character.lower())
            separator_pending = False
        else:
            separator_pending = True

    slug = "".join(characters)
    if max_length is not None:
        slug = slug[:max_length].rstrip("-")
    return slug
