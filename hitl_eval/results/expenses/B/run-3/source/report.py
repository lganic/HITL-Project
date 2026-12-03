import sys

import expenses
import summary


def main(argv):
    """Print a sorted monthly report; return zero on success."""
    if not isinstance(argv, list) or len(argv) != 1:
        print("error: expected exactly one CSV path", file=sys.stderr)
        return 1

    try:
        records = expenses.load_expenses(argv[0])
        totals = summary.monthly_totals(records)
        lines = []
        for month in sorted(totals):
            lines.append(month)
            for category in sorted(totals[month]):
                lines.append(f"  {category}: {totals[month][category]}")
        if lines:
            sys.stdout.write("\n".join(lines) + "\n")
    except Exception as exc:
        message = str(exc).strip() or exc.__class__.__name__
        print(f"error: {message}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
