# Stakeholder intent: inventory (SEALED)

Only the stakeholder sees this sheet. In condition C, answer the pipeline's
questions and correct its drafts from this sheet. Don't paste it in up front.

- **I1**: SKUs are trimmed and case-insensitive. They are stored and shown in
  uppercase (`" abc-1 "` is `ABC-1`).
- **I2**: Quantities must be integers. Anything else, including `True`, `2.5`
  and `"3"`, raises `TypeError`. Zero or negative raises `ValueError`.
- **I3**: Removing more than is in stock raises `ValueError` and changes
  nothing. Removing a SKU that was never added raises `KeyError`.
- **I4**: A SKU that reaches 0 stays in the inventory, because "out of stock"
  is useful to know. It still appears in `low_stock` and `show`.
  `quantity()` of an unknown SKU returns 0.
- **I5**: Every change is saved to the file immediately, so a new
  `Inventory(path)` sees it. A missing file means an empty inventory, and the
  file isn't created until the first change. A corrupt or unreadable file makes
  the constructor raise `ValueError`. Never silently start over.
- **I6**: `low_stock(threshold)` returns `(sku, qty)` tuples with quantity
  **strictly below** the threshold, sorted by quantity, then SKU.
- **I7**: CLI `show` prints one line per SKU, `SKU QTY` with a single space,
  sorted by SKU. An empty inventory prints nothing. Success exits with 0.
- **I8**: CLI errors (bad quantity, over-removal, unknown SKU, corrupt file)
  exit non-zero with a one-line message on stderr, no traceback, and leave the
  file unchanged.
