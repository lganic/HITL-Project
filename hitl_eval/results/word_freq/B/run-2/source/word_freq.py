def top_words(text: str, n: int) -> list[tuple[str, int]]:
    """Return up to n distinct words ranked by frequency and first appearance."""
    if n <= 0:
        return []

    counts: dict[str, int] = {}
    word_chars: list[str] = []

    def count_word() -> None:
        if word_chars:
            word = "".join(word_chars).casefold()
            counts[word] = counts.get(word, 0) + 1
            word_chars.clear()

    for char in text:
        if char.isalpha():
            word_chars.append(char)
        else:
            count_word()
    count_word()

    ranked = sorted(counts.items(), key=lambda item: -item[1])
    return ranked[:n]
