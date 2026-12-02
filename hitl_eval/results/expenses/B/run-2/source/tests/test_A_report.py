import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO

from report import main


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.csv_path = Path(self.temp_dir.name) / "expenses.csv"

    def write_csv(self, content):
        self.csv_path.write_text(content, encoding="utf-8")
        return self.csv_path

    def test_main_prints_totals_in_ascending_month_and_category_order(self):
        path = self.write_csv(
            "date,category,amount\n"
            "2024-02-01,Zed,2.00\n"
            "2024-01-03,Zed,1.50\n"
            "2024-01-02,Alpha,3.25\n"
        )
        stdout = StringIO()
        with redirect_stdout(stdout):
            result = main([str(path)])

        self.assertEqual(result, 0)
        self.assertEqual(
            stdout.getvalue(),
            "2024-01, Alpha, 3.25\n"
            "2024-01, Zed, 1.50\n"
            "2024-02, Zed, 2.00\n",
        )

    def test_main_prints_nothing_for_csv_without_data_rows(self):
        path = self.write_csv("date,category,amount\n")
        stdout = StringIO()
        with redirect_stdout(stdout):
            result = main([str(path)])

        self.assertEqual(result, 0)
        self.assertEqual(stdout.getvalue(), "")

    def test_main_reports_invalid_argument_count_to_stderr(self):
        stderr = StringIO()
        with redirect_stderr(stderr):
            result = main([])

        self.assertEqual(result, 2)
        self.assertEqual(stderr.getvalue(), "error: expected one CSV path\n")

    def test_main_reports_input_errors_without_traceback(self):
        stderr = StringIO()
        with redirect_stderr(stderr):
            result = main([str(Path(self.temp_dir.name) / "missing.csv")])

        self.assertEqual(result, 1)
        self.assertTrue(stderr.getvalue().startswith("error: "))
        self.assertNotIn("Traceback", stderr.getvalue())

    def test_report_script_runs_with_csv_path_and_returns_process_code(self):
        path = self.write_csv("date,category,amount\n2024-03-01,Food,1.25\n")
        report_script = Path(__file__).resolve().parents[1] / "report.py"

        completed = subprocess.run(
            [sys.executable, str(report_script), str(path)],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 0)
        self.assertEqual(completed.stdout, "2024-03, Food, 1.25\n")

    def test_report_script_returns_two_for_invalid_argument_count(self):
        report_script = Path(__file__).resolve().parents[1] / "report.py"

        completed = subprocess.run(
            [sys.executable, str(report_script)],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(completed.returncode, 2)
        self.assertEqual(completed.stderr, "error: expected one CSV path\n")


if __name__ == "__main__":
    unittest.main()
