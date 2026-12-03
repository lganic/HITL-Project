import sys

from expenses import load_expenses
from summary import monthly_totals


def main(argv) -> int:
    if len(argv) != 1:
        print("error: expected one CSV path", file=sys.stderr)
        return 2

    try:
        totals = monthly_totals(load_expenses(argv[0]))
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    for month in sorted(totals):
        for category in sorted(totals[month]):
            print(f"{month}, {category}, {totals[month][category]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
