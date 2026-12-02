"""Parse human-readable durations into whole seconds."""

import re
from fractions import Fraction


_UNIT_SECONDS = {}
for aliases, seconds in (
    (("ns", "nanosecond", "nanoseconds"), 1 / 1_000_000_000),
    (("us", "microsecond", "microseconds"), 1 / 1_000_000),
    (("ms", "millisecond", "milliseconds"), 1 / 1_000),
    (("s", "sec", "secs", "second", "seconds"), 1),
    (("m", "min", "mins", "minute", "minutes"), 60),
    (("h", "hr", "hrs", "hour", "hours"), 60 * 60),
    (("d", "day", "days"), 24 * 60 * 60),
    (("w", "week", "weeks"), 7 * 24 * 60 * 60),
):
    for alias in aliases:
        # Keep fractional-unit factors exact rather than using floats.
        if alias == "ns":
            factor = Fraction(1, 1_000_000_000)
        elif alias == "us":
            factor = Fraction(1, 1_000_000)
        elif alias == "ms":
            factor = Fraction(1, 1_000)
        else:
            factor = Fraction(seconds)
        _UNIT_SECONDS[alias] = factor

_TOKEN = re.compile(r"(\d+(?:\.\d+)?|\.\d+)\s*([a-zA-Z]+)")


def parse_duration(text):
    """Return the total whole seconds represented by *text*.

    Durations may combine units without separators (``"1h30m"``) or with
    whitespace (``"1 hour 30 minutes"``). Supported units are weeks, days,
    hours, minutes, seconds, milliseconds, microseconds, and nanoseconds,
    using their common abbreviations or names. A leading sign applies to the
    complete duration. Fractional values are allowed; subsecond totals are
    truncated toward zero when converted to an integer.

    Raises ``TypeError`` if *text* is not a string and ``ValueError`` if it
    is empty or contains an invalid token or unit.
    """
    if not isinstance(text, str):
        raise TypeError("duration must be a string")

    value = text.strip()
    if not value:
        raise ValueError("duration must not be empty")

    sign = 1
    if value[0] in "+-":
        if value[0] == "-":
            sign = -1
        value = value[1:]
        if not value:
            raise ValueError("duration must contain a value and unit")

    total = Fraction(0)
    position = 0
    found_token = False
    while position < len(value):
        while position < len(value) and value[position].isspace():
            position += 1
        if position == len(value):
            break

        match = _TOKEN.match(value, position)
        if match is None:
            raise ValueError("invalid duration at position {}".format(position))

        number, unit = match.groups()
        factor = _UNIT_SECONDS.get(unit.lower())
        if factor is None:
            raise ValueError("unknown duration unit: {!r}".format(unit))

        total += Fraction(number) * factor
        found_token = True
        position = match.end()

    if not found_token:
        raise ValueError("duration must contain a value and unit")

    return int(sign * total)
