import contextlib
import datetime
import decimal
import io
import pathlib
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace

import expenses
import report
import summary


class LoadExpensesTests(unittest.TestCase):
    def write_csv(self, content):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        path = pathlib.Path(temp_dir.name) / "expenses.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_loads_expenses_with_reordered_headers_extra_columns_bom_and_exact_values(self):
        path = self.write_csv(
            "\ufeffamount,extra,category,date\n"
            "9007199254740993.123456789,ignored,  Food  ,2024-03-02\n"
        )
        loaded = expenses.load_expenses(path)
        self.assertEqual(len(loaded), 1)
        item = loaded[0]
        self.assertEqual(item.date, datetime.date(2024, 3, 2))
        self.assertIsInstance(item.date, datetime.date)
        self.assertEqual(item.category, "  Food  ")
        self.assertIsInstance(item.category, str)
        self.assertEqual(item.amount, decimal.Decimal("9007199254740993.123456789"))
        self.assertIsInstance(item.amount, decimal.Decimal)

    def test_skips_completely_blank_data_rows(self):
        path = self.write_csv(
            "date,category,amount\n"
            "2024-01-01,Food,1.25\n"
            "\n"
            "2024-01-02,Travel,2.50\n"
        )
        loaded = expenses.load_expenses(path)
        self.assertEqual(len(loaded), 2)
        self.assertEqual([item.category for item in loaded], ["Food", "Travel"])

    def test_rejects_duplicate_or_missing_required_headers(self):
        for content in (
            "date,date,category,amount\n2024-01-01,2024-01-01,Food,1\n",
            "date,category\n2024-01-01,Food\n",
        ):
            with self.subTest(content=content):
                path = self.write_csv(content)
                with self.assertRaises(Exception):
                    expenses.load_expenses(path)

    def test_rejects_invalid_dates_missing_values_and_invalid_amounts(self):
        rows = (
            "not-a-date,Food,1\n",
            "2024-01-01,,1\n",
            "2024-01-01,Food,\n",
            "2024-01-01,Food,not-a-number\n",
        )
        for row in rows:
            with self.subTest(row=row):
                path = self.write_csv("date,category,amount\n" + row)
                with self.assertRaises(Exception):
                    expenses.load_expenses(path)

    def test_rejects_non_finite_amounts(self):
        for amount in ("NaN", "Infinity", "-Infinity"):
            with self.subTest(amount=amount):
                path = self.write_csv(
                    "date,category,amount\n2024-01-01,Food," + amount + "\n"
                )
                with self.assertRaises(Exception):
                    expenses.load_expenses(path)

    def test_rejects_malformed_csv(self):
        path = self.write_csv(
            'date,category,amount\n2024-01-01,"unterminated,1.00\n'
        )
        with self.assertRaises(Exception):
            expenses.load_expenses(path)


class MonthlyTotalsTests(unittest.TestCase):
    def test_aggregates_by_month_and_category_using_decimal_totals(self):
        records = [
            SimpleNamespace(date=datetime.date(2024, 1, 4), category="Food", amount=decimal.Decimal("1.20")),
            SimpleNamespace(date=datetime.date(2024, 1, 9), category="Food", amount=decimal.Decimal("2.30")),
            SimpleNamespace(date=datetime.date(2024, 1, 9), category="Travel", amount=decimal.Decimal("4")),
            SimpleNamespace(date=datetime.date(2024, 2, 1), category="Food", amount=decimal.Decimal("5")),
        ]
        self.assertEqual(
            summary.monthly_totals(records),
            {
                "2024-01": {"Food": decimal.Decimal("3.50"), "Travel": decimal.Decimal("4")},
                "2024-02": {"Food": decimal.Decimal("5")},
            },
        )

    def test_empty_input_returns_empty_dict(self):
        self.assertEqual(summary.monthly_totals([]), {})


class ReportTests(unittest.TestCase):
    def write_csv(self, content):
        temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(temp_dir.cleanup)
        path = pathlib.Path(temp_dir.name) / "expenses.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_main_prints_sorted_report_with_decimal_rendering_and_final_newline(self):
        path = self.write_csv(
            "date,category,amount\n"
            "2024-02-01,alpha,3.0\n"
            "2024-01-01,zeta,2\n"
            "2024-01-02,alpha,1.20\n"
        )
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = report.main([str(path)])
        self.assertEqual(code, 0)
        self.assertEqual(
            stdout.getvalue(),
            "2024-01\n  alpha: 1.20\n  zeta: 2\n"
            "2024-02\n  alpha: 3.0\n",
        )
        self.assertEqual(stderr.getvalue(), "")

    def test_main_writes_nothing_for_empty_input(self):
        path = self.write_csv("date,category,amount\n")
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            code = report.main([str(path)])
        self.assertEqual(code, 0)
        self.assertEqual(stdout.getvalue(), "")

    def test_main_returns_nonzero_and_writes_error_for_invalid_arguments_or_input(self):
        for argv in ([], ["one.csv", "two.csv"]):
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = report.main(argv)
            self.assertNotEqual(code, 0)
            self.assertNotEqual(stderr.getvalue(), "")

        missing_path = pathlib.Path(tempfile.gettempdir()) / "expense-summarizer-missing-input.csv"
        if missing_path.exists():
            missing_path.unlink()
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = report.main([str(missing_path)])
        self.assertNotEqual(code, 0)
        self.assertNotEqual(stderr.getvalue(), "")

    def test_script_invocation_uses_documented_command_line_form(self):
        path = self.write_csv(
            "date,category,amount\n2024-01-01,Food,1.25\n"
        )
        project_root = pathlib.Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, str(project_root / "report.py"), str(path)],
            cwd=str(project_root),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "2024-01\n  Food: 1.25\n")


if __name__ == "__main__":
    unittest.main()
