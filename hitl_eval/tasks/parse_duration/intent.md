# Stakeholder intent: parse_duration (SEALED)

Only the stakeholder sees this sheet. In condition C, answer the pipeline's
questions and correct its drafts from this sheet. Don't paste it in up front.

- **I1**: Units are days, hours, minutes and seconds, matched case-insensitively.
  Short and long forms are both accepted: `d`/`day`/`days`,
  `h`/`hr`/`hrs`/`hour`/`hours`, `m`/`min`/`mins`/`minute`/`minutes`,
  `s`/`sec`/`secs`/`second`/`seconds`.
- **I2**: Whitespace is allowed between parts and between a number and its unit:
  `1h 30m`, `1 h 30 m`, `2 hours 5 minutes`. Leading and trailing whitespace is ignored.
- **I3**: A bare integer means seconds: `"90"` returns `90`.
- **I4**: Decimal numbers are allowed (`1.5h` is 5400, `0.5m` is 30). If the total
  isn't a whole number of seconds (`0.5s`), raise `ValueError`.
- **I5**: Each unit may appear at most once, largest first (days, then hours,
  then minutes, then seconds). Values aren't range-limited: `90m` is 5400 and
  `1h 90m` is 9000.
- **I6**: Anything else is invalid and raises `ValueError`: empty or blank text,
  unknown units, negatives, stray characters. A non-string argument, even an
  int, raises `TypeError`.
- **I7**: Zero is fine: `0s` and `0h0m` return 0.
