"""Parse human-written durations into whole seconds."""

from fractions import Fraction
import re


_NUMBER_RE = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)")
_UNIT_RE = re.compile(r"[A-Za-z]+")
_INTEGER_RE = re.compile(r"[0-9]+")

_UNIT_SECONDS = {
    "d": (0, 86400),
    "day": (0, 86400),
    "days": (0, 86400),
    "h": (1, 3600),
    "hr": (1, 3600),
    "hrs": (1, 3600),
    "hour": (1, 3600),
    "hours": (1, 3600),
    "m": (2, 60),
    "min": (2, 60),
    "mins": (2, 60),
    "minute": (2, 60),
    "minutes": (2, 60),
    "s": (3, 1),
    "sec": (3, 1),
    "secs": (3, 1),
    "second": (3, 1),
    "seconds": (3, 1),
}


def parse_duration(text: str) -> int:
    """Convert a duration string to an integer number of seconds.

    Components must be ordered from largest unit to smallest, with each unit
    appearing at most once. A bare integer is interpreted as seconds.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a string")

    text = text.strip()
    if not text:
        raise ValueError("duration cannot be empty")

    if _INTEGER_RE.fullmatch(text):
        return int(text)

    position = 0
    previous_rank = -1
    total = Fraction(0)
    found_component = False

    while position < len(text):
        while position < len(text) and text[position].isspace():
            position += 1
        if position == len(text):
            break

        number_match = _NUMBER_RE.match(text, position)
        if number_match is None:
            raise ValueError(f"invalid duration near {text[position:]!r}")
        number_text = number_match.group()
        position = number_match.end()

        while position < len(text) and text[position].isspace():
            position += 1

        unit_match = _UNIT_RE.match(text, position)
        if unit_match is None:
            raise ValueError("each duration number must have a unit")
        unit_text = unit_match.group().lower()
        position = unit_match.end()

        unit = _UNIT_SECONDS.get(unit_text)
        if unit is None:
            raise ValueError(f"unknown duration unit: {unit_text!r}")
        rank, seconds_per_unit = unit
        if rank <= previous_rank:
            raise ValueError("duration units must appear once, in descending order")

        total += Fraction(number_text) * seconds_per_unit
        previous_rank = rank
        found_component = True

    if not found_component:
        raise ValueError("invalid duration")
    if total.denominator != 1:
        raise ValueError("duration is not a whole number of seconds")
    return total.numerator
