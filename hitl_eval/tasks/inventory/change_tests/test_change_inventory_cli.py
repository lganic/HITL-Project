import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

from inventory import Inventory
from inventory_cli import main

def run_cli(argv):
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


class ChangeHistory(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "stock.json")

    def tearDown(self):
        self._tmp.cleanup()

    def test_C4_cli_history(self):
        run_cli(["--file", self.path, "add", "ABC", "5"])
        run_cli(["--file", self.path, "remove", "ABC", "2"])
        code, out, _ = run_cli(["--file", self.path, "history", "abc"])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["add 5", "remove 2"])

    def test_C5_show_unchanged(self):
        run_cli(["--file", self.path, "add", "B", "2"])
        run_cli(["--file", self.path, "add", "A", "5"])
        run_cli(["--file", self.path, "remove", "A", "1"])
        code, out, _ = run_cli(["--file", self.path, "show"])
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["A 4", "B 2"])
        self.assertEqual(Inventory(self.path).low_stock(3), [("B", 2)])


if __name__ == "__main__":
    unittest.main()
