"""Reference implementation of the change request (validates the change tests)."""
import re
from fractions import Fraction

UNITS = [
    (604800, ("w", "week", "weeks")),
    (86400, ("d", "day", "days")),
    (3600, ("h", "hr", "hrs", "hour", "hours")),
    (60, ("m", "min", "mins", "minute", "minutes")),
    (1, ("s", "sec", "secs", "second", "seconds")),
]
ALIASES = {alias: (rank, seconds) for rank, (seconds, names) in enumerate(UNITS) for alias in names}
PART = re.compile(r"\s*(\d+(?:\.\d+)?)\s*([a-z]+)\s*")


def parse_duration(text):
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    s = text.strip().lower()
    if not s:
        raise ValueError("empty duration")
    if re.fullmatch(r"\d+", s):
        return int(s)
    position, last_rank, total = 0, -1, Fraction(0)
    while position < len(s):
        match = PART.match(s, position)
        if not match or match.group(2) not in ALIASES:
            raise ValueError(f"invalid duration: {text!r}")
        rank, seconds = ALIASES[match.group(2)]
        if rank <= last_rank:
            raise ValueError("units must appear once, largest first")
        last_rank = rank
        total += Fraction(match.group(1)) * seconds
        position = match.end()
    if total.denominator != 1:
        raise ValueError("duration is not a whole number of seconds")
    return int(total)
