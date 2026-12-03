"""Expense aggregation helpers."""

from collections import defaultdict
from decimal import Decimal
from typing import Dict


def monthly_totals(expenses):
    """Return totals grouped by YYYY-MM and then by category."""
    totals = defaultdict(lambda: defaultdict(lambda: Decimal("0")))
    for expense in expenses:
        month = expense.date.strftime("%Y-%m")
        totals[month][expense.category] += expense.amount

    return {month: dict(categories) for month, categories in totals.items()}

def over_budget(expenses, budgets: Dict[str, Decimal]):

    totals = {}

    for expense in expenses:

        totals[expense.category] += expense.amount

    output = []

    for category, amount in budgets.values():

        output.append((category, totals[category] > amount))