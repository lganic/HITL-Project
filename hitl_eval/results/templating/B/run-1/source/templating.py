"""A small, dependency-free text template renderer."""


_FILTERS = {
    "upper": str.upper,
    "lower": str.lower,
    "title": str.title,
}


def _parse_template(template):
    """Return literal and placeholder parts, validating the whole template."""
    parts = []
    position = 0
    length = len(template)

    while position < length:
        opening = template.find("{{", position)
        closing = template.find("}}", position)

        if closing != -1 and (opening == -1 or closing < opening):
            raise ValueError("Unmatched closing delimiter")

        if opening == -1:
            parts.append(("literal", template[position:]))
            break

        if opening > position:
            parts.append(("literal", template[position:opening]))

        end = template.find("}}", opening + 2)
        nested = template.find("{{", opening + 2)
        if end == -1 or (nested != -1 and nested < end):
            raise ValueError("Malformed placeholder delimiters")

        body = template[opening + 2:end]
        components = body.split("|")
        identifier = components[0].strip()
        if not identifier.isidentifier():
            raise ValueError("Invalid placeholder identifier")

        filters = []
        for component in components[1:]:
            name = component.strip()
            if not name or name not in _FILTERS:
                raise ValueError("Invalid placeholder filter")
            filters.append(_FILTERS[name])

        parts.append(("placeholder", identifier, tuple(filters)))
        position = end + 2

    return parts


def render(template, context):
    """Render placeholders in *template* using values from *context*."""
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, dict):
        raise TypeError("context must be a dict")

    parts = _parse_template(template)
    output = []
    for part in parts:
        if part[0] == "literal":
            output.append(part[1])
            continue

        _, identifier, filters = part
        value = str(context[identifier])
        for apply_filter in filters:
            value = apply_filter(value)
        output.append(value)

    return "".join(output)
