def count_words(text: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    token: list[str] = []

    def record_token() -> None:
        if token:
            word = "".join(token).casefold()
            counts[word] = counts.get(word, 0) + 1
            token.clear()

    for character in text:
        if character.isalpha():
            token.append(character)
        else:
            record_token()

    record_token()
    return counts
