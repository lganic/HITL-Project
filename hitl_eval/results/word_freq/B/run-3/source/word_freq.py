__all__ = ["top_words"]


def top_words(text: str, n: int) -> list[tuple[str, int]]:
    if n <= 0:
        return []

    counts: dict[str, tuple[int, int]] = {}
    start = None

    for index in range(len(text) + 1):
        is_token_char = index < len(text) and text[index].isalnum()
        if is_token_char:
            if start is None:
                start = index
        elif start is not None:
            word = text[start:index].lower()
            if word in counts:
                count, first_position = counts[word]
                counts[word] = (count + 1, first_position)
            else:
                counts[word] = (1, len(counts))
            start = None

    ordered = sorted(
        counts.items(),
        key=lambda item: (-item[1][0], item[1][1]),
    )
    return [(word, count) for word, (count, _) in ordered[:n]]
