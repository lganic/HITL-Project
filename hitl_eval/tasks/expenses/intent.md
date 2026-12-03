# Stakeholder intent: expenses (SEALED)

Only the stakeholder sees this sheet. In condition C, answer the pipeline's
questions and correct its drafts from this sheet. Don't paste it in up front.

- **I1**: Amounts appear as `12.50`, `$12.50`, `1,234.56` (quoted in the CSV)
  or with surrounding spaces. Money is exact `Decimal`. No floats anywhere, so
  `0.10 + 0.20` totals exactly `0.30`.
- **I2**: Dates are ISO `YYYY-MM-DD` only. `03/01/2026` and `2026-13-01` are errors.
- **I3**: Any bad row fails the whole load with a `ValueError` whose message
  contains `line N`, where N is the physical line in the file (the header is
  line 1). No partial results. Blank lines are skipped but still count toward
  line numbers.
- **I4**: Categories are trimmed and lowercased (`" Food "` and `FOOD` are both
  `food`). An empty category is an error.
- **I5**: Negative amounts are refunds. They're allowed and reduce totals. A
  month/category whose total is zero or negative is still listed.
- **I6**: Header names are trimmed and case-insensitive, in any column order.
  Extra columns are ignored. A missing required column raises `ValueError`.
- **I7**: `monthly_totals` lists months chronologically and categories
  alphabetically within each month, in dict order.
- **I8**: The report prints, for each month, a line with the month, then one
  line per category (`  food: 12.50`, two-space indent, two decimals), then
  `  total: 20.00`. On any error it exits non-zero with a message on stderr
  (including the line number when there is one) and no traceback.
