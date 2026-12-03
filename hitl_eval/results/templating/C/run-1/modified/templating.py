import html
import re


_IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


def _parse(template):
    parts = []
    position = 0

    while position < len(template):
        opening = template.find("{{", position)
        closing = template.find("}}", position)

        if closing != -1 and (opening == -1 or closing < opening):
            raise ValueError("Unmatched closing delimiter")

        if opening == -1:
            parts.append(("literal", template[position:]))
            break

        if opening > position:
            parts.append(("literal", template[position:opening]))

        body_start = opening + 2
        closing = template.find("}}", body_start)
        nested_opening = template.find("{{", body_start)
        if closing == -1 or (nested_opening != -1 and nested_opening < closing):
            raise ValueError("Unmatched or nested delimiter")

        parts.append(("placeholder", template[body_start:closing]))
        position = closing + 2

    return parts


def _render_placeholder(body, context):
    fields = body.split("|")
    path = fields[0].strip()
    segments = path.split(".")
    if not path or any(_IDENTIFIER.fullmatch(segment) is None for segment in segments):
        raise ValueError("Invalid placeholder path")

    filters = [field.strip() for field in fields[1:]]
    if any(not name for name in filters):
        raise ValueError("Empty filter name")

    supported = {"upper", "lower", "title", "safe"}

    for name in filters:

        if name in supported:
            continue

        if name.startswith('default:"') and name.count('"') == 2: # sloppy
            continue

        raise ValueError("Unknown filter")

    # Check for the default filter ahead of time
    default_value = None
    for name in filters:
        if name.startswith('default:"'):
            namepart = name.partition('default:"')[2]
            default_value = namepart.split('"')[0] if '"' in namepart else None

    value = context
    for segment in segments:
        try:
            value = value[segment]
        except KeyError:
            value = default_value
            break


    result = "" if value is None else str(value)
    for name in filters:
        if name == "upper":
            result = result.upper()
        elif name == "lower":
            result = result.lower()
        elif name == "title":
            result = result.title()

    if "safe" not in filters:
        result = html.escape(result, quote=True)
    return result


def render(template: str, context: dict) -> str:
    """Render double-brace placeholders in a template string."""
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, dict):
        raise TypeError("context must be a dict")

    output = []
    for kind, value in _parse(template):
        if kind == "literal":
            output.append(value)
        else:
            output.append(_render_placeholder(value, context))
    return "".join(output)
