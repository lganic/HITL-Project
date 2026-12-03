"""Field parsers. Each raises ValueError with a short reason; the loader adds the line number."""
import datetime
import re
from decimal import Decimal

_AMOUNT = re.compile(r"\d+(?:\.\d+)?")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_amount(text):
    s = text.strip()
    negative = s.startswith("-")
    if negative:
        s = s[1:].strip()
    s = s.removeprefix("$").replace(",", "")
    if not _AMOUNT.fullmatch(s):
        raise ValueError(f"invalid amount {text.strip()!r}")
    value = Decimal(s)
    return -value if negative else value


def parse_date(text):
    s = text.strip()
    if not _DATE.fullmatch(s):
        raise ValueError(f"invalid date {s!r} (expected YYYY-MM-DD)")
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        raise ValueError(f"invalid date {s!r}") from None


def parse_category(text):
    s = text.strip().lower()
    if not s:
        raise ValueError("empty category")
    return s
