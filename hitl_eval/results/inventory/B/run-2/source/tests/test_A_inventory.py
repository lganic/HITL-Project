import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from inventory import Inventory
from inventory_cli import main
from inventory_storage import JsonInventoryStorage


class InventoryTests(unittest.TestCase):
    def test_missing_file_and_persistence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            inventory = Inventory(path)
            self.assertEqual(inventory.quantity("ABC-1"), 0)
            inventory.add("ABC-1", 5)
            self.assertEqual(Inventory(path).quantity("ABC-1"), 5)

    def test_add_remove_and_zero_quantity_removal(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            inventory.add("ABC-1", 5)
            inventory.add("ABC-1", 2)
            self.assertEqual(inventory.quantity("ABC-1"), 7)
            inventory.remove("ABC-1", 7)
            self.assertEqual(inventory.quantity("ABC-1"), 0)
            self.assertEqual(json.loads((Path(directory) / "stock.json").read_text()), {})

    def test_invalid_add_and_remove_arguments_raise_value_error(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            for sku, qty in [("", 1), (None, 1), ("A", 0), ("A", -1), ("A", True), ("A", 1.5)]:
                with self.subTest(sku=sku, qty=qty):
                    with self.assertRaises(ValueError):
                        inventory.add(sku, qty)
                    with self.assertRaises(ValueError):
                        inventory.remove(sku, qty)

    def test_insufficient_removal_fails_without_changing_stock(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            inventory.add("ABC-1", 2)
            with self.assertRaises(ValueError):
                inventory.remove("ABC-1", 3)
            self.assertEqual(inventory.quantity("ABC-1"), 2)

    def test_low_stock_includes_threshold_and_negative_returns_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            inventory.add("A", 2)
            inventory.add("B", 3)
            inventory.add("C", 4)
            self.assertEqual(inventory.low_stock(3), {"A": 2, "B": 3})
            self.assertEqual(inventory.low_stock(-1), {})

    def test_invalid_low_stock_threshold_raises_value_error(self):
        with tempfile.TemporaryDirectory() as directory:
            inventory = Inventory(Path(directory) / "stock.json")
            for threshold in (True, 1.5, "2"):
                with self.subTest(threshold=threshold):
                    with self.assertRaises(ValueError):
                        inventory.low_stock(threshold)

    def test_invalid_json_and_data_are_rejected_without_overwrite(self):
        invalid_contents = ["{", "[]", '{"": 1}', '{"A": -1}', '{"A": true}', '{"A": 1.5}']
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            for contents in invalid_contents:
                with self.subTest(contents=contents):
                    path.write_text(contents, encoding="utf-8")
                    with self.assertRaises(Exception):
                        Inventory(path).quantity("A")
                    self.assertEqual(path.read_text(encoding="utf-8"), contents)


class StorageTests(unittest.TestCase):
    def test_load_missing_file_and_save_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            storage = JsonInventoryStorage(path)
            self.assertEqual(storage.load(), {})
            storage.save({"Z": 2, "A": 1})
            self.assertEqual(storage.load(), {"A": 1, "Z": 2})
            self.assertEqual(path.read_text(encoding="utf-8"), '{\n  "A": 1,\n  "Z": 2\n}\n')


class InventoryCliTests(unittest.TestCase):
    def invoke(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_mutations_are_silent_and_show_is_sorted(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            self.assertEqual(self.invoke(["--file", path, "add", "Z", "2"]), (0, "", ""))
            self.assertEqual(self.invoke(["--file", path, "add", "A", "1"]), (0, "", ""))
            self.assertEqual(self.invoke(["--file", path, "show"]), (0, "A 1\nZ 2\n", ""))
            self.assertEqual(self.invoke(["--file", path, "remove", "Z", "2"]), (0, "", ""))
            self.assertEqual(self.invoke(["--file", path, "show"]), (0, "A 1\n", ""))

    def test_empty_show_has_no_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            self.assertEqual(self.invoke(["--file", path, "show"]), (0, "", ""))

    def test_invalid_arguments_and_quantities_return_two_with_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            path = str(Path(directory) / "stock.json")
            invalid = [
                [], ["add", "A", "1"], ["--file", path, "show", "extra"],
                ["--file", path, "unknown"], ["--file", path, "add", "A"],
                ["--file", path, "add", "A", "0"], ["--file", path, "add", "A", "-1"],
                ["--file", path, "add", "A", "+1"], ["--file", path, "add", "A", "١"],
                ["--file", path, "remove", "A", "1"],
            ]
            for argv in invalid:
                with self.subTest(argv=argv):
                    code, _, stderr = self.invoke(argv)
                    self.assertEqual(code, 2)
                    self.assertTrue(stderr)

    def test_invalid_inventory_data_returns_two_with_stderr(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "stock.json"
            path.write_text("not json", encoding="utf-8")
            code, _, stderr = self.invoke(["--file", str(path), "show"])
            self.assertEqual(code, 2)
            self.assertTrue(stderr)


if __name__ == "__main__":
    unittest.main()
