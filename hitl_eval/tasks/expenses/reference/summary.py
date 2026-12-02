"""Aggregate expenses by month and category."""
from collections import defaultdict
from decimal import Decimal


def monthly_totals(expenses):
    totals = defaultdict(lambda: defaultdict(Decimal))
    for expense in expenses:
        totals[expense.date.strftime("%Y-%m")][expense.category] += expense.amount
    return {month: dict(sorted(totals[month].items())) for month in sorted(totals)}
