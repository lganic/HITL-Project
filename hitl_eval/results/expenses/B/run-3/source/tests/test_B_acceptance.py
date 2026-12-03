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


class ExpenseLoaderTests(unittest.TestCase):
    def load_text(self, text):
        handle = tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", newline="", delete=False)
        try:
            handle.write(text)
            handle.close()
            return expenses.load_expenses(handle.name)
        finally:
            pathlib.Path(handle.name).unlink(missing_ok=True)

    def test_loads_reordered_headers_extra_columns_bom_and_skips_blank_rows(self):
        records = self.load_text(
            "\ufeffcategory,amount,note,date\n"
            "  Food ,1.2300,ignored,2024-02-03\n"
            "\n"
        )
        self.assertEqual(len(records), 1)
        expense = records[0]
        self.assertIs(type(expense.date), datetime.date)
        self.assertEqual(expense.date, datetime.date(2024, 2, 3))
        self.assertIs(type(expense.category), str)
        self.assertEqual(expense.category, "  Food ")
        self.assertIs(type(expense.amount), decimal.Decimal)
        self.assertEqual(expense.amount, decimal.Decimal("1.2300"))

    def test_rejects_missing_duplicate_and_invalid_required_data(self):
        invalid_csvs = [
            "date,category,amount\n2024-01-01,Food\n",
            "date,category,amount\nnot-a-date,Food,1\n",
            "date,category,amount\n2024-01-01,,1\n",
            "date,category,amount\n2024-01-01,Food,not-a-number\n",
            "date,category,amount\n2024-01-01,Food,NaN\n",
            "date,category,amount\ndate,category,amount\n2024-01-01,Food,1\n",
            "date,category\n2024-01-01,Food\n",
        ]
        for text in invalid_csvs:
            with self.subTest(csv=text):
                with self.assertRaises(Exception) as caught:
                    self.load_text(text)
                self.assertTrue(str(caught.exception).strip())


class MonthlyTotalsTests(unittest.TestCase):
    def test_groups_by_month_and_category_and_returns_decimal_sums(self):
        records = [
            SimpleNamespace(date=datetime.date(2024, 2, 1), category="B", amount=decimal.Decimal("2.10")),
            SimpleNamespace(date=datetime.date(2024, 1, 1), category="A", amount=decimal.Decimal("3")),
            SimpleNamespace(date=datetime.date(2024, 2, 2), category="B", amount=decimal.Decimal("0.20")),
            SimpleNamespace(date=datetime.date(2024, 2, 2), category="A", amount=decimal.Decimal("4")),
        ]
        totals = summary.monthly_totals(records)
        self.assertEqual(totals, {
            "2024-01": {"A": decimal.Decimal("3")},
            "2024-02": {"B": decimal.Decimal("2.30"), "A": decimal.Decimal("4")},
        })
        self.assertEqual(summary.monthly_totals([]), {})


class ReportTests(unittest.TestCase):
    def write_csv(self, directory, text):
        path = pathlib.Path(directory) / "expenses.csv"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_main_sorts_and_formats_report_and_returns_zero(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_csv(
                directory,
                "date,category,amount\n"
                "2024-02-01,Zeta,2.50\n"
                "2024-01-01,Beta,3\n"
                "2024-02-02,Alpha,1.20\n"
                "2024-02-03,Zeta,0.5\n",
            )
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = report.main([path])
        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "2024-01\n  Beta: 3\n2024-02\n  Alpha: 1.20\n  Zeta: 3.00\n")
        self.assertEqual(stderr.getvalue(), "")

    def test_empty_input_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_csv(directory, "date,category,amount\n")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = report.main([path])
        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "")
        self.assertEqual(stderr.getvalue(), "")

    def test_invalid_arguments_and_input_error_return_nonzero_with_stderr(self):
        for argv in ([], ["one", "two"]):
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                result = report.main(argv)
            self.assertNotEqual(result, 0)
            self.assertTrue(stderr.getvalue().strip())

        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = report.main(["/path/that/does/not/exist/expense.csv"])
        self.assertNotEqual(result, 0)
        self.assertTrue(stderr.getvalue().strip())

    def test_python_script_cli_returns_success_and_prints_report(self):
        script = pathlib.Path(report.__file__).resolve()
        with tempfile.TemporaryDirectory() as directory:
            path = self.write_csv(directory, "date,category,amount\n2024-03-01,Food,1.5\n")
            completed = subprocess.run(
                [sys.executable, str(script), path],
                cwd=str(script.parent),
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, "2024-03\n  Food: 1.5\n")


if __name__ == "__main__":
    unittest.main()
