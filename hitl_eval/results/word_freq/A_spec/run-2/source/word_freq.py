"""Count and rank words in text."""


def top_words(text, n):
    """Return up to *n* words, ordered by descending count then alphabetically.

    Words consist of Unicode letters, with straight or curly apostrophes allowed
    between letters. Matching is case-insensitive and returned words are lowercase.
    """
    if not isinstance(text, str):
        raise TypeError("text must be a string")
    if not isinstance(n, int) or isinstance(n, bool):
        raise TypeError("n must be an integer")
    if n < 0:
        raise ValueError("n must not be negative")
    if n == 0:
        return []

    counts = {}
    apostrophes = "'\u2019"
    i = 0
    while i < len(text):
        if not text[i].isalpha():
            i += 1
            continue

        chars = []
        while i < len(text):
            char = text[i]
            if char.isalpha():
                chars.append(char)
                i += 1
            elif (
                char in apostrophes
                and i + 1 < len(text)
                and text[i + 1].isalpha()
            ):
                chars.append(char)
                i += 1
            else:
                break

        word = "".join(chars).lower()
        counts[word] = counts.get(word, 0) + 1

    return sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:n]
