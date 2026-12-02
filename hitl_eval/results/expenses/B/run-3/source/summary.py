import decimal


def monthly_totals(expenses):
    """Aggregate expenses by zero-padded month and category."""
    totals = {}
    for expense in expenses:
        month = f"{expense.date.year:04d}-{expense.date.month:02d}"
        categories = totals.setdefault(month, {})
        if expense.category in categories:
            categories[expense.category] += expense.amount
        else:
            categories[expense.category] = decimal.Decimal(expense.amount)
    return totals
