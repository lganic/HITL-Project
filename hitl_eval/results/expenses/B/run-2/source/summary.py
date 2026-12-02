from decimal import Decimal


def monthly_totals(expenses) -> dict[str, dict[str, Decimal]]:
    """Group expenses by calendar month and category, summing Decimal amounts."""
    totals: dict[str, dict[str, Decimal]] = {}
    for expense in expenses:
        month = expense.date.strftime("%Y-%m")
        categories = totals.setdefault(month, {})
        if expense.category in categories:
            categories[expense.category] += expense.amount
        else:
            categories[expense.category] = expense.amount
    return totals
