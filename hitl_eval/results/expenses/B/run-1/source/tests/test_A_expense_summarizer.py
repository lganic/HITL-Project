import contextlib
import csv
import io
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path

from expenses import Expense, load_expenses
from report import main
from summary import monthly_totals


class ExpenseSummarizerAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_csv(self, text, name="expenses.csv"):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def test_load_expenses_parses_reordered_headers_and_ignores_extra_columns_and_blank_rows(self):
        path = self.write_csv(
            "amount,extra,category,date\n"
            " 12.30 ,ignored, Food , 2024-03-09 \n"
            "\n"
        )

        expenses = load_expenses(path)

        self.assertEqual(len(expenses), 1)
        self.assertIsInstance(expenses[0], Expense)
        self.assertEqual(expenses[0].date, date(2024, 3, 9))
        self.assertIsInstance(expenses[0].date, date)
        self.assertEqual(expenses[0].category, "Food")
        self.assertIsInstance(expenses[0].category, str)
        self.assertEqual(expenses[0].amount, Decimal("12.30"))
        self.assertIsInstance(expenses[0].amount, Decimal)

    def test_load_expenses_accepts_headers_with_no_data_rows(self):
        self.assertEqual(load_expenses(self.write_csv("date,category,amount\n")), [])

    def test_load_expenses_rejects_missing_or_duplicate_required_headers(self):
        invalid_inputs = (
            "date,category\n2024-01-01,Food\n",
            "date,date,category,amount\n2024-01-01,2024-01-02,Food,1\n",
            "date,category,amount,amount\n2024-01-01,Food,1,2\n",
        )
        for index, text in enumerate(invalid_inputs):
            with self.subTest(index=index):
                with self.assertRaises(Exception):
                    load_expenses(self.write_csv(text, f"invalid_headers_{index}.csv"))

    def test_load_expenses_rejects_malformed_rows_without_returning_partial_data(self):
        path = self.write_csv(
            "date,category,amount\n"
            "2024-01-01,Food,1.00\n"
            "2024-01-02,Food\n"
        )
        with self.assertRaises(Exception):
            load_expenses(path)

    def test_load_expenses_rejects_invalid_dates_empty_categories_and_invalid_amounts(self):
        invalid_rows = (
            "2024-2-01,Food,1\n",
            "2023-02-29,Food,1\n",
            "2024-01-01,   ,1\n",
            "2024-01-01,Food,1e2\n",
            "2024-01-01,Food,NaN\n",
            "2024-01-01,Food,Infinity\n",
        )
        for index, row in enumerate(invalid_rows):
            with self.subTest(row=row):
                path = self.write_csv("date,category,amount\n" + row, f"invalid_row_{index}.csv")
                with self.assertRaises(Exception):
                    load_expenses(path)

    def test_monthly_totals_groups_by_month_and_category_and_returns_empty_dict_for_empty_input(self):
        expenses = [
            Expense(date(2024, 1, 31), "Food", Decimal("1.20")),
            Expense(date(2024, 1, 1), "Food", Decimal("2.30")),
            Expense(date(2024, 1, 2), "Rent", Decimal("5")),
            Expense(date(2024, 2, 1), "Food", Decimal("-1")),
        ]

        self.assertEqual(
            monthly_totals(expenses),
            {
                "2024-01": {"Food": Decimal("3.50"), "Rent": Decimal("5")},
                "2024-02": {"Food": Decimal("-1")},
            },
        )
        self.assertEqual(monthly_totals([]), {})

    def test_monthly_totals_are_exact_independent_of_active_decimal_precision(self):
        expenses = [
            Expense(date(2024, 1, 1), "Food", Decimal("123.45")),
            Expense(date(2024, 1, 2), "Food", Decimal("0.006")),
        ]
        with localcontext() as ctx:
            ctx.prec = 2
            totals = monthly_totals(expenses)

        self.assertEqual(totals["2024-01"]["Food"], Decimal("123.456"))

    def test_main_prints_sorted_months_and_categories_with_fixed_point_totals(self):
        path = self.write_csv(
            "date,category,amount\n"
            "2024-02-01,Food,-1.20\n"
            "2024-01-02,Rent,2.00\n"
            "2024-01-01,Food,1.25\n"
            "2024-01-03,Food,2\n"
        )
        stdout = io.StringIO()
        stderr = io.StringIO()

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main([str(path)])

        self.assertEqual(result, 0)
        self.assertEqual(
            stdout.getvalue(),
            "2024-01\n  Food: 3.25\n  Rent: 2.00\n2024-02\n  Food: -1.20\n",
        )
        self.assertEqual(stderr.getvalue(), "")

    def test_main_prints_exact_empty_report(self):
        path = self.write_csv("date,category,amount\n")
        stdout = io.StringIO()
        stderr = io.StringIO()

        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main([str(path)])

        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "No expenses.\n")
        self.assertEqual(stderr.getvalue(), "")

    def test_main_rejects_invalid_argument_counts_with_code_2_and_no_report(self):
        for argv in ([], ["one.csv", "two.csv"]):
            with self.subTest(argv=argv):
                stdout = io.StringIO()
                stderr = io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    result = main(argv)
                self.assertEqual(result, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertTrue(stderr.getvalue())

    def test_main_reports_file_or_csv_errors_without_partial_output(self):
        missing_path = self.root / "missing.csv"
        invalid_csv = self.write_csv(
            "date,category,amount\n"
            "2024-01-01,Food,1\n"
            "not-a-date,Food,2\n",
            "invalid.csv",
        )
        for path in (missing_path, invalid_csv):
            with self.subTest(path=path):
                stdout = io.StringIO()
                stderr = io.StringIO()
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    result = main([str(path)])
                self.assertEqual(result, 1)
                self.assertEqual(stdout.getvalue(), "")
                self.assertTrue(stderr.getvalue())

    def test_report_script_exits_successfully_and_prints_report(self):
        path = self.write_csv("date,category,amount\n2024-04-01,Books,3.50\n")
        script = Path(__file__).resolve().parents[1] / "report.py"
        completed = subprocess.run(
            [sys.executable, str(script), str(path)],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, "2024-04\n  Books: 3.50\n")
        self.assertEqual(completed.stderr, "")


if __name__ == "__main__":
    unittest.main()
