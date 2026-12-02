"""render(template, context): tokenize, resolve dotted names, apply filters, then escape."""
import html

from filters import DEFAULT, FILTERS, SAFE, parse_filter, split_pipes
from lexer import tokenize

_MISSING = object()


def lookup(context, dotted):
    """The value at a dotted path, or _MISSING if any step is absent."""
    value = context
    for part in dotted.split("."):
        value = value.get(part, _MISSING) if isinstance(value, dict) else getattr(value, part, _MISSING)
        if value is _MISSING:
            return _MISSING
    return value


def render_expression(expression, context):
    name, *filter_texts = split_pipes(expression)
    if not name or not all(filter_texts):
        raise ValueError(f"malformed placeholder {{{{ {expression} }}}}")
    specs = [parse_filter(text) for text in filter_texts]
    value, safe = lookup(context, name), False
    for filter_name, argument in specs:
        if filter_name == DEFAULT:
            if value is _MISSING or value is None or value == "":
                value = argument
            continue
        if value is _MISSING:
            raise KeyError(name)
        text = "" if value is None else str(value)
        if filter_name == SAFE:
            safe, value = True, text
        else:
            value = FILTERS[filter_name](text)
    if value is _MISSING:
        raise KeyError(name)
    text = "" if value is None else str(value)
    return text if safe else html.escape(text, quote=True)


def render(template, context):
    return "".join(text if kind == "text" else render_expression(text, context)
                   for kind, text in tokenize(template))
