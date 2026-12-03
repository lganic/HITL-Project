# Change request: stock history

Keep a history of stock changes.

- `Inventory` gets a method `history(sku)` that returns a list of
  `(action, qty)` tuples in the order they happened. `action` is `"add"` or
  `"remove"`. A SKU with no history returns `[]`. SKU matching follows the
  existing rules.
- History is saved with the stock and is still there after the file is reopened.
- Failed operations are not recorded.
- The CLI gets a new command, `history SKU`, which prints one line per entry,
  such as `add 5`.
- Everything else, including the output of `show`, must behave exactly as before.
