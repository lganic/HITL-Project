# Change request: monthly budgets

Add budget checking.

- `summary.py` gets `over_budget(expenses, budgets)`. `budgets` maps a
  category to a monthly limit (a `Decimal`). It returns a list of
  `(month, category, total, limit)` tuples, one for each month where a
  category's total is **strictly greater** than its limit, sorted by month,
  then category. Categories without a budget are never over budget. Category
  names in `budgets` are normalised the same way as in the CSV.
- The report accepts an optional budget file: `main([csv_path, '--budget', 'budget.json'])`.
  The file is a JSON object of category to number. After the normal report,
  print one line per overspend in this form: `OVER BUDGET: food 2026-01 30.00/25.00`.
- Without `--budget`, the report must be exactly as before.
