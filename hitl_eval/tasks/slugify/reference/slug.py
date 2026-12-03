"""Reference implementation of the stakeholder intent (used only to validate the hidden tests)."""
import re
import unicodedata


def slugify(title, max_length=None):
    if not isinstance(title, str):
        raise TypeError("title must be a string")
    if max_length is not None and max_length < 1:
        raise ValueError("max_length must be at least 1")
    text = title.replace("&", " and ")
    text = re.sub("['’]", "", text)
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    words = re.findall(r"[a-z0-9]+", text)
    if not words:
        raise ValueError("title has no usable characters")
    slug = "-".join(words)
    if max_length is not None and len(slug) > max_length:
        slug = words[0][:max_length]
        for word in words[1:]:
            if len(slug) + 1 + len(word) > max_length:
                break
            slug += "-" + word
    return slug
