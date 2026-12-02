"""Aggregation helpers for expense records."""

from collections import defaultdict
from decimal import Decimal


def monthly_totals(expenses):
    """Return monthly category totals, ordered by month and category."""
    totals = defaultdict(lambda: defaultdict(lambda: Decimal("0")))
    for expense in expenses:
        month = expense.date.strftime("%Y-%m")
        totals[month][expense.category] += expense.amount

    return {
        month: {category: categories[category] for category in sorted(categories)}
        for month, categories in sorted(totals.items())
    }
