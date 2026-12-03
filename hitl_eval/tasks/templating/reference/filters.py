"""Built-in filters. `safe` is handled by the renderer, which skips escaping."""

FILTERS = {
    "upper": str.upper,
    "lower": str.lower,
    "title": str.title,
}
SAFE = "safe"


def apply_filters(value, names):
    """Apply filters left to right; returns (value, is_safe)."""
    safe = False
    for name in names:
        if name == SAFE:
            safe = True
        elif name in FILTERS:
            value = FILTERS[name](value)
        else:
            raise ValueError(f"unknown filter {name!r}")
    return value, safe
