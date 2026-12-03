"""Command-line monthly expense report."""

import sys
from typing import Sequence

from expenses import load_expenses
from summary import monthly_totals


def main(argv: Sequence[str]) -> int:
    """Print a monthly category report for the CSV path in ``argv``.

    Returns 0 on success, 2 for incorrect usage, and 1 if the input cannot be
    read or contains invalid expense data.
    """
    if len(argv) != 1:
        print("Usage: report.py <csv_path>", file=sys.stderr)
        return 2

    try:
        totals = monthly_totals(load_expenses(argv[0]))
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    print("Monthly expense report")
    if not totals:
        print("No expenses found.")
        return 0

    for month in sorted(totals):
        print(month)
        for category in sorted(totals[month]):
            print(f"  {category}: {totals[month][category]}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
