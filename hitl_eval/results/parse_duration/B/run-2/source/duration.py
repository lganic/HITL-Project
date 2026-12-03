def parse_duration(text):
    """Return the total seconds represented by duration text."""
    if not isinstance(text, str):
        raise TypeError("duration must be a string")

    factors = {"s": 1, "m": 60, "h": 3600, "d": 86400}
    ascii_whitespace = " \t\n\r\f\v"
    escaped_whitespace = {"t", "n", "r", "f", "v"}
    length = len(text)
    index = 0
    total = 0
    components = 0

    def skip_whitespace(position):
        while position < length:
            if text[position] in ascii_whitespace:
                position += 1
            elif (
                text[position] == "\\"
                and position + 1 < length
                and text[position + 1] in escaped_whitespace
            ):
                position += 2
            else:
                break
        return position

    index = skip_whitespace(index)
    while index < length:
        if not ("0" <= text[index] <= "9"):
            raise ValueError("malformed duration")

        value = 0
        while index < length and "0" <= text[index] <= "9":
            value = value * 10 + (ord(text[index]) - ord("0"))
            index += 1

        if index >= length:
            raise ValueError("missing duration unit")
        unit = text[index].lower()
        if unit not in factors:
            raise ValueError("unsupported duration unit")
        total += value * factors[unit]
        components += 1
        index += 1

        if index < length:
            next_index = skip_whitespace(index)
            if next_index == index:
                # The next component may begin immediately after this unit.
                if not ("0" <= text[index] <= "9"):
                    raise ValueError("malformed duration")
            else:
                index = next_index
                if index == length:
                    break
                if not ("0" <= text[index] <= "9"):
                    raise ValueError("malformed duration")

    if components == 0:
        raise ValueError("duration must contain a component")
    return total
