"""render(template, context): tokenize, resolve dotted names, apply filters, then escape."""
import html

from filters import apply_filters
from lexer import tokenize

_MISSING = object()


def resolve(context, dotted):
    value = context
    for part in dotted.split("."):
        if isinstance(value, dict):
            value = value.get(part, _MISSING)
        else:
            value = getattr(value, part, _MISSING)
        if value is _MISSING:
            raise KeyError(dotted)
    return value


def render_expression(expression, context):
    name, *filter_names = [part.strip() for part in expression.split("|")]
    if not name or not all(filter_names):
        raise ValueError(f"malformed placeholder {{{{ {expression} }}}}")
    value = resolve(context, name)
    text = "" if value is None else str(value)
    text, safe = apply_filters(text, filter_names)
    return text if safe else html.escape(text, quote=True)


def render(template, context):
    return "".join(text if kind == "text" else render_expression(text, context)
                   for kind, text in tokenize(template))
