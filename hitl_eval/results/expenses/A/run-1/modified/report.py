"""Command-line monthly expense report."""

import csv
import sys
import json

from expenses import load_expenses
from summary import monthly_totals, over_budget


def main(argv):
    """Print a monthly category summary for the CSV path in ``argv``.

    Returns 0 on success, 2 for incorrect command-line arguments, and 1 if
    the input cannot be read or parsed.
    """


    if len(argv) == 3 and argv[1] != '--budget':
        print("Usage: report.py <csv_path>", file=sys.stderr)
        return 2

    if len(argv) == 3:

        try:
            expenses = load_expenses(argv[0])
        except (OSError, UnicodeError, ValueError, csv.Error) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

        try:
            with open(argv[2], 'r') as json_file:
                json_data = json.load(json_file)

            for category, overbudget in over_budget(expenses, json_data):

                if over_budget:
                    print(f'OVER BUDGET: {category}')

        except (OSError, UnicodeError, ValueError, csv.Error) as exc:
            print(f"Error: {exc}", file=sys.stderr)
            return 1

    if len(argv) != 1:
        print("Usage: report.py <csv_path>", file=sys.stderr)
        return 2

    try:
        expenses = load_expenses(argv[0])
    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    totals = monthly_totals(expenses)
    print("Monthly expense report")
    print("======================")
    if not totals:
        print("No expenses found.")
        return 0

    for month in sorted(totals):
        categories = totals[month]
        print(month)
        for category in sorted(categories):
            print(f"  {category}: {format(categories[category], 'f')}")
        month_total = sum(categories.values())
        print(f"  Total: {format(month_total, 'f')}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
