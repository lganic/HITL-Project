"""Parse human-written durations into whole seconds."""

import re
from fractions import Fraction


_NUMBER = r"[0-9]+(?:\.[0-9]+)?"
_UNITS = {
    "d": ("d", "day", "days"),
    "h": ("h", "hr", "hrs", "hour", "hours"),
    "m": ("m", "min", "mins", "minute", "minutes"),
    "s": ("s", "sec", "secs", "second", "seconds"),
}
_UNIT_SECONDS = {"d": 86400, "h": 3600, "m": 60, "s": 1}
_UNIT_RANK = {"d": 4, "h": 3, "m": 2, "s": 1}

# Prefer longer aliases so, for example, "hours" is consumed as a whole.
_UNIT_PATTERN = "|".join(
    re.escape(alias)
    for alias in sorted(
        (alias for aliases in _UNITS.values() for alias in aliases),
        key=len,
        reverse=True,
    )
)
_PART = re.compile(rf"({_NUMBER})\s*({_UNIT_PATTERN})", re.IGNORECASE)
_INTEGER = re.compile(r"[0-9]+")


def parse_duration(text):
    """Return the duration in whole seconds, or raise for invalid input.

    Units must appear at most once and in descending order (days through
    seconds). A bare integer is interpreted as seconds.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a string")

    value = text.strip()
    if not value:
        raise ValueError("duration cannot be empty")

    if _INTEGER.fullmatch(value):
        return int(value)

    aliases = {
        alias: unit
        for unit, unit_aliases in _UNITS.items()
        for alias in unit_aliases
    }
    total = Fraction(0)
    previous_rank = 5
    position = 0
    found_part = False

    while position < len(value):
        while position < len(value) and value[position].isspace():
            position += 1
        if position == len(value):
            break

        match = _PART.match(value, position)
        if match is None:
            raise ValueError(f"invalid duration: {text!r}")

        number_text, unit_text = match.groups()
        unit = aliases[unit_text.lower()]
        rank = _UNIT_RANK[unit]
        if rank >= previous_rank:
            raise ValueError("units must appear once, in descending order")

        total += Fraction(number_text) * _UNIT_SECONDS[unit]
        previous_rank = rank
        position = match.end()
        found_part = True

    if not found_part:
        raise ValueError(f"invalid duration: {text!r}")
    if total.denominator != 1:
        raise ValueError("duration is not a whole number of seconds")
    return total.numerator
