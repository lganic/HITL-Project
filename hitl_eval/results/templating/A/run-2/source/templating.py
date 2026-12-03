"""A small, non-evaluating text template engine.

Placeholders use ``{{ variable }}`` syntax. Variables may use dotted mapping
keys or integer sequence indexes, and may be followed by filters, for example
``{{ user.name|upper }}`` or ``{{ name|default('Guest') }}``.
"""

from collections.abc import Mapping, Sequence
import ast
import re


_PLACEHOLDER_RE = re.compile(r"{{(.*?)}}", re.DOTALL)
_IDENTIFIER_RE = re.compile(r"[A-Za-z_]\w*")
_FILTER_RE = re.compile(r"([A-Za-z_]\w*)\s*(?:\((.*)\))?", re.DOTALL)
_MISSING = object()


def _split_top_level(text, delimiter):
    """Split on a delimiter outside quotes and (), [] or {} groups."""
    parts = []
    start = 0
    stack = []
    quote = None
    escaped = False

    for index, char in enumerate(text):
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            continue

        if char in ("'", '"'):
            quote = char
        elif char in "([{":
            stack.append(char)
        elif char in ")]}":
            if stack:
                stack.pop()
        elif char == delimiter and not stack:
            parts.append(text[start:index].strip())
            start = index + 1

    parts.append(text[start:].strip())
    return parts


def _resolve_path(path, context):
    """Resolve a simple name/dotted path/index without accessing attributes."""
    match = _IDENTIFIER_RE.match(path)
    if not match:
        raise ValueError("invalid template variable: {!r}".format(path))

    current = context.get(match.group(0), _MISSING)
    position = match.end()
    while position < len(path):
        if path[position] == ".":
            match = _IDENTIFIER_RE.match(path, position + 1)
            if not match:
                raise ValueError("invalid template variable: {!r}".format(path))
            key = match.group(0)
            current = current.get(key, _MISSING) if isinstance(current, Mapping) else _MISSING
            position = match.end()
        elif path[position] == "[":
            end = path.find("]", position + 1)
            if end < 0 or not path[position + 1:end].isdigit():
                raise ValueError("only integer indexes are supported in {!r}".format(path))
            index = int(path[position + 1:end])
            if isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
                try:
                    current = current[index]
                except IndexError:
                    current = _MISSING
            else:
                current = _MISSING
            position = end + 1
        else:
            raise ValueError("invalid template variable: {!r}".format(path))

    return current


def _filter_arguments(text):
    if not text.strip():
        return []
    arguments = _split_top_level(text, ",")
    try:
        return [ast.literal_eval(argument) for argument in arguments]
    except (ValueError, SyntaxError) as error:
        raise ValueError("filter arguments must be literal values") from error


def _apply_filter(value, name, arguments):
    filters = {
        "upper": (lambda item: str(item).upper(), 0),
        "lower": (lambda item: str(item).lower(), 0),
        "title": (lambda item: str(item).title(), 0),
        "capitalize": (lambda item: str(item).capitalize(), 0),
        "strip": (lambda item: str(item).strip(), 0),
        "trim": (lambda item: str(item).strip(), 0),
        "length": (lambda item: len(item), 0),
        "default": (lambda item, fallback: fallback if item is None or item == "" else item, 1),
        "join": (lambda item, separator: str(separator).join(str(part) for part in item), 1),
        "replace": (lambda item, old, new: str(item).replace(str(old), str(new)), 2),
    }
    if name not in filters:
        raise ValueError("unknown template filter: {!r}".format(name))

    function, argument_count = filters[name]
    if len(arguments) != argument_count:
        raise ValueError(
            "filter {!r} expects {} argument(s)".format(name, argument_count)
        )
    try:
        return function(value, *arguments)
    except (TypeError, AttributeError) as error:
        raise ValueError("invalid value for filter {!r}".format(name)) from error


def _render_expression(expression, context):
    components = _split_top_level(expression, "|")
    path = components[0]
    value = _resolve_path(path, context)
    if value is _MISSING:
        value = ""

    for specification in components[1:]:
        match = _FILTER_RE.fullmatch(specification)
        if not match:
            raise ValueError("invalid template filter: {!r}".format(specification))
        name, argument_text = match.groups()
        arguments = _filter_arguments(argument_text or "")
        value = _apply_filter(value, name, arguments)

    return "" if value is None else str(value)


def render(template, context):
    """Render *template* using values from the mapping *context*.

    Missing variables render as an empty string. Unknown filters and malformed
    expressions raise ``ValueError``. Text outside placeholders is preserved.
    """
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, Mapping):
        raise TypeError("context must be a mapping")

    return _PLACEHOLDER_RE.sub(
        lambda match: _render_expression(match.group(1).strip(), context), template
    )
