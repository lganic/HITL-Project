"""Command-line monthly expense report."""

import sys

from expenses import load_expenses
from summary import monthly_totals


def main(argv):
    """Print a monthly report for the single CSV path in ``argv``.

    Return zero on success and a non-zero status after writing errors to stderr.
    """
    if len(argv) != 1:
        print("usage: report.py <csv_path>", file=sys.stderr)
        return 2

    try:
        totals = monthly_totals(load_expenses(argv[0]))
        lines = []
        for month, categories in totals.items():
            lines.append(month)
            month_total = sum(categories.values(), start=__import__("decimal").Decimal("0"))
            for category, amount in categories.items():
                lines.append(f"  {category}: {amount:.2f}")
            lines.append(f"  total: {month_total:.2f}")
        if lines:
            print("\n".join(lines))
        return 0
    except Exception as exc:
        # Keep command-line failures concise and never expose a traceback.
        print(str(exc) or exc.__class__.__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
