"""A small text template engine with dotted lookups and string filters."""


def _escape_html(value):
    """Escape the four characters required for HTML text output."""
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _lookup(context, name):
    parts = [part.strip() for part in name.split(".")]
    if any(not part for part in parts):
        raise ValueError(f"Malformed variable name: {name!r}")

    value = context
    for part in parts:
        try:
            if isinstance(value, dict):
                value = value[part]
            else:
                value = getattr(value, part)
        except (KeyError, AttributeError, TypeError):
            raise KeyError(name) from None
    return value


def _render_placeholder(expression, context):
    pieces = expression.split("|")
    name = pieces[0].strip()
    if not name:
        raise ValueError("Empty template placeholder")

    filters = [piece.strip() for piece in pieces[1:]]
    value = _lookup(context, name)
    value = "" if value is None else str(value)
    safe = False

    for filter_name in filters:
        if filter_name == "upper":
            value = value.upper()
        elif filter_name == "lower":
            value = value.lower()
        elif filter_name == "title":
            value = value.title()
        elif filter_name == "safe":
            safe = True
        else:
            raise ValueError(f"Unknown filter: {filter_name}")

    return value if safe else _escape_html(value)


def render(template, context):
    """Render ``{{ name }}`` placeholders using values from *context*."""
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, dict):
        raise TypeError("context must be a dict")

    output = []
    position = 0
    while True:
        start = template.find("{{", position)
        if start == -1:
            output.append(template[position:])
            break

        output.append(template[position:start])
        end = template.find("}}", start + 2)
        nested_start = template.find("{{", start + 2)
        if end == -1 or (nested_start != -1 and nested_start < end):
            raise ValueError("Unterminated or malformed template placeholder")

        expression = template[start + 2:end].strip()
        if not expression:
            raise ValueError("Empty template placeholder")
        output.append(_render_placeholder(expression, context))
        position = end + 2

    return "".join(output)
