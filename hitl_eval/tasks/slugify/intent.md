# Stakeholder intent: slugify (SEALED)

Only the stakeholder sees this sheet. In condition C, answer the pipeline's
questions and correct its drafts from this sheet. Don't paste it in up front.

- **I1**: The slug is lowercase ASCII letters and digits, with words joined by
  a single hyphen. Any run of other characters becomes one hyphen. The slug
  never starts or ends with a hyphen.
- **I2**: Accented Latin letters become plain ASCII (`é`→`e`, `ñ`→`n`, `ü`→`u`).
  Characters with no ASCII equivalent, such as CJK or emoji, act as separators.
- **I3**: Apostrophes (`'` and `’`) are removed without adding a separator:
  `Don't Panic` → `dont-panic`.
- **I4**: `max_length` cuts the slug at a word boundary. The result is at most
  `max_length` characters, never ends with a hyphen, and never cuts a word,
  unless the first word alone is too long, in which case that word is cut.
  `None` means no limit. A `max_length` below 1 raises `ValueError`.
- **I5**: If nothing usable is left (for example `"!!!"`, `""` or `"東京"`),
  raise `ValueError`. Never return an empty slug.
- **I6**: A non-string title raises `TypeError`.
- **I7**: `&` becomes the word `and`: `Salt & Pepper` → `salt-and-pepper`,
  `R&D` → `r-and-d`.
