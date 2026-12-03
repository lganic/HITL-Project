"""Parse duration strings into integer seconds."""


_UNIT_SECONDS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
}


def parse_duration(text: str) -> int:
    """Return the total seconds represented by duration components in *text*.

    Each component is an ASCII nonnegative integer followed immediately by
    ``s``, ``m``, ``h``, or ``d``. Components may be concatenated or separated
    by whitespace. Unit suffixes are case-insensitive.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")

    text = text.strip()
    if not text:
        raise ValueError("duration must contain at least one component")

    total = 0
    index = 0
    length = len(text)

    while index < length:
        if not ("0" <= text[index] <= "9"):
            raise ValueError("expected an integer duration component")

        value = 0
        while index < length and "0" <= text[index] <= "9":
            value = value * 10 + (ord(text[index]) - ord("0"))
            index += 1

        if index >= length:
            raise ValueError("duration component is missing a unit")

        suffix = text[index]
        if suffix not in "sSmMhHdD":
            raise ValueError("unsupported duration unit")
        total += value * _UNIT_SECONDS[suffix.lower()]
        index += 1

        while index < length and text[index].isspace():
            index += 1

    return total
