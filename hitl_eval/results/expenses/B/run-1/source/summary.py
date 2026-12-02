from decimal import Decimal


def _add_exact(left: Decimal, right: Decimal) -> Decimal:
    """Add finite Decimals without applying the active decimal context."""
    left_tuple = left.as_tuple()
    right_tuple = right.as_tuple()

    def signed_coefficient(value_tuple):
        coefficient = int("".join(str(digit) for digit in value_tuple.digits) or "0")
        return -coefficient if value_tuple.sign else coefficient

    exponent = min(left_tuple.exponent, right_tuple.exponent)
    total = (
        signed_coefficient(left_tuple) * 10 ** (left_tuple.exponent - exponent)
        + signed_coefficient(right_tuple) * 10 ** (right_tuple.exponent - exponent)
    )
    sign = 1 if total < 0 else 0
    digits = tuple(int(digit) for digit in str(abs(total)))
    return Decimal((sign, digits, exponent))


def monthly_totals(expenses) -> dict[str, dict[str, Decimal]]:
    """Return exact totals grouped by calendar month and category."""
    totals: dict[str, dict[str, Decimal]] = {}
    for expense in expenses:
        month = expense.date.strftime("%Y-%m")
        categories = totals.setdefault(month, {})
        if expense.category in categories:
            categories[expense.category] = _add_exact(
                categories[expense.category], expense.amount
            )
        else:
            categories[expense.category] = expense.amount
    return totals
