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

    def test_missing_file_starts_empty_without_creating_file(self):
        inventory = Inventory(self.path)
        self.assertFalse(self.path.exists())
        self.assertEqual(inventory.quantity("missing"), 0)

    def test_mutations_persist_and_reload(self):
        inventory = Inventory(self.path)
        self.assertIsNone(inventory.add("SKU-B", 4))
        inventory.add("SKU-A", 2)
        inventory.remove("SKU-B", 1)

        self.assertEqual(json.loads(self.path.read_text(encoding="utf-8")), {
            "SKU-A": 2,
            "SKU-B": 3,
        })
        restored = Inventory(self.path)
        self.assertEqual(restored.quantity("SKU-A"), 2)
        self.assertEqual(restored.quantity("SKU-B"), 3)

    def test_invalid_stored_json_or_entries_fail_without_overwriting(self):
        invalid_contents = [
            b"{broken",
            b"null",
            b"[]",
            b'{"": 1}',
            b'{"SKU": -1}',
            b'{"SKU": true}',
            b'{"SKU": 1.5}',
            b'{"SKU": "1"}',
        ]
        for contents in invalid_contents:
            with self.subTest(contents=contents):
                self.path.write_bytes(contents)
                with self.assertRaises(ValueError):
                    Inventory(self.path)
                self.assertEqual(self.path.read_bytes(), contents)

    def test_filesystem_read_failure_propagates_as_oserror(self):
        with self.assertRaises(OSError):
            Inventory(Path(self.temp_dir.name))

    def test_quantity_absence_zero_entries_and_low_stock(self):
        inventory = Inventory(self.path)
        inventory.add("zero", 1)
        inventory.remove("zero", 1)
        inventory.add("low", 2)
        inventory.add("high", 5)

        self.assertEqual(inventory.quantity("absent"), 0)
        self.assertEqual(inventory.quantity("zero"), 0)
        selected = inventory.low_stock(2)
        self.assertEqual(selected, {"zero": 0, "low": 2})
        selected["low"] = 100
        self.assertEqual(inventory.quantity("low"), 2)

    def test_api_rejects_invalid_skus_quantities_and_thresholds(self):
        inventory = Inventory(self.path)
        for sku in ("", None, 1):
            with self.subTest(operation="add SKU", sku=sku):
                with self.assertRaises(ValueError):
                    inventory.add(sku, 1)
            with self.subTest(operation="quantity SKU", sku=sku):
                with self.assertRaises(ValueError):
                    inventory.quantity(sku)

        for qty in (0, -1, True, 1.5, "1"):
            with self.subTest(operation="add quantity", qty=qty):
                with self.assertRaises(ValueError):
                    inventory.add("SKU", qty)
            with self.subTest(operation="remove quantity", qty=qty):
                with self.assertRaises(ValueError):
                    inventory.remove("SKU", qty)

        for threshold in (-1, True, 1.5, "1"):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    inventory.low_stock(threshold)

    def test_failed_remove_does_not_change_memory_or_file(self):
        inventory = Inventory(self.path)
        inventory.add("SKU", 3)
        saved_bytes = self.path.read_bytes()

        with self.assertRaises(ValueError):
            inventory.remove("SKU", 4)

        self.assertEqual(inventory.quantity("SKU"), 3)
        self.assertEqual(self.path.read_bytes(), saved_bytes)


class InventoryCliTests(unittest.TestCase):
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

    def assert_one_error_line(self, stderr):
        self.assertEqual(len(stderr.splitlines()), 1)
        self.assertTrue(stderr.strip())

    def test_cli_add_remove_and_sorted_show_output(self):
        path_arg = str(self.path)
        result, stdout, stderr = self.invoke(["--file", path_arg, "add", "Z", "2"])
        self.assertEqual((result, stdout, stderr), (0, "", ""))
        result, stdout, stderr = self.invoke(["--file", path_arg, "add", "A", "4"])
        self.assertEqual((result, stdout, stderr), (0, "", ""))
        result, stdout, stderr = self.invoke(["--file", path_arg, "remove", "Z", "1"])
        self.assertEqual((result, stdout, stderr), (0, "", ""))

        result, stdout, stderr = self.invoke(["--file", path_arg, "show"])
        self.assertEqual(result, 0)
        self.assertEqual(stdout, "A: 4\nZ: 1\n")
        self.assertEqual(stderr, "")

    def test_cli_show_empty_inventory_writes_no_listing(self):
        result, stdout, stderr = self.invoke(["--file", str(self.path), "show"])
        self.assertEqual(result, 0)
        self.assertEqual(stdout, "")
        self.assertEqual(stderr, "")

    def test_cli_invalid_arguments_return_two_and_report_error(self):
        cases = [
            [],
            ["--file", str(self.path)],
            ["--file", str(self.path), "unknown"],
            ["--file", str(self.path), "show", "extra"],
            ["--file", str(self.path), "add", "SKU"],
        ]
        for argv in cases:
            with self.subTest(argv=argv):
                result, stdout, stderr = self.invoke(argv)
                self.assertEqual(result, 2)
                self.assertEqual(stdout, "")
                self.assert_one_error_line(stderr)

    def test_cli_quantity_must_be_positive_ascii_decimal(self):
        for qty in ("0", "-1", "+1", "1.0", "١"):
            with self.subTest(qty=qty):
                result, stdout, stderr = self.invoke([
                    "--file", str(self.path), "add", "SKU", qty
                ])
                self.assertEqual(result, 2)
                self.assertEqual(stdout, "")
                self.assert_one_error_line(stderr)

    def test_cli_inventory_failure_returns_one(self):
        result, stdout, stderr = self.invoke([
            "--file", str(self.path), "remove", "absent", "1"
        ])
        self.assertEqual(result, 1)
        self.assertEqual(stdout, "")
        self.assert_one_error_line(stderr)

        self.path.write_text("{bad", encoding="utf-8")
        original = self.path.read_bytes()
        result, stdout, stderr = self.invoke(["--file", str(self.path), "show"])
        self.assertEqual(result, 1)
        self.assertEqual(stdout, "")
        self.assert_one_error_line(stderr)
        self.assertEqual(self.path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
