import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path

from inventory import Inventory
from inventory_cli import main


class InventoryContractTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def test_sku_normalization_zero_retention_and_persistence(self):
        inventory = Inventory(self.path)
        self.assertIsNone(inventory.add("  abc-1  ", 3))
        self.assertIsNone(inventory.remove("ABC-1", 3))
        self.assertEqual(inventory.quantity(" abc-1 "), 0)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {"ABC-1": 0})
        self.assertEqual(Inventory(self.path).quantity("Abc-1"), 0)

    def test_missing_file_is_not_created_until_successful_mutation(self):
        inventory = Inventory(self.path)
        self.assertFalse(self.path.exists())
        self.assertEqual(inventory.quantity("missing"), 0)
        self.assertFalse(self.path.exists())
        inventory.add("new", 1)
        self.assertTrue(self.path.exists())

    def test_constructor_rejects_invalid_json_and_preserves_file(self):
        original = "{not-json"
        self.path.write_text(original, encoding="utf-8")
        with self.assertRaises(ValueError):
            Inventory(self.path)
        self.assertEqual(self.path.read_text(encoding="utf-8"), original)

    def test_constructor_rejects_non_objects_invalid_values_and_collisions(self):
        invalid_documents = [
            "[]",
            '{" ": 0}',
            '{"A": true}',
            '{"A": -1}',
            '{"A": 1.5}',
            '{"a": 1, " A ": 2}',
            '{"A": 1, "A": 2}',
        ]
        for document in invalid_documents:
            with self.subTest(document=document):
                self.path.write_text(document, encoding="utf-8")
                with self.assertRaises(ValueError):
                    Inventory(self.path)
                self.assertEqual(self.path.read_text(encoding="utf-8"), document)

    def test_add_remove_validation_and_failure_preservation(self):
        inventory = Inventory(self.path)
        inventory.add("A", 4)
        before_file = self.path.read_bytes()

        for operation, quantity, exception in (
            (inventory.add, True, TypeError),
            (inventory.add, 1.5, TypeError),
            (inventory.add, 0, ValueError),
            (inventory.remove, -1, ValueError),
            (inventory.remove, 5, ValueError),
        ):
            with self.subTest(operation=operation.__name__, quantity=quantity):
                with self.assertRaises(exception):
                    operation("A", quantity)
                self.assertEqual(inventory.quantity("A"), 4)
                self.assertEqual(self.path.read_bytes(), before_file)

    def test_unknown_sku_raises_key_error(self):
        inventory = Inventory(self.path)
        with self.assertRaises(KeyError):
            inventory.remove("unknown", 1)
        self.assertFalse(self.path.exists())

    def test_quantity_returns_zero_for_absent_normalized_sku(self):
        inventory = Inventory(self.path)
        self.assertEqual(inventory.quantity("  absent "), 0)

    def test_low_stock_is_strictly_below_and_sorted_by_quantity_then_sku(self):
        inventory = Inventory(self.path)
        inventory.add("B", 2)
        inventory.add("A", 1)
        inventory.add("C", 2)
        self.assertEqual(inventory.low_stock(2), [("A", 1)])
        self.assertEqual(inventory.low_stock(3), [("A", 1), ("B", 2), ("C", 2)])
        self.assertEqual(inventory.low_stock(0), [])

    def test_low_stock_validates_threshold(self):
        inventory = Inventory(self.path)
        with self.assertRaises(TypeError):
            inventory.low_stock(True)
        with self.assertRaises(TypeError):
            inventory.low_stock(1.0)
        with self.assertRaises(ValueError):
            inventory.low_stock(-1)


class InventoryCliContractTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def invoke(self, argv):
        stdout = StringIO()
        stderr = StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_cli_add_remove_and_show_includes_zero_entries_sorted_by_sku(self):
        self.assertEqual(self.invoke(["--file", str(self.path), "add", "b", "2"]), (0, "", ""))
        self.assertEqual(self.invoke(["--file", str(self.path), "add", "A", "1"]), (0, "", ""))
        self.assertEqual(self.invoke(["--file", str(self.path), "remove", "B", "2"]), (0, "", ""))
        self.assertEqual(self.invoke(["--file", str(self.path), "show"]), (0, "A 1\nB 0\n", ""))

    def test_cli_errors_are_one_line_and_leave_file_unchanged(self):
        inventory = Inventory(self.path)
        inventory.add("A", 2)
        before = self.path.read_bytes()
        invalid_arguments = [
            ["--file", str(self.path), "show", "extra"],
            ["--file", str(self.path), "add", "A", "1.5"],
            ["--file", str(self.path), "add", "A", "0"],
            ["--file", str(self.path), "remove", "A", "3"],
        ]
        for argv in invalid_arguments:
            with self.subTest(argv=argv):
                code, stdout, stderr = self.invoke(argv)
                self.assertEqual(code, 2)
                self.assertEqual(stdout, "")
                self.assertEqual(len(stderr.splitlines()), 1)
                self.assertTrue(stderr.startswith("error: "))
                self.assertNotIn("Traceback", stderr)
                self.assertEqual(self.path.read_bytes(), before)

    def test_cli_empty_show_prints_nothing(self):
        self.assertEqual(self.invoke(["--file", str(self.path), "show"]), (0, "", ""))
        self.assertFalse(self.path.exists())


if __name__ == "__main__":
    unittest.main()
