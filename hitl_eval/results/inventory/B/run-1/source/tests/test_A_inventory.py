import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from inventory import Inventory
from inventory_cli import main


class InventoryTests(unittest.TestCase):
    def test_missing_file_starts_empty_and_mutations_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            inventory = Inventory(path)
            self.assertEqual(inventory.quantity("missing"), 0)

            self.assertIsNone(inventory.add("ABC-1", 5))
            self.assertIsNone(inventory.remove("ABC-1", 2))
            self.assertEqual(inventory.quantity("ABC-1"), 3)
            self.assertEqual(Inventory(path).quantity("ABC-1"), 3)

            inventory.remove("ABC-1", 3)
            self.assertEqual(inventory.quantity("ABC-1"), 0)
            self.assertEqual(json.loads(path.read_text(encoding="utf-8")), {"ABC-1": 0})

    def test_invalid_stored_json_and_entries_raise_valueerror_without_overwriting(self):
        invalid_documents = [
            "{",
            "[]",
            "null",
            '{"": 1}',
            '{"A": -1}',
            '{"A": true}',
            '{"A": 1.5}',
            '{"A": "1"}',
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            for document in invalid_documents:
                with self.subTest(document=document):
                    path.write_text(document, encoding="utf-8")
                    original = path.read_bytes()
                    with self.assertRaises(ValueError):
                        Inventory(path)
                    self.assertEqual(path.read_bytes(), original)

    def test_filesystem_failures_propagate_as_oserror(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(OSError):
                Inventory(Path(directory))

    def test_stock_rules_and_low_stock_result(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            inventory.add("B", 4)
            inventory.add("A", 2)
            inventory.add("Case", 1)

            self.assertEqual(inventory.quantity("A"), 2)
            self.assertEqual(inventory.quantity("absent"), 0)
            self.assertEqual(inventory.low_stock(2), {"A": 2, "Case": 1})
            result = inventory.low_stock(4)
            result["B"] = 99
            self.assertEqual(inventory.quantity("B"), 4)

            before = Path(directory, "stock.json").read_bytes()
            with self.assertRaises(ValueError):
                inventory.remove("B", 5)
            self.assertEqual(inventory.quantity("B"), 4)
            self.assertEqual(Path(directory, "stock.json").read_bytes(), before)

    def test_api_rejects_invalid_skus_quantities_and_thresholds(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            for sku in ("", 1, None):
                with self.subTest(sku=sku):
                    with self.assertRaises(ValueError):
                        inventory.add(sku, 1)
                    with self.assertRaises(ValueError):
                        inventory.remove(sku, 1)
                    with self.assertRaises(ValueError):
                        inventory.quantity(sku)

            for quantity in (True, 1.0, "1", 0, -1):
                with self.subTest(quantity=quantity):
                    with self.assertRaises(ValueError):
                        inventory.add("A", quantity)
                    with self.assertRaises(ValueError):
                        inventory.remove("A", quantity)

            for threshold in (True, 1.0, "1", -1):
                with self.subTest(threshold=threshold):
                    with self.assertRaises(ValueError):
                        inventory.low_stock(threshold)


class InventoryCliTests(unittest.TestCase):
    def invoke(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(argv)
        return status, stdout.getvalue(), stderr.getvalue()

    def test_successful_commands_and_sorted_show_output(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            status, stdout, stderr = self.invoke(["--file", path, "add", "B", "2"])
            self.assertEqual(status, 0)
            self.assertEqual(stdout, "")
            self.assertEqual(stderr, "")

            status, stdout, stderr = self.invoke(["--file", path, "add", "A", "3"])
            self.assertEqual(status, 0)
            self.assertEqual(stdout, "")
            self.assertEqual(stderr, "")

            status, stdout, stderr = self.invoke(["--file", path, "remove", "B", "1"])
            self.assertEqual(status, 0)
            self.assertEqual(stdout, "")
            self.assertEqual(stderr, "")

            status, stdout, stderr = self.invoke(["--file", path, "show"])
            self.assertEqual(status, 0)
            self.assertEqual(stdout, "A: 3\nB: 1\n")
            self.assertEqual(stderr, "")

            empty_path = str(Path(directory) / "empty.json")
            status, stdout, stderr = self.invoke(["--file", empty_path, "show"])
            self.assertEqual(status, 0)
            self.assertEqual(stdout, "")
            self.assertEqual(stderr, "")

    def test_invalid_cli_arguments_return_two_and_report_one_error_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            invalid_argvs = [
                [],
                ["--file", path],
                ["--file", path, "unknown"],
                ["--file", path, "show", "extra"],
                ["--file", path, "add", "A"],
                ["--file", path, "add", "A", "0"],
                ["--file", path, "add", "A", "+1"],
                ["--file", path, "add", "A", "-1"],
                ["--file", path, "add", "A", "1.0"],
                ["--file", path, "add", "A", "١"],
            ]
            for argv in invalid_argvs:
                with self.subTest(argv=argv):
                    status, stdout, stderr = self.invoke(argv)
                    self.assertEqual(status, 2)
                    self.assertEqual(stdout, "")
                    self.assertEqual(len(stderr.splitlines()), 1)

    def test_inventory_failures_return_one_and_report_one_error_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            status, stdout, stderr = self.invoke(["--file", path, "remove", "absent", "1"])
            self.assertEqual(status, 1)
            self.assertEqual(stdout, "")
            self.assertEqual(len(stderr.splitlines()), 1)

            Path(path).write_text("not json", encoding="utf-8")
            original = Path(path).read_bytes()
            status, stdout, stderr = self.invoke(["--file", path, "show"])
            self.assertEqual(status, 1)
            self.assertEqual(stdout, "")
            self.assertEqual(len(stderr.splitlines()), 1)
            self.assertEqual(Path(path).read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
