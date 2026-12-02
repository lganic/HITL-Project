"""Command-line monthly report: report.py CSV_PATH."""
import sys
from decimal import Decimal

from expenses import load_expenses
from summary import monthly_totals


def money(value):
    return f"{value.quantize(Decimal('0.01')):.2f}"


def format_report(totals):
    lines = []
    for month, categories in totals.items():
        lines.append(month)
        lines.extend(f"  {category}: {money(amount)}" for category, amount in categories.items())
        lines.append(f"  total: {money(sum(categories.values(), Decimal(0)))}")
    return "\n".join(lines)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 1:
        print("usage: report.py CSV_PATH", file=sys.stderr)
        return 2
    try:
        totals = monthly_totals(load_expenses(argv[0]))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    report = format_report(totals)
    if report:
        print(report)
    return 0


if __name__ == "__main__":
    sys.exit(main())
