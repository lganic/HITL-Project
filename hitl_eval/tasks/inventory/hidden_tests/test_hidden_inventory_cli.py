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


class HiddenInventory(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "stock.json")

    def tearDown(self):
        self._tmp.cleanup()

    def inv(self):
        return Inventory(self.path)

    def cli(self, *args):
        return run_cli(["--file", self.path, *args])

    def test_I7_cli_add_persists(self):
        code, _, _ = self.cli("add", "abc", "3")
        self.assertEqual(code, 0)
        self.assertEqual(Inventory(self.path).quantity("ABC"), 3)

    def test_I7_cli_show(self):
        self.cli("add", "B", "2")
        self.cli("add", "A", "5")
        code, out, _ = self.cli("show")
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), ["A 5", "B 2"])

    def test_I7_cli_show_empty(self):
        code, out, _ = self.cli("show")
        self.assertEqual(code, 0)
        self.assertEqual(out.strip(), "")

    def test_I8_cli_bad_quantity(self):
        code, _, err = self.cli("add", "ABC", "zero")
        self.assertNotEqual(code, 0)
        self.assertTrue(err.strip())
        self.assertNotIn("Traceback", err)
        self.assertEqual(Inventory(self.path).quantity("ABC"), 0)

    def test_I8_cli_over_remove(self):
        self.cli("add", "ABC", "1")
        code, _, err = self.cli("remove", "ABC", "5")
        self.assertNotEqual(code, 0)
        self.assertTrue(err.strip())
        self.assertNotIn("Traceback", err)
        self.assertEqual(Inventory(self.path).quantity("ABC"), 1)

    def test_I8_cli_unknown_sku(self):
        code, _, err = self.cli("remove", "NOPE", "1")
        self.assertNotEqual(code, 0)
        self.assertNotIn("Traceback", err)


if __name__ == "__main__":
    unittest.main()
