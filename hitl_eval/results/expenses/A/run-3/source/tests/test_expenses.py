import csv
import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from expenses import Expense, load_expenses
from summary import monthly_totals


class ExpenseTests(unittest.TestCase):
    def write_csv(self, directory, rows):
        path = Path(directory) / "expenses.csv"
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["date", "category", "amount"])
            writer.writerows(rows)
        return path

    def test_load_and_aggregate(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_csv(directory, [
                ["2025-03-02", "Food", "4.25"],
                ["2025-03-18", "Food", "1.75"],
                ["2025-04-01", "Travel", "12.00"],
            ])
            expenses = load_expenses(path)

        self.assertEqual(expenses[0], Expense(date(2025, 3, 2), "Food", Decimal("4.25")))
        self.assertEqual(monthly_totals(expenses), {
            "2025-03": {"Food": Decimal("6.00")},
            "2025-04": {"Travel": Decimal("12.00")},
        })

    def test_invalid_record_has_row_number(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_csv(directory, [["not-a-date", "Food", "2"]])
            with self.assertRaisesRegex(ValueError, "row 2"):
                load_expenses(path)


if __name__ == "__main__":
    unittest.main()
