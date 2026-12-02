"""Parse human-written durations into whole seconds."""

import re
from decimal import Decimal


_UNIT_SECONDS = {
    "w": 604800,
    "week": 604800,
    "weeks": 604800,
    "d": 86400,
    "day": 86400,
    "days": 86400,
    "h": 3600,
    "hr": 3600,
    "hrs": 3600,
    "hour": 3600,
    "hours": 3600,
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
    "ms": Decimal("0.001"),
    "msec": Decimal("0.001"),
    "msecs": Decimal("0.001"),
    "millisecond": Decimal("0.001"),
    "milliseconds": Decimal("0.001"),
}

_UNIT_PATTERN = "|".join(
    re.escape(unit) for unit in sorted(_UNIT_SECONDS, key=len, reverse=True)
)
_TOKEN = re.compile(
    rf"(?P<number>(?:\d+(?:\.\d+)?|\.\d+))\s*"
    rf"(?P<unit>{_UNIT_PATTERN})(?![A-Za-z])",
    re.IGNORECASE,
)


def parse_duration(text: str) -> int:
    """Return the duration in whole seconds.

    Components may be concatenated or separated by whitespace or a comma,
    for example ``"1h30m"``, ``"1 hour, 30 minutes"``, or ``"2.5s"``.
    Supported units are weeks, days, hours, minutes, seconds, and
    milliseconds, including common abbreviations. A leading sign applies to
    the entire duration. Durations that do not add up to a whole second are
    rejected rather than rounded.

    Raises:
        TypeError: If *text* is not a string.
        ValueError: If the input is empty, malformed, or not a whole number
            of seconds.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    source = text.strip()
    if not source:
        raise ValueError("duration must not be empty")

    sign = 1
    if source[0] in "+-":
        if source[0] == "-":
            sign = -1
        source = source[1:].lstrip()

    if not source:
        raise ValueError("duration must contain at least one component")

    total = Decimal(0)
    position = 0
    components = 0

    while position < len(source):
        # Whitespace between components is allowed; commas may also separate
        # them, but leading, repeated, or trailing commas are invalid.
        while position < len(source) and source[position].isspace():
            position += 1
        if position == len(source) or source[position] == ",":
            raise ValueError(f"invalid duration: {text!r}")

        match = _TOKEN.match(source, position)
        if match is None:
            raise ValueError(f"invalid duration: {text!r}")

        number = Decimal(match.group("number"))
        unit = match.group("unit").lower()
        total += number * Decimal(_UNIT_SECONDS[unit])
        components += 1
        position = match.end()

        while position < len(source) and source[position].isspace():
            position += 1
        if position < len(source) and source[position] == ",":
            position += 1
            while position < len(source) and source[position].isspace():
                position += 1
            if position == len(source) or source[position] == ",":
                raise ValueError(f"invalid duration: {text!r}")

    if components == 0:
        raise ValueError(f"invalid duration: {text!r}")

    if total != total.to_integral_value():
        raise ValueError("duration does not represent a whole number of seconds")

    return sign * int(total)
