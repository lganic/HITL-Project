"""A small, dependency-free text template renderer."""

from collections.abc import Mapping


_MISSING = object()


def _valid_identifier(value):
    return bool(value) and value.isidentifier()


def _parse_expression(expression):
    parts = expression.split("|")
    name = parts[0].strip()
    if not name or any(not _valid_identifier(part) for part in name.split(".")):
        raise ValueError(f"Malformed placeholder: {expression!r}")

    filters = []
    for raw_filter in parts[1:]:
        filter_name = raw_filter.strip()
        if not _valid_identifier(filter_name):
            raise ValueError(f"Malformed placeholder: {expression!r}")
        filters.append(filter_name)
    return name, filters


def _resolve(name, context):
    value = context
    for part in name.split("."):
        if isinstance(value, Mapping):
            value = value.get(part, _MISSING)
        else:
            try:
                value = getattr(value, part)
            except AttributeError:
                value = _MISSING
        if value is _MISSING:
            raise KeyError(name)
    return value


def _escape(value):
    # Escape the four characters specified for this engine. In particular,
    # apostrophes are left unchanged.
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _render_placeholder(expression, context):
    name, filters = _parse_expression(expression)
    value = _resolve(name, context)
    rendered = "" if value is None else str(value)
    safe = False

    for filter_name in filters:
        if filter_name == "upper":
            rendered = rendered.upper()
        elif filter_name == "lower":
            rendered = rendered.lower()
        elif filter_name == "title":
            rendered = rendered.title()
        elif filter_name == "safe":
            safe = True
        else:
            raise ValueError(f"Unknown filter: {filter_name}")

    return rendered if safe else _escape(rendered)


def render(template, context):
    """Render ``{{ name }}`` placeholders in *template* using *context*.

    Dotted names traverse mapping keys and then object attributes. Values are
    escaped unless the placeholder includes the ``safe`` filter.
    """
    if not isinstance(template, str):
        raise TypeError("template must be a string")

    output = []
    position = 0
    while True:
        start = template.find("{{", position)
        if start == -1:
            output.append(template[position:])
            break

        output.append(template[position:start])
        end = template.find("}}", start + 2)
        if end == -1:
            raise ValueError("Unterminated placeholder")

        expression = template[start + 2:end].strip()
        if not expression:
            raise ValueError("Empty placeholder")
        output.append(_render_placeholder(expression, context))
        position = end + 2

    return "".join(output)
