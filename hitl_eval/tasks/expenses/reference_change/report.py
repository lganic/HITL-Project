"""Command-line monthly report: report.py CSV_PATH [--budget BUDGET_JSON]."""
import argparse
import json
import sys
from decimal import Decimal

from expenses import load_expenses
from summary import monthly_totals, over_budget


def money(value):
    return f"{value.quantize(Decimal('0.01')):.2f}"


def format_report(totals):
    lines = []
    for month, categories in totals.items():
        lines.append(month)
        lines.extend(f"  {category}: {money(amount)}" for category, amount in categories.items())
        lines.append(f"  total: {money(sum(categories.values(), Decimal(0)))}")
    return "\n".join(lines)


def load_budgets(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("budget file must be a JSON object of category -> limit")
    return {category: Decimal(str(limit)) for category, limit in data.items()}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="report.py")
    parser.add_argument("csv_path")
    parser.add_argument("--budget")
    args = parser.parse_args(argv)
    try:
        expenses = load_expenses(args.csv_path)
        budgets = load_budgets(args.budget) if args.budget else None
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    report = format_report(monthly_totals(expenses))
    if report:
        print(report)
    if budgets is not None:
        for month, category, total, limit in over_budget(expenses, budgets):
            print(f"OVER BUDGET: {category} {month} {money(total)}/{money(limit)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
