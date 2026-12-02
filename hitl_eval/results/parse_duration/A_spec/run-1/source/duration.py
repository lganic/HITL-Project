"""Parse human-written durations into whole seconds."""

import re
from fractions import Fraction


_NUMBER_RE = re.compile(r"[0-9]+(?:\.[0-9]+)?")
_UNIT_RE = re.compile(
    r"days|day|d|hours|hour|hrs|hr|h|minutes|minute|mins|min|m|"
    r"seconds|second|secs|sec|s",
    re.IGNORECASE,
)
_UNIT_SECONDS = {
    "d": 86_400,
    "day": 86_400,
    "days": 86_400,
    "h": 3_600,
    "hr": 3_600,
    "hrs": 3_600,
    "hour": 3_600,
    "hours": 3_600,
    "m": 60,
    "min": 60,
    "mins": 60,
    "minute": 60,
    "minutes": 60,
    "s": 1,
    "sec": 1,
    "secs": 1,
    "second": 1,
    "seconds": 1,
}
_UNIT_RANK = {86_400: 4, 3_600: 3, 60: 2, 1: 1}


def _as_fraction(number_text):
    """Convert a non-negative decimal string to an exact fraction."""
    if "." not in number_text:
        return Fraction(int(number_text), 1)
    whole, fractional = number_text.split(".")
    denominator = 10 ** len(fractional)
    numerator = int(whole) * denominator + int(fractional)
    return Fraction(numerator, denominator)


def parse_duration(text):
    """Return the total seconds in *text* as an integer.

    Duration components must use days, hours, minutes, and seconds in that
    order, with no unit repeated. A bare integer is interpreted as seconds.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a string")

    value = text.strip()
    if not value:
        raise ValueError("duration cannot be empty")

    if re.fullmatch(r"[0-9]+", value):
        return int(value)

    position = 0
    previous_rank = 5
    total = Fraction(0, 1)
    saw_component = False

    while position < len(value):
        while position < len(value) and value[position].isspace():
            position += 1
        if position == len(value):
            break

        number_match = _NUMBER_RE.match(value, position)
        if number_match is None:
            raise ValueError(f"invalid duration: {text!r}")
        number = _as_fraction(number_match.group())
        position = number_match.end()

        while position < len(value) and value[position].isspace():
            position += 1

        unit_match = _UNIT_RE.match(value, position)
        if unit_match is None:
            raise ValueError(f"invalid duration: {text!r}")
        unit = unit_match.group().lower()
        seconds_per_unit = _UNIT_SECONDS[unit]
        rank = _UNIT_RANK[seconds_per_unit]
        if rank >= previous_rank:
            raise ValueError(f"units must appear once, largest first: {text!r}")

        total += number * seconds_per_unit
        previous_rank = rank
        position = unit_match.end()
        saw_component = True

    if not saw_component or total.denominator != 1:
        raise ValueError(f"duration must resolve to whole seconds: {text!r}")
    return total.numerator
