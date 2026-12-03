from collections import defaultdict
from decimal import Decimal
from typing import Dict, Iterable


def monthly_totals(expenses: Iterable) -> dict:
    """Return month/category totals, ordered chronologically and alphabetically."""
    totals = defaultdict(lambda: defaultdict(lambda: Decimal("0")))
    for expense in expenses:
        month = expense.date.strftime("%Y-%m")
        totals[month][expense.category] += expense.amount

    return {
        month: {category: totals[month][category] for category in sorted(totals[month])}
        for month in sorted(totals)
    }
