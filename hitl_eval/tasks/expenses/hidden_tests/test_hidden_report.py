import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from report import main

HEADER = "date,category,amount\n"

def run_report(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code
    if isinstance(code, str):
        err.write(code)
        code = 1
    return code or 0, out.getvalue(), err.getvalue()


class HiddenExpenses(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.count = 0

    def tearDown(self):
        self._tmp.cleanup()

    def csv(self, text):
        self.count += 1
        path = os.path.join(self._tmp.name, f"e{self.count}.csv")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def load(self, text):
        return load_expenses(self.csv(text))

    def test_I8_report_format(self):
        code, out, _ = run_report([self.csv(HEADER + "2026-01-05,food,12.50\n2026-01-06,travel,7.5\n")])
        self.assertEqual(code, 0)
        lines = out.splitlines()
        self.assertTrue(any("2026-01" in line for line in lines))
        self.assertIn("  food: 12.50", lines)
        self.assertIn("  travel: 7.50", lines)
        self.assertIn("  total: 20.00", lines)

    def test_I8_report_error(self):
        code, _, err = run_report([self.csv(HEADER + "2026-01-01,food,1\n2026-01-02,food,lots\n")])
        self.assertNotEqual(code, 0)
        self.assertIn("line 3", err.lower())
        self.assertNotIn("Traceback", err)

    def test_I8_report_missing_file(self):
        code, _, err = run_report([os.path.join(self._tmp.name, "nope.csv")])
        self.assertNotEqual(code, 0)
        self.assertTrue(err.strip())
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
