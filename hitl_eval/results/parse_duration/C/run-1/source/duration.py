"""Parse human-readable durations into whole seconds."""

import re
from fractions import Fraction


_COMPONENT = re.compile(r"([0-9]+(?:\.[0-9]+)?)\s*(seconds?|s|minutes?|m|hours?|h|days?|d)", re.IGNORECASE)
_UNIT_SECONDS = {
    "s": 1,
    "second": 1,
    "seconds": 1,
    "m": 60,
    "minute": 60,
    "minutes": 60,
    "h": 3600,
    "hour": 3600,
    "hours": 3600,
    "d": 86400,
    "day": 86400,
    "days": 86400,
}


def _exact_amount(value: str) -> Fraction:
    """Convert a nonnegative decimal string to an exact fraction."""
    whole, separator, fractional = value.partition(".")
    if not separator:
        return Fraction(int(whole), 1)
    denominator = 10 ** len(fractional)
    numerator = int(whole) * denominator + int(fractional)
    return Fraction(numerator, denominator)


def parse_duration(text: str) -> int:
    """Return the whole-second total represented by *text*.

    A bare integer is interpreted as seconds. Otherwise, *text* must contain
    one or more additive amount-and-unit components.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a string")

    value = text.strip()
    if not value:
        raise ValueError("duration must not be empty")

    if re.fullmatch(r"[0-9]+", value):
        return int(value)

    total = Fraction(0, 1)
    position = 0
    length = len(value)

    while position < length:
        while position < length and value[position].isspace():
            position += 1
        if position == length:
            break

        match = _COMPONENT.match(value, position)
        if match is None:
            raise ValueError("invalid duration")

        amount, unit = match.groups()
        total += _exact_amount(amount) * _UNIT_SECONDS[unit.lower()]
        position = match.end()

    if total.denominator != 1:
        raise ValueError("duration total must be a whole number of seconds")
    return total.numerator
