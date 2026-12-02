import unittest
from datetime import date
from decimal import Decimal
from types import SimpleNamespace

from summary import monthly_totals


class MonthlyTotalsTests(unittest.TestCase):
    def test_monthly_totals_groups_by_month_and_category_using_decimal(self):
        expenses = [
            SimpleNamespace(date=date(2024, 1, 5), category="Food", amount=Decimal("0.10")),
            SimpleNamespace(date=date(2024, 1, 20), category="Food", amount=Decimal("0.20")),
            SimpleNamespace(date=date(2024, 1, 8), category="Travel", amount=Decimal("3.00")),
            SimpleNamespace(date=date(2024, 2, 1), category="Food", amount=Decimal("4.50")),
        ]

        totals = monthly_totals(expenses)

        self.assertEqual(
            totals,
            {
                "2024-01": {"Food": Decimal("0.30"), "Travel": Decimal("3.00")},
                "2024-02": {"Food": Decimal("4.50")},
            },
        )
        self.assertTrue(all(isinstance(total, Decimal) for month in totals.values() for total in month.values()))

    def test_monthly_totals_returns_empty_dict_for_no_expenses(self):
        self.assertEqual(monthly_totals([]), {})


if __name__ == "__main__":
    unittest.main()
