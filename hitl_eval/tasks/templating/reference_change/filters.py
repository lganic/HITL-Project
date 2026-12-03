"""Built-in filters and filter-spec parsing. `safe` and `default` are handled by the renderer."""
import re

FILTERS = {
    "upper": str.upper,
    "lower": str.lower,
    "title": str.title,
}
SAFE = "safe"
DEFAULT = "default"
_SPEC = re.compile(r'(\w+)\s*(?::\s*"([^"]*)")?')


def split_pipes(expression):
    """Split on | outside double quotes, so filter arguments may contain |."""
    parts, current, quoted = [], [], False
    for char in expression:
        if char == '"':
            quoted = not quoted
        if char == "|" and not quoted:
            parts.append("".join(current).strip())
            current = []
        else:
            current.append(char)
    if quoted:
        raise ValueError(f"unterminated string in {expression!r}")
    parts.append("".join(current).strip())
    return parts


def parse_filter(text):
    match = _SPEC.fullmatch(text)
    if not match:
        raise ValueError(f"malformed filter {text!r}")
    name, argument = match.groups()
    if name not in FILTERS and name not in (SAFE, DEFAULT):
        raise ValueError(f"unknown filter {name!r}")
    if (name == DEFAULT) != (argument is not None):
        raise ValueError(f"filter {name!r} {'needs' if name == DEFAULT else 'takes no'} argument")
    return name, argument
