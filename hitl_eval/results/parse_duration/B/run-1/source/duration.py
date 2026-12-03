"""Parse duration strings into an integer number of seconds."""


_UNIT_SECONDS = {
    "s": 1,
    "m": 60,
    "h": 3600,
    "d": 86400,
}
_ASCII_WHITESPACE = " \t\r\n"


def parse_duration(text):
    """Return the total seconds represented by duration components in *text*.

    Components contain ASCII decimal digits immediately followed by ``s``,
    ``m``, ``h``, or ``d`` (case-insensitive). Components may be adjacent or
    separated by ASCII spaces, tabs, carriage returns, or line feeds.
    """
    if not isinstance(text, str):
        raise ValueError("duration must be a string")

    total_seconds = 0
    index = 0
    length = len(text)
    found_component = False

    while index < length:
        while index < length and text[index] in _ASCII_WHITESPACE:
            index += 1

        if index == length:
            break

        amount = 0
        amount_start = index
        while index < length and "0" <= text[index] <= "9":
            amount = amount * 10 + (ord(text[index]) - ord("0"))
            index += 1

        if index == amount_start or index == length:
            raise ValueError("malformed duration")

        unit = text[index]
        if "A" <= unit <= "Z":
            unit = chr(ord(unit) + (ord("a") - ord("A")))
        multiplier = _UNIT_SECONDS.get(unit)
        if multiplier is None:
            raise ValueError("malformed duration")

        total_seconds += amount * multiplier
        found_component = True
        index += 1

    if not found_component:
        raise ValueError("duration must contain at least one component")

    return total_seconds
