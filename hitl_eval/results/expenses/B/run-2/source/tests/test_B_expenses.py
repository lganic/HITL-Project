import tempfile
import unittest
from pathlib import Path

from expenses import load_expenses


class ExpenseLoaderTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.path = Path(self.tempdir.name) / "expenses.csv"

    def write_csv(self, content):
        self.path.write_text(content, encoding="utf-8")
        return self.path

    def test_loads_reordered_headers_and_ignores_extra_column(self):
        path = self.write_csv(
            "amount,notes,date,category\n"
            " 12.40 ,ignored,2024-03-09,  Travel  \n"
        )

        expenses = load_expenses(path)

        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses[0].date.isoformat(), "2024-03-09")
        self.assertEqual(type(expenses[0].date).__name__, "date")
        self.assertEqual(expenses[0].category, "Travel")
        self.assertIsInstance(expenses[0].category, str)
        self.assertEqual(str(expenses[0].amount), "12.40")
        from decimal import Decimal
        self.assertIsInstance(expenses[0].amount, Decimal)

    def test_accepts_string_path(self):
        path = self.write_csv("date,category,amount\n2024-01-02,Food,3\n")
        expenses = load_expenses(str(path))
        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses[0].category, "Food")

    def test_valid_header_only_csv_and_blank_rows_return_empty_list(self):
        self.write_csv("date,category,amount\n\n")
        self.assertEqual(load_expenses(self.path), [])

    def test_rejects_missing_or_duplicate_required_headers(self):
        invalid_csvs = (
            "date,category\n2024-01-01,Food\n",
            "date,category,amount,date\n2024-01-01,Food,1,2024-01-01\n",
        )
        for content in invalid_csvs:
            with self.subTest(content=content):
                self.write_csv(content)
                with self.assertRaises(ValueError):
                    load_expenses(self.path)

    def test_rejects_rows_with_missing_or_extra_fields(self):
        invalid_csvs = (
            "date,category,amount\n2024-01-01,Food\n",
            "date,category,amount\n2024-01-01,Food,1,extra\n",
        )
        for content in invalid_csvs:
            with self.subTest(content=content):
                self.write_csv(content)
                with self.assertRaises(ValueError):
                    load_expenses(self.path)

    def test_rejects_invalid_date_amount_and_empty_category(self):
        invalid_csvs = (
            "date,category,amount\n2024-02-30,Food,1\n",
            "date,category,amount\n2024-01-01,Food,not-a-number\n",
            "date,category,amount\n2024-01-01,   ,1\n",
        )
        for content in invalid_csvs:
            with self.subTest(content=content):
                self.write_csv(content)
                with self.assertRaises(ValueError):
                    load_expenses(self.path)


if __name__ == "__main__":
    unittest.main()
