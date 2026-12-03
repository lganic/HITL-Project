"""Aggregate expenses by calendar month and category."""

from collections import defaultdict
from decimal import Decimal
from typing import Iterable

from expenses import Expense


def monthly_totals(expenses: Iterable[Expense]) -> dict[str, dict[str, Decimal]]:
    """Return totals keyed by YYYY-MM, then by category."""
    totals = defaultdict(lambda: defaultdict(Decimal))
    for expense in expenses:
        month = expense.date.strftime("%Y-%m")
        totals[month][expense.category] += expense.amount

    return {
        month: dict(category_totals)
        for month, category_totals in totals.items()
    }
