"""A small, dependency-free text template engine."""

import re
from collections.abc import Mapping
from typing import Any


_PLACEHOLDER = re.compile(r"{{(.*?)}}", re.DOTALL)
_MISSING = object()


def _lookup(expression: str, context: Mapping[str, Any]) -> Any:
    """Look up a context value, supporting dotted paths through mappings."""
    # Prefer an exact key, even if it contains dots.
    if expression in context:
        return context[expression]

    parts = expression.split(".")
    value: Any = context
    for part in parts:
        if not isinstance(value, Mapping) or part not in value:
            return _MISSING
        value = value[part]
    return value


def _string(value: Any) -> str:
    return "" if value is None or value is _MISSING else str(value)


def _apply_filter(name: str, value: Any) -> Any:
    text = _string(value)
    filters = {
        "upper": str.upper,
        "lower": str.lower,
        "title": str.title,
        "capitalize": str.capitalize,
        "trim": str.strip,
        "strip": str.strip,
        "length": len,
    }
    try:
        function = filters[name]
    except KeyError:
        raise ValueError(f"unknown template filter: {name}") from None
    return function(text)


def render(template: str, context: dict) -> str:
    """Render ``{{ expression }}`` placeholders in *template*.

    Expressions are context keys (or dotted paths through nested dictionaries),
    optionally followed by filters such as ``|upper`` or ``|trim``. Filters can
    be chained. Missing values and ``None`` render as an empty string. Text that
    is not part of a complete placeholder is left unchanged.

    Raises:
        TypeError: If *template* is not a string or *context* is not a mapping.
        ValueError: If an expression names an unknown filter.
    """
    if not isinstance(template, str):
        raise TypeError("template must be a string")
    if not isinstance(context, Mapping):
        raise TypeError("context must be a mapping")

    def substitute(match: re.Match[str]) -> str:
        expression = match.group(1).strip()
        if not expression:
            return ""

        parts = [part.strip() for part in expression.split("|")]
        value = _lookup(parts[0], context)
        for filter_name in parts[1:]:
            if not filter_name:
                raise ValueError("empty template filter")
            value = _apply_filter(filter_name, value)
        return _string(value)

    return _PLACEHOLDER.sub(substitute, template)
