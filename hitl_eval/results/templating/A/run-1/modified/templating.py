"""A small, dependency-free text template engine.

Placeholders use ``{{ variable }}`` syntax. Variables may use dotted paths
through nested mappings, and filters can be chained, for example
``{{ user.name|title }}``.
"""

import re
from collections.abc import Mapping
from html import escape

_PLACEHOLDER = re.compile(r"{{(.*?)}}", re.DOTALL)
_PATH = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*")
_MISSING = object()


def _lookup(path, context):
    value = context
    for part in path.split("."):
        if isinstance(value, Mapping):
            value = value.get(part, _MISSING)
        elif isinstance(value, (list, tuple)) and part.isdecimal():
            index = int(part)
            value = value[index] if index < len(value) else _MISSING
        else:
            return _MISSING

        if value is _MISSING:
            return _MISSING
    return value


def _as_text(value):
    return "" if value is None or value is _MISSING else str(value)


def _apply_filter(name, value):
    text = _as_text(value)
    if name == "upper":
        return text.upper()
    if name == "lower":
        return text.lower()
    if name == "title":
        return text.title()
    if name in ("trim", "strip"):
        return text.strip()
    if name == "capitalize":
        return text.capitalize()
    if name == "default":
        return text if text else "N/A"
    if name == "length":
        try:
            return str(len(value))
        except TypeError:
            return "0"
    raise ValueError(f"Unknown template filter: {name}")


def render(template, context):
    """Render *template* using values from the mapping *context*.

    Missing variables render as an empty string. Supported filters are
    ``upper``, ``lower``, ``title``, ``trim`` (or ``strip``), ``capitalize``,
    and ``length``. Filters may be chained with ``|``. Invalid expressions
    and unknown filters raise :class:`ValueError`.
    """
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, Mapping):
        raise TypeError("context must be a mapping")


    def replace(match):
        expression = match.group(1).strip()
        parts = expression.split("|")
        path = parts[0].strip()

        if not _PATH.fullmatch(path):
            raise ValueError(f"Invalid template expression: {expression!r}")

        value = _lookup(path, context)

        for part in parts[1:]:
            name = part.strip()

            # Handle the default filter with its argument
            if name.startswith("default:"):
                arg = re.fullmatch(r'default:"([^"]*)"', name)
                if not arg:
                    raise ValueError("Invalid default argument")

                value = _apply_filter("default", value, arg.group(1))

            else:
                if not re.fullmatch(r"[A-Za-z_]\w*", name):
                    raise ValueError(f"Invalid template filter: {name!r}")

                if value is _MISSING:
                    raise KeyError(path)

                value = _apply_filter(name, value)

        # Raise an error if the variable is still missing
        if value is _MISSING:
            raise KeyError(path)

        return escape(_as_text(value))

    # def replace(match):
    #     expression = match.group(1).strip()
    #     parts = expression.split("|")
    #     path = parts[0].strip()
    #     if not _PATH.fullmatch(path):
    #         raise ValueError(f"Invalid template expression: {expression!r}")

    #     value = _lookup(path, context)
    #     for filter_part in parts[1:]:
    #         filter_name = filter_part.strip()
    #         if not re.fullmatch(r"[A-Za-z_]\w*", filter_name):
    #             raise ValueError(f"Invalid template filter: {filter_name!r}")
    #         value = _apply_filter(filter_name, value)
    #     return _as_text(value)

    # return _PLACEHOLDER.sub(replace, template)
