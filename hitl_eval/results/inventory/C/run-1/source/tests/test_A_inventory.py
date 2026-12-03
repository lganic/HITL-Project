import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import inventory
import inventory_cli


class InventoryAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def test_missing_file_is_empty_and_read_only_construction_does_not_create_it(self):
        stock = inventory.Inventory(self.path)
        self.assertEqual(stock.quantity("abc"), 0)
        self.assertFalse(self.path.exists())

    def test_skus_are_normalized_and_zero_quantities_are_persisted(self):
        stock = inventory.Inventory(self.path)
        self.assertIsNone(stock.add("  abc-1 ", 3))
        self.assertIsNone(stock.remove("ABC-1", 3))
        self.assertEqual(stock.quantity(" abc-1 "), 0)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {"ABC-1": 0})
        self.assertEqual(inventory.Inventory(self.path).quantity("abc-1"), 0)

    def test_loaded_keys_are_normalized_for_lookup(self):
        self.path.write_text('{" abc-1 ": 4}', encoding="utf-8")
        stock = inventory.Inventory(self.path)
        self.assertEqual(stock.quantity("ABC-1"), 4)

    def test_invalid_inventory_files_raise_value_error_and_are_not_overwritten(self):
        invalid_documents = [
            "{",
            "[]",
            '{"": 1}',
            '{"   ": 1}',
            '{"A": -1}',
            '{"A": 1.5}',
            '{"A": true}',
            '{"A": 1, "A": 2}',
            '{"a": 1, " A ": 2}',
        ]
        for document in invalid_documents:
            with self.subTest(document=document):
                self.path.write_text(document, encoding="utf-8")
                before = self.path.read_bytes()
                with self.assertRaises(ValueError):
                    inventory.Inventory(self.path)
                self.assertEqual(self.path.read_bytes(), before)

    def test_unreadable_inventory_path_raises_value_error(self):
        with self.assertRaises(ValueError):
            inventory.Inventory(Path(self.temp_dir.name))

    def test_mutation_validation_and_failed_removal_leave_state_and_file_unchanged(self):
        stock = inventory.Inventory(self.path)
        stock.add("A", 2)
        before = self.path.read_bytes()

        for qty in (True, False, 1.5, "1", None):
            with self.subTest(qty=qty):
                with self.assertRaises(TypeError):
                    stock.add("A", qty)
                self.assertEqual(stock.quantity("A"), 2)
                self.assertEqual(self.path.read_bytes(), before)

        for qty in (0, -1):
            with self.subTest(qty=qty):
                with self.assertRaises(ValueError):
                    stock.remove("A", qty)
                self.assertEqual(stock.quantity("A"), 2)
                self.assertEqual(self.path.read_bytes(), before)

        with self.assertRaises(ValueError):
            stock.remove("A", 3)
        self.assertEqual(stock.quantity("A"), 2)
        self.assertEqual(self.path.read_bytes(), before)
        with self.assertRaises(KeyError):
            stock.remove("missing", 1)
        self.assertEqual(stock.quantity("A"), 2)
        self.assertEqual(self.path.read_bytes(), before)

    def test_sku_arguments_must_be_strings_and_normalize_to_nonempty_values(self):
        stock = inventory.Inventory(self.path)
        for sku in (None, 1, b"A"):
            with self.subTest(sku=sku):
                with self.assertRaises(TypeError):
                    stock.quantity(sku)
        for sku in ("", "   "):
            with self.subTest(sku=sku):
                with self.assertRaises(ValueError):
                    stock.add(sku, 1)
        self.assertFalse(self.path.exists())

    def test_add_and_remove_update_stock_and_keep_zero_entry(self):
        stock = inventory.Inventory(self.path)
        self.assertIsNone(stock.add("a", 4))
        self.assertIsNone(stock.add(" A ", 2))
        self.assertEqual(stock.quantity("a"), 6)
        self.assertIsNone(stock.remove("A", 6))
        self.assertEqual(stock.quantity("a"), 0)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {"A": 0})

    def test_low_stock_validates_threshold_and_sorts_by_quantity_then_sku(self):
        stock = inventory.Inventory(self.path)
        stock.add("B", 2)
        stock.add("A", 2)
        stock.add("C", 1)
        stock.add("D", 4)
        self.assertEqual(stock.low_stock(3), [("C", 1), ("A", 2), ("B", 2)])
        self.assertEqual(stock.low_stock(0), [])
        for threshold in (True, False, 1.0, "2", None):
            with self.subTest(threshold=threshold):
                with self.assertRaises(TypeError):
                    stock.low_stock(threshold)
        with self.assertRaises(ValueError):
            stock.low_stock(-1)


class InventoryCliAcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def invoke(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            result = inventory_cli.main(argv)
        return result, stdout.getvalue(), stderr.getvalue()

    def test_add_remove_and_show_commands(self):
        self.assertEqual(self.invoke(["--file", str(self.path), "add", "b", "2"]), (0, "", ""))
        self.assertEqual(self.invoke(["--file", str(self.path), "add", "A", "0"])[0], 2)
        self.assertEqual(self.invoke(["--file", str(self.path), "add", "A", "1"]), (0, "", ""))
        self.assertEqual(self.invoke(["--file", str(self.path), "remove", "B", "2"]), (0, "", ""))
        result, stdout, stderr = self.invoke(["--file", str(self.path), "show"])
        self.assertEqual((result, stderr), (0, ""))
        self.assertEqual(stdout, "A 1\nB 0\n")

    def test_show_of_empty_inventory_prints_nothing_and_does_not_create_file(self):
        self.assertEqual(self.invoke(["--file", str(self.path), "show"]), (0, "", ""))
        self.assertFalse(self.path.exists())

    def test_cli_errors_are_one_line_without_traceback_and_preserve_file(self):
        self.path.write_text('{"A": 1}', encoding="utf-8")
        before = self.path.read_bytes()
        invalid_arguments = [
            [],
            ["--file", str(self.path)],
            ["--file", str(self.path), "show", "extra"],
            ["--file", str(self.path), "unknown"],
            ["--file", str(self.path), "add", "A"],
            ["--file", str(self.path), "add", "A", "0"],
            ["--file", str(self.path), "add", "A", "-1"],
            ["--file", str(self.path), "add", "A", "1.5"],
            ["--file", str(self.path), "remove", "A", "2"],
            ["--file", str(self.path), "remove", "MISSING", "1"],
        ]
        for argv in invalid_arguments:
            with self.subTest(argv=argv):
                result, stdout, stderr = self.invoke(argv)
                self.assertNotEqual(result, 0)
                self.assertEqual(stdout, "")
                self.assertEqual(len(stderr.splitlines()), 1)
                self.assertTrue(stderr.startswith("error: "))
                self.assertNotIn("Traceback", stderr)
                self.assertEqual(self.path.read_bytes(), before)

    def test_cli_error_for_corrupt_file_preserves_file(self):
        self.path.write_text("not json", encoding="utf-8")
        before = self.path.read_bytes()
        result, stdout, stderr = self.invoke(["--file", str(self.path), "show"])
        self.assertNotEqual(result, 0)
        self.assertEqual(stdout, "")
        self.assertEqual(len(stderr.splitlines()), 1)
        self.assertTrue(stderr.startswith("error: "))
        self.assertNotIn("Traceback", stderr)
        self.assertEqual(self.path.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
