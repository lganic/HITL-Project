import re


_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_FILTERS = {"upper": str.upper, "lower": str.lower}


def render(template: str, context: dict) -> str:
    """Render simple ``{{ key|filter }}`` placeholders in a string template."""
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, dict):
        raise TypeError("context must be a dict")

    # Parse and validate the entire template before looking up any context keys.
    parts = []
    cursor = 0
    while True:
        opening = template.find("{{", cursor)
        closing_before_open = template.find("}}", cursor)

        if closing_before_open != -1 and (
            opening == -1 or closing_before_open < opening
        ):
            raise ValueError("unmatched closing delimiter")
        if opening == -1:
            parts.append(("literal", template[cursor:]))
            break

        closing = template.find("}}", opening + 2)
        nested_opening = template.find("{{", opening + 2)
        if closing == -1:
            raise ValueError("unmatched opening delimiter")
        if nested_opening != -1 and nested_opening < closing:
            raise ValueError("nested delimiters are not allowed")

        parts.append(("literal", template[cursor:opening]))
        names = [name.strip() for name in template[opening + 2 : closing].split("|")]
        if not names or any(not _IDENTIFIER.fullmatch(name) for name in names):
            raise ValueError("malformed placeholder")

        key, *filters = names
        if any(name not in _FILTERS for name in filters):
            raise ValueError("unknown filter")
        parts.append(("placeholder", key, filters))
        cursor = closing + 2

    rendered = []
    for part in parts:
        if part[0] == "literal":
            rendered.append(part[1])
            continue

        _, key, filters = part
        value = str(context[key])
        for filter_name in filters:
            value = _FILTERS[filter_name](value)
        rendered.append(value)

    return "".join(rendered)
