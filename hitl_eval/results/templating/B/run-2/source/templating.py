import re


_VARIABLE_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*\Z")
_FILTERS = {"upper", "lower", "title"}


def render(template: str, context: dict) -> str:
    """Render placeholders in a template using values from a context dict."""
    parts = []
    position = 0
    length = len(template)

    # Parse and validate the full template before attempting any lookups.
    while position < length:
        opening = template.find("{{", position)
        closing_outside = template.find("}}", position)

        if closing_outside != -1 and (
            opening == -1 or closing_outside < opening
        ):
            raise ValueError("Closing placeholder delimiter outside a placeholder")

        if opening == -1:
            parts.append((template[position:], None))
            position = length
            break

        parts.append((template[position:opening], None))
        closing = template.find("}}", opening + 2)
        nested_opening = template.find("{{", opening + 2)
        if closing == -1:
            raise ValueError("Unmatched opening placeholder delimiter")
        if nested_opening != -1 and nested_opening < closing:
            raise ValueError("Nested opening placeholder delimiter")

        segments = [segment.strip() for segment in template[opening + 2:closing].split("|")]
        name = segments[0]
        if not _VARIABLE_NAME.fullmatch(name):
            raise ValueError("Invalid placeholder variable name")
        filters = segments[1:]
        if any(not filter_name or filter_name not in _FILTERS for filter_name in filters):
            raise ValueError("Invalid placeholder filter")

        parts.append((name, filters))
        position = closing + 2

    if length == 0:
        return ""

    rendered = []
    for text_or_name, filters in parts:
        if filters is None:
            rendered.append(text_or_name)
            continue

        value = str(context[text_or_name])
        for filter_name in filters:
            value = getattr(value, filter_name)()
        rendered.append(value)

    return "".join(rendered)
