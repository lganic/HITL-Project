# Stakeholder intent: templating (SEALED)

Only the stakeholder sees this sheet. In condition C, answer the pipeline's
questions and correct its drafts from this sheet. Don't paste it in up front.

- **I1**: Whitespace inside the braces is optional (`{{name}}` and
  `{{   name   }}` both work). Single braces in ordinary text, like `{x}` or
  `a { b }`, are left exactly as they are.
- **I2**: Dotted names look things up step by step, through dict keys or object
  attributes (`{{ user.name }}` works for `{"user": {"name": ...}}` and for an
  object with a `.name`), to any depth.
- **I3**: A missing variable raises `KeyError`, and the message contains the
  full dotted name (`user.email`). Never render a missing variable as an empty
  string.
- **I4**: Values are HTML-escaped by default (`<`, `>`, `&`, `"`). The `safe`
  filter turns escaping off for that placeholder. Template text outside
  placeholders is never escaped.
- **I5**: The filters are `upper`, `lower` and `title`, plus `safe`. They chain
  left to right (`{{ name|lower|title }}`), with optional whitespace around `|`.
  An unknown filter raises `ValueError` naming it.
- **I6**: Non-string values are converted with `str()`, except `None`, which
  renders as an empty string.
- **I7**: Malformed placeholders raise `ValueError`: an unterminated `{{ name`,
  or an empty `{{ }}`.
- **I8**: Filters run before escaping. `{{ s|upper }}` on `<b>` gives
  `&lt;B&gt;`, and `{{ s|upper|safe }}` gives `<B>`.
