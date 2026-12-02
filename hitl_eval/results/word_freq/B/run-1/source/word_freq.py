from _word_freq_domain import count_words


def top_words(text: str, n: int) -> list[tuple[str, int]]:
    if not isinstance(text, str):
        raise TypeError("text must be a str")
    if not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("n must be an int, not bool")
    if n < 0:
        raise ValueError("n must be nonnegative")

    counts = count_words(text)
    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:n]
