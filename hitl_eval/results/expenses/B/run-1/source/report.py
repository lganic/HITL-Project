import sys

from expenses import load_expenses
from summary import monthly_totals


def main(argv) -> int:
    if len(argv) != 1:
        print("Usage: python report.py <csv_path>", file=sys.stderr)
        return 2

    try:
        expenses = load_expenses(argv[0])
        totals = monthly_totals(expenses)
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if not totals:
        sys.stdout.write("No expenses.\n")
        return 0

    lines = []
    for month in sorted(totals):
        lines.append(f"{month}\n")
        for category in sorted(totals[month]):
            lines.append(f"  {category}: {format(totals[month][category], 'f')}\n")
    sys.stdout.write("".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
