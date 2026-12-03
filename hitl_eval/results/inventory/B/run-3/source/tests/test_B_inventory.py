import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from inventory import Inventory
from inventory_cli import main


class InventoryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def test_missing_file_is_created_as_empty_and_valid_file_loads(self):
        inventory = Inventory(self.path)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {})
        self.assertEqual(inventory.quantity("MISSING"), 0)

        self.path.write_text('{"ABC": 4}', encoding="utf-8")
        loaded = Inventory(self.path)
        self.assertEqual(loaded.quantity("ABC"), 4)

    def test_malformed_json_and_invalid_contents_are_rejected_without_replacement(self):
        invalid_contents = [
            "{",
            "[]",
            '{"": 1}',
            '{"ABC": -1}',
            '{"ABC": true}',
            '{"ABC": "1"}',
        ]
        for contents in invalid_contents:
            with self.subTest(contents=contents):
                self.path.write_text(contents, encoding="utf-8")
                before = self.path.read_bytes()
                with self.assertRaises(Exception):
                    Inventory(self.path)
                self.assertEqual(self.path.read_bytes(), before)

    def test_successful_mutations_are_immediately_visible_to_new_instance(self):
        inventory = Inventory(self.path)
        self.assertEqual(inventory.add("ABC", 5), 5)
        self.assertEqual(inventory.add("ABC", 2), 7)
        self.assertEqual(inventory.remove("ABC", 3), 4)
        self.assertEqual(Inventory(self.path).quantity("ABC"), 4)

    def test_add_remove_and_quantity_results(self):
        inventory = Inventory(self.path)
        self.assertEqual(inventory.quantity("ABC"), 0)
        self.assertEqual(inventory.add("ABC", 3), 3)
        self.assertEqual(inventory.remove("ABC", 1), 2)
        self.assertEqual(inventory.quantity("ABC"), 2)

    def test_invalid_arguments_and_insufficient_removal_do_not_change_stock(self):
        inventory = Inventory(self.path)
        inventory.add("ABC", 3)
        for sku in ["", None, 7]:
            with self.subTest(operation="add", sku=sku):
                with self.assertRaises(ValueError):
                    inventory.add(sku, 1)
            with self.subTest(operation="remove", sku=sku):
                with self.assertRaises(ValueError):
                    inventory.remove(sku, 1)
            with self.subTest(operation="quantity", sku=sku):
                with self.assertRaises(ValueError):
                    inventory.quantity(sku)

        for qty in [0, -1, 1.5, True]:
            with self.subTest(operation="add", qty=qty):
                with self.assertRaises(ValueError):
                    inventory.add("ABC", qty)
            with self.subTest(operation="remove", qty=qty):
                with self.assertRaises(ValueError):
                    inventory.remove("ABC", qty)

        with self.assertRaises(ValueError):
            inventory.remove("ABC", 4)
        self.assertEqual(inventory.quantity("ABC"), 3)
        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {"ABC": 3})

    def test_low_stock_includes_zero_entries_and_does_not_mutate_inventory(self):
        inventory = Inventory(self.path)
        inventory.add("ZERO", 1)
        inventory.remove("ZERO", 1)
        inventory.add("LOW", 2)
        inventory.add("HIGH", 5)
        before = self.path.read_bytes()

        self.assertEqual(inventory.low_stock(2), {"ZERO": 0, "LOW": 2})
        self.assertEqual(self.path.read_bytes(), before)

    def test_low_stock_rejects_invalid_thresholds(self):
        inventory = Inventory(self.path)
        for threshold in [-1, 1.5, True, "1"]:
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    inventory.low_stock(threshold)

    def test_persisted_json_is_canonical(self):
        inventory = Inventory(self.path)
        inventory.add("Z", 2)
        inventory.add("A", 1)
        self.assertEqual(
            self.path.read_bytes(),
            b'{\n  "A": 1,\n  "Z": 2\n}\n',
        )


class InventoryCliTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.path = Path(self.temp_dir.name) / "stock.json"

    def invoke(self, argv):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(argv)
        return code, stdout.getvalue(), stderr.getvalue()

    def test_add_and_remove_succeed_without_output(self):
        code, stdout, stderr = self.invoke(["--file", str(self.path), "add", "ABC-1", "5"])
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")

        code, stdout, stderr = self.invoke(["--file", str(self.path), "remove", "ABC-1", "2"])
        self.assertEqual(code, 0)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")
        self.assertEqual(Inventory(self.path).quantity("ABC-1"), 3)

    def test_show_prints_complete_inventory_as_json_object_with_newline(self):
        inventory = Inventory(self.path)
        inventory.add("Z", 2)
        inventory.add("A", 1)
        inventory.add("ZERO", 1)
        inventory.remove("ZERO", 1)

        code, stdout, stderr = self.invoke(["--file", str(self.path), "show"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(stdout), {"A": 1, "Z": 2, "ZERO": 0})
        self.assertTrue(stdout.endswith("\n"))
        self.assertEqual(stderr, "")

    def test_invalid_arguments_return_two_and_write_error_to_stderr(self):
        invalid_commands = [
            ["add", "ABC", "1"],
            ["--file", str(self.path), "add", "ABC", "0"],
            ["--file", str(self.path), "add", "ABC", "1.5"],
            ["--file", str(self.path), "unknown"],
        ]
        for argv in invalid_commands:
            with self.subTest(argv=argv):
                code, _stdout, stderr = self.invoke(argv)
                self.assertEqual(code, 2)
                self.assertTrue(stderr)

    def test_inventory_and_file_errors_return_two_and_write_error_to_stderr(self):
        self.path.write_text("{", encoding="utf-8")
        code, _stdout, stderr = self.invoke(["--file", str(self.path), "show"])
        self.assertEqual(code, 2)
        self.assertTrue(stderr)

        missing_parent_path = Path(self.temp_dir.name) / "absent" / "stock.json"
        code, _stdout, stderr = self.invoke(
            ["--file", str(missing_parent_path), "add", "ABC", "1"]
        )
        self.assertEqual(code, 2)
        self.assertTrue(stderr)


if __name__ == "__main__":
    unittest.main()
