import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from report import main

HEADER = "date,category,amount\n"

ROWS = HEADER + "2026-01-05,food,20\n2026-01-06,food,10\n2026-01-07,travel,5\n2026-02-01,food,25\n"

def run_report(argv):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        try:
            code = main(argv)
        except SystemExit as exc:
            code = exc.code
    return code or 0, out.getvalue(), err.getvalue()


class ChangeBudgets(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.csv = os.path.join(self._tmp.name, "e.csv")
        with open(self.csv, "w", encoding="utf-8", newline="") as f:
            f.write(ROWS)

    def tearDown(self):
        self._tmp.cleanup()

    def test_C4_report_budget_lines(self):
        budget = os.path.join(self._tmp.name, "budget.json")
        with open(budget, "w", encoding="utf-8") as f:
            json.dump({"food": 25}, f)
        code, out, _ = run_report([self.csv, "--budget", budget])
        self.assertEqual(code, 0)
        self.assertIn("OVER BUDGET: food 2026-01 30.00/25.00", out.splitlines())
        self.assertEqual(sum("OVER BUDGET" in line for line in out.splitlines()), 1)

    def test_C5_report_unchanged_without_budget(self):
        code, out, _ = run_report([self.csv])
        self.assertEqual(code, 0)
        self.assertNotIn("OVER BUDGET", out)
        self.assertIn("  total: 35.00", out.splitlines())


if __name__ == "__main__":
    unittest.main()
