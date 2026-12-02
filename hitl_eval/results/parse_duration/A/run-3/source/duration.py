"""Parse human-written durations into whole seconds."""

import re
from fractions import Fraction


_TOKEN = re.compile(
    r"(?P<value>\d+(?:\.\d+)?|\.\d+)\s*"
    r"(?P<unit>seconds?|secs?|s|minutes?|mins?|m|hours?|hrs?|h|"
    r"days?|d|weeks?|wks?|wk|w)\b",
    re.IGNORECASE,
)
_UNIT_SECONDS = {
    "s": 1,
    "m": 60,
    "h": 60 * 60,
    "d": 24 * 60 * 60,
    "w": 7 * 24 * 60 * 60,
}


def _unit_seconds(unit: str) -> int:
    unit = unit.lower()
    if unit.startswith(("s", "sec")):
        return _UNIT_SECONDS["s"]
    if unit.startswith(("m", "min")):
        return _UNIT_SECONDS["m"]
    if unit.startswith(("h", "hr")):
        return _UNIT_SECONDS["h"]
    if unit.startswith(("d", "day")):
        return _UNIT_SECONDS["d"]
    return _UNIT_SECONDS["w"]


def parse_duration(text: str) -> int:
    """Convert a duration such as ``"1h30m"`` to a whole number of seconds.

    Components may be concatenated or separated by whitespace, commas, or
    ``and``. Supported units are seconds, minutes, hours, days, and weeks,
    including common abbreviations (for example, ``s``, ``min``, and ``hr``).
    Decimal amounts are accepted when their combined value is a whole number
    of seconds. Invalid input raises :class:`ValueError`.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a string")

    text = text.strip()
    if not text:
        raise ValueError("duration cannot be empty")

    total = Fraction(0)
    position = 0
    found_component = False

    for match in _TOKEN.finditer(text):
        gap = text[position : match.start()]
        if not re.fullmatch(r"[\s,]*(?:and[\s,]*)?", gap, re.IGNORECASE):
            raise ValueError(f"invalid duration near {gap!r}")

        amount = Fraction(match.group("value"))
        total += amount * _unit_seconds(match.group("unit"))
        position = match.end()
        found_component = True

    if not found_component or not re.fullmatch(
        r"[\s,]*(?:and[\s,]*)?", text[position:], re.IGNORECASE
    ):
        raise ValueError(f"invalid duration: {text!r}")

    if total.denominator != 1:
        raise ValueError("duration must equal a whole number of seconds")
    return total.numerator
