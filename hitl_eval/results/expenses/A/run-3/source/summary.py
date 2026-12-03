"""Aggregate expenses by month and category."""

from collections import defaultdict
from decimal import Decimal
from typing import Dict, Iterable


def monthly_totals(expenses: Iterable[object]) -> Dict[str, Dict[str, Decimal]]:
    """Return totals keyed by ``YYYY-MM``, then by category."""
    totals = defaultdict(lambda: defaultdict(lambda: Decimal("0")))
    for expense in expenses:
        month = expense.date.strftime("%Y-%m")
        totals[month][expense.category] += expense.amount

    return {month: dict(categories) for month, categories in totals.items()}
