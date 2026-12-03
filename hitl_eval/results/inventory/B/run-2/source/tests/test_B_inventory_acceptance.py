import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from inventory import Inventory
from inventory_cli import main
from inventory_storage import JsonInventoryStorage


class InventoryStorageAcceptanceTests(unittest.TestCase):
    def test_missing_file_is_empty_and_changes_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            inventory = Inventory(path)
            self.assertEqual(inventory.quantity("MISSING"), 0)
            inventory.add("SKU-1", 4)
            self.assertEqual(Inventory(path).quantity("SKU-1"), 4)

    def test_invalid_data_is_rejected_without_overwriting_file(self):
        invalid_contents = (
            b"{invalid json",
            b"[]",
            b'{"": 1}',
            b'{"SKU": -1}',
            b'{"SKU": true}',
            b'{"SKU": 1.5}',
            b'{"SKU": "1"}',
        )
        for contents in invalid_contents:
            with self.subTest(contents=contents), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "stock.json"
                path.write_bytes(contents)
                with self.assertRaises(Exception):
                    Inventory(path).quantity("SKU")
                self.assertEqual(path.read_bytes(), contents)

    def test_storage_save_writes_sorted_json_with_trailing_newline(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            JsonInventoryStorage(path).save({"Z": 2, "A": 1})
            self.assertEqual(
                path.read_text(encoding="utf-8"),
                '{\n  "A": 1,\n  "Z": 2\n}\n',
            )
            self.assertEqual(JsonInventoryStorage(path).load(), {"A": 1, "Z": 2})


class InventoryLibraryAcceptanceTests(unittest.TestCase):
    def test_add_remove_persist_and_delete_zero_quantity_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            inventory = Inventory(path)
            inventory.add("SKU-1", 5)
            inventory.add("SKU-1", 2)
            self.assertEqual(inventory.quantity("SKU-1"), 7)
            inventory.remove("SKU-1", 7)
            self.assertEqual(Inventory(path).quantity("SKU-1"), 0)
            self.assertNotIn("SKU-1", json.loads(path.read_text(encoding="utf-8")))

    def test_add_and_remove_reject_invalid_arguments_without_changing_stock(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            inventory = Inventory(path)
            inventory.add("SKU", 3)
            invalid_arguments = (
                ("", 1),
                (None, 1),
                ("SKU", 0),
                ("SKU", -1),
                ("SKU", True),
                ("SKU", 1.5),
            )
            for method in (inventory.add, inventory.remove):
                for sku, qty in invalid_arguments:
                    with self.subTest(method=method.__name__, sku=sku, qty=qty):
                        with self.assertRaises(ValueError):
                            method(sku, qty)
                        self.assertEqual(inventory.quantity("SKU"), 3)

    def test_insufficient_removal_fails_without_changing_stock(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            inventory.add("SKU", 2)
            with self.assertRaises(ValueError):
                inventory.remove("SKU", 3)
            self.assertEqual(inventory.quantity("SKU"), 2)

    def test_low_stock_includes_equal_threshold_and_negative_returns_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            inventory.add("LOW", 2)
            inventory.add("EQUAL", 3)
            inventory.add("HIGH", 4)
            self.assertEqual(inventory.low_stock(3), {"LOW": 2, "EQUAL": 3})
            self.assertEqual(inventory.low_stock(-1), {})
            with self.assertRaises(ValueError):
                inventory.low_stock(True)


class InventoryCliAcceptanceTests(unittest.TestCase):
    def invoke(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main(argv)
        return result, stdout.getvalue(), stderr.getvalue()

    def test_add_remove_are_silent_and_show_is_sorted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            for argv in (
                ["--file", path, "add", "Z-2", "2"],
                ["--file", path, "add", "A-1", "3"],
                ["--file", path, "remove", "Z-2", "1"],
            ):
                result, stdout, stderr = self.invoke(argv)
                self.assertEqual(result, 0)
                self.assertEqual(stdout, "")
                self.assertEqual(stderr, "")
            result, stdout, stderr = self.invoke(["--file", path, "show"])
            self.assertEqual(result, 0)
            self.assertEqual(stdout.splitlines(), ["A-1 3", "Z-2 1"])
            self.assertEqual(stderr, "")

    def test_show_of_empty_inventory_prints_no_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            result, stdout, _ = self.invoke(
                ["--file", str(Path(directory) / "stock.json"), "show"]
            )
            self.assertEqual(result, 0)
            self.assertEqual(stdout, "")

    def test_invalid_cli_forms_and_quantities_return_two_with_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            invalid_commands = (
                [],
                ["--file", path],
                ["show", "--file", path],
                ["--file", path, "show", "extra"],
                ["--file", path, "add", "SKU", "0"],
                ["--file", path, "add", "SKU", "-1"],
                ["--file", path, "add", "SKU", "١"],
            )
            for argv in invalid_commands:
                with self.subTest(argv=argv):
                    result, _, stderr = self.invoke(argv)
                    self.assertEqual(result, 2)
                    self.assertTrue(stderr)

    def test_cli_operation_failure_reports_error_and_preserves_stock(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            Inventory(path).add("SKU", 2)
            original = path.read_bytes()
            result, _, stderr = self.invoke(["--file", str(path), "remove", "SKU", "3"])
            self.assertEqual(result, 2)
            self.assertTrue(stderr)
            self.assertEqual(path.read_bytes(), original)

    def test_cli_rejects_invalid_inventory_data_without_overwriting_it(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            path.write_text('{"SKU": true}', encoding="utf-8")
            original = path.read_bytes()
            result, _, stderr = self.invoke(["--file", str(path), "show"])
            self.assertEqual(result, 2)
            self.assertTrue(stderr)
            self.assertEqual(path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
