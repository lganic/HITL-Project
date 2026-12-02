"""Aggregate expenses by month and category, and compare them with budgets."""
from collections import defaultdict
from decimal import Decimal

from parsing import parse_category


def monthly_totals(expenses):
    totals = defaultdict(lambda: defaultdict(Decimal))
    for expense in expenses:
        totals[expense.date.strftime("%Y-%m")][expense.category] += expense.amount
    return {month: dict(sorted(totals[month].items())) for month in sorted(totals)}


def over_budget(expenses, budgets):
    limits = {parse_category(name): Decimal(limit) for name, limit in budgets.items()}
    return [(month, category, total, limits[category])
            for month, categories in monthly_totals(expenses).items()
            for category, total in categories.items()
            if category in limits and total > limits[category]]
