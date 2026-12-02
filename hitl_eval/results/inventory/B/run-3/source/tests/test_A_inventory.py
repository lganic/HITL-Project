import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from inventory import Inventory
from inventory_cli import main


class InventoryAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def test_loads_existing_valid_inventory(self):
        self.path.write_text('{"SKU-1": 4}', encoding="utf-8")
        inventory = Inventory(self.path)
        self.assertEqual(inventory.quantity("SKU-1"), 4)

    def test_missing_file_creates_empty_inventory(self):
        inventory = Inventory(self.path)
        self.assertEqual(inventory.quantity("absent"), 0)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "{}\n")

    def test_rejects_malformed_json_without_replacing_file(self):
        original = "{not json"
        self.path.write_text(original, encoding="utf-8")
        with self.assertRaises(Exception):
            Inventory(self.path)
        self.assertEqual(self.path.read_text(encoding="utf-8"), original)

    def test_rejects_invalid_inventory_contents_without_replacing_file(self):
        original = '{"SKU-1": true}'
        self.path.write_text(original, encoding="utf-8")
        with self.assertRaises(Exception):
            Inventory(self.path)
        self.assertEqual(self.path.read_text(encoding="utf-8"), original)

    def test_mutations_persist_and_retain_zero_entries(self):
        inventory = Inventory(self.path)
        self.assertEqual(inventory.add("SKU-1", 3), 3)
        self.assertEqual(inventory.remove("SKU-1", 3), 0)
        reloaded = Inventory(self.path)
        self.assertEqual(reloaded.quantity("SKU-1"), 0)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {"SKU-1": 0})
        self.assertEqual(
            self.path.read_text(encoding="utf-8"),
            '{\n  "SKU-1": 0\n}\n',
        )

    def test_add_remove_and_quantity_semantics(self):
        inventory = Inventory(self.path)
        self.assertEqual(inventory.quantity("new"), 0)
        self.assertEqual(inventory.add("new", 2), 2)
        self.assertEqual(inventory.add("new", 3), 5)
        self.assertEqual(inventory.remove("new", 2), 3)
        self.assertEqual(inventory.quantity("new"), 3)

    def test_invalid_api_arguments_raise_value_error_without_mutation(self):
        inventory = Inventory(self.path)
        for sku, qty in [("", 1), ("SKU", 0), ("SKU", -1), ("SKU", True)]:
            with self.subTest(sku=sku, qty=qty):
                with self.assertRaises(ValueError):
                    inventory.add(sku, qty)
        with self.assertRaises(ValueError):
            inventory.remove("SKU", True)
        with self.assertRaises(ValueError):
            inventory.quantity("")
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {})

    def test_insufficient_stock_raises_without_mutating(self):
        inventory = Inventory(self.path)
        inventory.add("SKU", 2)
        with self.assertRaises(ValueError):
            inventory.remove("SKU", 3)
        self.assertEqual(inventory.quantity("SKU"), 2)
        self.assertEqual(Inventory(self.path).quantity("SKU"), 2)

    def test_low_stock_includes_zero_and_does_not_mutate(self):
        inventory = Inventory(self.path)
        inventory.add("zero", 1)
        inventory.remove("zero", 1)
        inventory.add("low", 2)
        inventory.add("high", 5)
        before = self.path.read_text(encoding="utf-8")
        self.assertEqual(inventory.low_stock(2), {"zero": 0, "low": 2})
        self.assertEqual(self.path.read_text(encoding="utf-8"), before)

    def test_low_stock_rejects_invalid_thresholds(self):
        inventory = Inventory(self.path)
        for threshold in (-1, True, 1.5):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    inventory.low_stock(threshold)


class InventoryCliAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def invoke(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = main(argv)
        return result, stdout.getvalue(), stderr.getvalue()

    def test_add_and_remove_succeed_without_output(self):
        self.assertEqual(self.invoke(["--file", str(self.path), "add", "SKU", "3"]), (0, "", ""))
        self.assertEqual(self.invoke(["--file", str(self.path), "remove", "SKU", "1"]), (0, "", ""))
        self.assertEqual(Inventory(self.path).quantity("SKU"), 2)

    def test_show_prints_complete_canonical_json(self):
        self.path.write_text(json.dumps({"B": 3, "A": 0}), encoding="utf-8")
        result, stdout, stderr = self.invoke(["--file", str(self.path), "show"])
        self.assertEqual(result, 0)
        self.assertEqual(stderr, "")
        self.assertEqual(stdout, '{\n  "A": 0,\n  "B": 3\n}\n')

    def test_invalid_arguments_return_nonzero_and_write_to_stderr(self):
        for argv in [
            ["add", "SKU", "1"],
            ["--file", str(self.path), "add", "SKU", "0"],
            ["--file", str(self.path), "unknown"],
        ]:
            with self.subTest(argv=argv):
                result, _stdout, stderr = self.invoke(argv)
                self.assertNotEqual(result, 0)
                self.assertTrue(stderr)

    def test_file_errors_return_nonzero_and_write_to_stderr(self):
        missing_parent_path = Path(self.temp_dir.name) / "missing" / "stock.json"
        result, _stdout, stderr = self.invoke(
            ["--file", str(missing_parent_path), "show"]
        )
        self.assertNotEqual(result, 0)
        self.assertTrue(stderr)


if __name__ == "__main__":
    unittest.main()
