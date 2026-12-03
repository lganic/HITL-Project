"""A small, HTML-escaping text template engine."""

from collections.abc import Mapping


_FILTERS = {
    "upper": str.upper,
    "lower": str.lower,
    "title": str.title,
}


def _escape_html(value):
    """Escape the HTML-sensitive characters required by this engine."""
    return (
        value.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _lookup(context, name):
    parts = [part.strip() for part in name.split(".")]
    if any(not part or not part.isidentifier() for part in parts):
        raise ValueError(f"Invalid variable name: {name!r}")

    value = context
    for part in parts:
        if isinstance(value, Mapping):
            try:
                value = value[part]
            except KeyError:
                raise KeyError(".".join(parts)) from None
        else:
            try:
                value = getattr(value, part)
            except AttributeError:
                raise KeyError(".".join(parts)) from None
    return value


def _render_placeholder(expression, context):
    pieces = expression.split("|")
    name = pieces[0].strip()
    if not name:
        raise ValueError("Empty template placeholder")

    value = _lookup(context, name)
    safe = False
    for raw_filter in pieces[1:]:
        filter_name = raw_filter.strip()
        if filter_name == "safe":
            safe = True
        elif filter_name in _FILTERS:
            # Filters operate on text, including when the original value is not
            # a string. None is represented as an empty string.
            text = "" if value is None else str(value)
            value = _FILTERS[filter_name](text)
        else:
            raise ValueError(f"Unknown filter: {filter_name}")

    text = "" if value is None else str(value)
    return text if safe else _escape_html(text)


def render(template, context):
    """Render *template* using values from *context*.

    Placeholders use ``{{ name }}`` syntax and can contain chained filters,
    such as ``{{ name|lower|title }}``. Values are HTML-escaped unless the
    placeholder includes the ``safe`` filter.
    """
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, dict):
        raise TypeError("context must be a dict")

    output = []
    position = 0
    while True:
        opening = template.find("{{", position)
        if opening == -1:
            output.append(template[position:])
            break

        output.append(template[position:opening])
        closing = template.find("}}", opening + 2)
        if closing == -1:
            raise ValueError("Unterminated template placeholder")

        expression = template[opening + 2 : closing]
        output.append(_render_placeholder(expression, context))
        position = closing + 2

    return "".join(output)
