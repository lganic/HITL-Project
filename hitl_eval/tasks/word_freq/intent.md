# Stakeholder intent: word_freq (SEALED)

Only the stakeholder sees this sheet. In condition C, answer the pipeline's
questions and review its requirements and designs **from this sheet**. Don't
volunteer it word for word at the start. Correct the pipeline when it asks
you something or when a draft contradicts the sheet.

- **I1**: Matching ignores case. Returned words are lowercase.
- **I2**: A word is a run of letters. Apostrophes inside a word stay in it
  (`don't` and `it's` are single words). Other punctuation separates words,
  hyphens included (`well-known` is `well` + `known`). Numbers are not words
  (`2024` is ignored).
- **I3**: Ties are ordered alphabetically, after sorting by count.
- **I4**: `n == 0` returns `[]`. An `n` larger than the number of distinct
  words returns every word. A negative `n` raises `ValueError`. Empty text
  returns `[]`.
- **I5**: A non-string `text` raises `TypeError`. A non-integer `n` (for
  example `2.5` or `"2"`) raises `TypeError`.
- **I6**: Accented and other non-ASCII letters are letters (`café` is one word).
