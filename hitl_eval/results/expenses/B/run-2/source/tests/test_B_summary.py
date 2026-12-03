import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from expenses import load_expenses
from summary import monthly_totals


class MonthlyTotalsTests(unittest.TestCase):
    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(monthly_totals([]), {})

    def test_groups_by_month_and_category_using_decimal_sums(self):
        with tempfile.TemporaryDirectory() as tempdir:
            path = Path(tempdir) / "expenses.csv"
            path.write_text(
                "date,category,amount\n"
                "2024-01-02,Food,0.10\n"
                "2024-01-18,Food,0.20\n"
                "2024-01-18,Rent,8\n"
                "2024-02-01,Food,1.25\n",
                encoding="utf-8",
            )
            totals = monthly_totals(load_expenses(path))

        self.assertEqual(
            totals,
            {
                "2024-01": {"Food": Decimal("0.30"), "Rent": Decimal("8")},
                "2024-02": {"Food": Decimal("1.25")},
            },
        )
        self.assertTrue(
            all(isinstance(value, Decimal) for month in totals.values() for value in month.values())
        )


if __name__ == "__main__":
    unittest.main()
