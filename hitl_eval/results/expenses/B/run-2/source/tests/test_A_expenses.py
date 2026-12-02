import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from expenses import load_expenses


class LoadExpensesTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "expenses.csv"

    def write_csv(self, content):
        self.path.write_text(content, encoding="utf-8")
        return self.path

    def test_load_expenses_parses_rows_and_ignores_extra_columns_and_blank_rows(self):
        path = self.write_csv(
            "amount,extra,category,date\n"
            " 12.30 ,ignored, Food ,2024-02-03\n"
            "\n"
            "-0.10,also ignored,Food,2024-02-04\n"
        )

        expenses = load_expenses(path)

        self.assertEqual(len(expenses), 2)
        self.assertEqual(expenses[0].date, date(2024, 2, 3))
        self.assertIsInstance(expenses[0].date, date)
        self.assertEqual(expenses[0].category, "Food")
        self.assertIsInstance(expenses[0].category, str)
        self.assertEqual(expenses[0].amount, Decimal("12.30"))
        self.assertIsInstance(expenses[0].amount, Decimal)
        self.assertEqual(expenses[1].amount, Decimal("-0.10"))

    def test_load_expenses_returns_empty_list_for_headers_without_data(self):
        self.assertEqual(
            load_expenses(self.write_csv("category,date,amount\n")), []
        )

    def test_load_expenses_rejects_invalid_csv_content_with_value_error(self):
        invalid_csvs = [
            "date,category\n2024-01-01,Food\n",
            "date,category,amount,date\n2024-01-01,Food,1,2024-01-01\n",
            "date,category,amount\n2024-01-01,Food\n",
            "date,category,amount\n2024-01-01,Food,1,extra\n",
            "date,category,amount\nnot-a-date,Food,1\n",
            "date,category,amount\n2024-01-01,Food,not-a-number\n",
            "date,category,amount\n2024-01-01,   ,1\n",
        ]
        for content in invalid_csvs:
            with self.subTest(content=content):
                with self.assertRaises(ValueError):
                    load_expenses(self.write_csv(content))

    def test_load_expenses_propagates_file_access_errors(self):
        missing_path = Path(self.temp_dir.name) / "missing.csv"
        with self.assertRaises(FileNotFoundError):
            load_expenses(missing_path)


if __name__ == "__main__":
    unittest.main()
