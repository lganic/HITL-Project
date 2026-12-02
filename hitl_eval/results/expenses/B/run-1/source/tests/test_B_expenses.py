import csv
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date
from decimal import Decimal, localcontext
from pathlib import Path

from expenses import Expense, load_expenses
from report import main
from summary import monthly_totals


class ExpenseLoaderTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "expenses.csv"

    def write_csv(self, text):
        self.path.write_text(text, encoding="utf-8")
        return self.path

    def test_load_expenses_accepts_reordered_headers_extra_columns_and_strips_values(self):
        path = self.write_csv(
            "amount,category,extra,date\n"
            " 12.50 , Food ,ignored, 2024-02-03 \n"
            "\n"
        )
        expenses = load_expenses(path)
        self.assertEqual(len(expenses), 1)
        expense = expenses[0]
        self.assertIsInstance(expense, Expense)
        self.assertIsInstance(expense.date, date)
        self.assertIsInstance(expense.amount, Decimal)
        self.assertEqual((expense.date, expense.category, expense.amount),
                         (date(2024, 2, 3), "Food", Decimal("12.50")))

    def test_load_expenses_returns_empty_list_for_header_only_csv(self):
        self.assertEqual(load_expenses(self.write_csv("date,category,amount\n")), [])

    def test_load_expenses_rejects_missing_or_duplicate_required_headers(self):
        for text in (
            "date,category\n2024-01-01,Food\n",
            "date,date,category,amount\n2024-01-01,2024-01-02,Food,1\n",
        ):
            with self.subTest(text=text):
                self.write_csv(text)
                with self.assertRaises(Exception):
                    load_expenses(self.path)

    def test_load_expenses_rejects_malformed_rows_dates_categories_and_amounts(self):
        invalid_files = (
            "date,category,amount\n2024-01-01,Food\n",
            "date,category,amount\n2024-1-02,Food,1\n",
            "date,category,amount\n2023-02-29,Food,1\n",
            "date,category,amount\n2024-01-01,   ,1\n",
            "date,category,amount\n2024-01-01,Food,1e2\n",
            "date,category,amount\n2024-01-01,Food,NaN\n",
            "date,category,amount\n2024-01-01,Food,Infinity\n",
        )
        for text in invalid_files:
            with self.subTest(text=text):
                self.write_csv(text)
                with self.assertRaises(Exception):
                    load_expenses(self.path)

    def test_load_expenses_does_not_return_partial_results_after_invalid_row(self):
        self.write_csv(
            "date,category,amount\n"
            "2024-01-01,Food,1\n"
            "not-a-date,Food,2\n"
        )
        with self.assertRaises(Exception):
            load_expenses(self.path)


class MonthlyTotalsTests(unittest.TestCase):
    def test_monthly_totals_groups_by_month_and_category_with_exact_sums(self):
        expenses = [
            Expense(date(2024, 2, 1), "Food", Decimal("12345.67")),
            Expense(date(2024, 2, 2), "Food", Decimal("0.89")),
            Expense(date(2024, 2, 3), "Travel", Decimal("-2.50")),
            Expense(date(2024, 3, 1), "Food", Decimal("1.00")),
        ]
        with localcontext() as context:
            context.prec = 2
            totals = monthly_totals(expenses)
        self.assertEqual(totals, {
            "2024-02": {"Food": Decimal("12346.56"), "Travel": Decimal("-2.50")},
            "2024-03": {"Food": Decimal("1.00")},
        })

    def test_monthly_totals_empty_input_returns_empty_dictionary(self):
        self.assertEqual(monthly_totals([]), {})


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "expenses.csv"

    def write_csv(self, text):
        self.path.write_text(text, encoding="utf-8")
        return self.path

    def run_main(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_main_prints_sorted_months_and_categories_with_fixed_point_totals(self):
        path = self.write_csv(
            "date,category,amount\n"
            "2024-03-01,Zebra,2.00\n"
            "2024-02-01,Food,10.20\n"
            "2024-02-02,Food,2\n"
            "2024-02-03,Books,1.5\n"
        )
        code, stdout, stderr = self.run_main([str(path)])
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "2024-02\n  Books: 1.5\n  Food: 12.20\n2024-03\n  Zebra: 2.00\n")
        self.assertEqual(stderr, "")

    def test_main_empty_report_is_exact(self):
        path = self.write_csv("date,category,amount\n")
        code, stdout, _ = self.run_main([str(path)])
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "No expenses.\n")

    def test_main_invalid_argument_count_returns_two_without_report(self):
        for argv in ([], ["one.csv", "two.csv"]):
            with self.subTest(argv=argv):
                code, stdout, stderr = self.run_main(argv)
                self.assertEqual(code, 2)
                self.assertEqual(stdout, "")
                self.assertTrue(stderr.strip())

    def test_main_file_or_csv_errors_return_one_without_partial_report(self):
        invalid_csv = self.write_csv(
            "date,category,amount\n"
            "2024-01-01,Food,1\n"
            "invalid,Food,2\n"
        )
        for path in (self.path.parent / "missing.csv", invalid_csv):
            with self.subTest(path=path):
                code, stdout, stderr = self.run_main([str(path)])
                self.assertEqual(code, 1)
                self.assertEqual(stdout, "")
                self.assertTrue(stderr.strip())

    def test_report_script_runs_with_csv_path_argument(self):
        path = self.write_csv("date,category,amount\n2024-01-01,Food,3.25\n")
        script = Path(__file__).resolve().parents[1] / "report.py"
        result = subprocess.run(
            [sys.executable, os.fspath(script), os.fspath(path)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "2024-01\n  Food: 3.25\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
