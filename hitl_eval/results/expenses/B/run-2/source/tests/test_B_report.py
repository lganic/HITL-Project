import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import report


ROOT = Path(__file__).resolve().parents[1]


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.path = Path(self.tempdir.name) / "expenses.csv"

    def call_main(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = report.main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_prints_totals_in_month_and_category_order(self):
        self.path.write_text(
            "date,category,amount\n"
            "2024-02-01,z,1.20\n"
            "2024-01-01,b,2\n"
            "2024-01-02,a,-0.50\n"
            "2024-01-03,a,1.00\n",
            encoding="utf-8",
        )

        code, stdout, stderr = self.call_main([str(self.path)])

        self.assertEqual(code, 0)
        self.assertEqual(
            stdout,
            "2024-01, a, 0.50\n"
            "2024-01, b, 2\n"
            "2024-02, z, 1.20\n",
        )
        self.assertEqual(stderr, "")

    def test_empty_csv_prints_nothing_and_succeeds(self):
        self.path.write_text("date,category,amount\n", encoding="utf-8")
        code, stdout, stderr = self.call_main([str(self.path)])
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")

    def test_invalid_argument_count_returns_two_and_reports_error(self):
        for argv in ([], ["one.csv", "two.csv"]):
            with self.subTest(argv=argv):
                code, stdout, stderr = self.call_main(argv)
                self.assertEqual(code, 2)
                self.assertEqual(stdout, "")
                self.assertEqual(stderr, "error: expected one CSV path\n")

    def test_invalid_input_returns_one_without_traceback(self):
        self.path.write_text(
            "date,category,amount\nnot-a-date,Food,1\n", encoding="utf-8"
        )
        code, stdout, stderr = self.call_main([str(self.path)])
        self.assertEqual(code, 1)
        self.assertEqual(stdout, "")
        self.assertTrue(stderr.startswith("error: "))
        self.assertTrue(stderr.endswith("\n"))
        self.assertNotIn("Traceback", stderr)

    def test_script_invocation_exits_with_main_code(self):
        self.path.write_text(
            "date,category,amount\n2024-06-07,Books,4.50\n", encoding="utf-8"
        )
        result = subprocess.run(
            [sys.executable, str(ROOT / "report.py"), str(self.path)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "2024-06, Books, 4.50\n")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
