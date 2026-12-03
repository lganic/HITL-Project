import os
import tempfile
import unittest

from inventory import Inventory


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

    def test_I0_add_and_quantity(self):
        inv = self.inv()
        inv.add("ABC", 5)
        inv.add("ABC", 2)
        self.assertEqual(inv.quantity("ABC"), 7)

    def test_I0_remove(self):
        inv = self.inv()
        inv.add("ABC", 5)
        inv.remove("ABC", 2)
        self.assertEqual(inv.quantity("ABC"), 3)

    def test_I1_case_insensitive_skus(self):
        inv = self.inv()
        inv.add(" abc-1 ", 3)
        self.assertEqual(inv.quantity("ABC-1"), 3)
        self.assertEqual(inv.quantity("abc-1"), 3)

    def test_I1_uppercase_when_listed(self):
        inv = self.inv()
        inv.add("abc", 1)
        self.assertEqual(inv.low_stock(5), [("ABC", 1)])

    def test_I2_non_int_quantity(self):
        inv = self.inv()
        for bad in (2.5, "3", True):
            with self.subTest(bad=bad), self.assertRaises(TypeError):
                inv.add("ABC", bad)

    def test_I2_non_positive_quantity(self):
        inv = self.inv()
        inv.add("ABC", 5)
        for bad in (0, -1):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    inv.add("ABC", bad)
                with self.assertRaises(ValueError):
                    inv.remove("ABC", bad)
        self.assertEqual(inv.quantity("ABC"), 5)

    def test_I3_over_remove_changes_nothing(self):
        inv = self.inv()
        inv.add("ABC", 2)
        with self.assertRaises(ValueError):
            inv.remove("ABC", 3)
        self.assertEqual(inv.quantity("ABC"), 2)
        self.assertEqual(Inventory(self.path).quantity("ABC"), 2)

    def test_I3_remove_unknown(self):
        with self.assertRaises(KeyError):
            self.inv().remove("NOPE", 1)

    def test_I4_zero_kept(self):
        inv = self.inv()
        inv.add("ABC", 2)
        inv.remove("ABC", 2)
        self.assertEqual(inv.low_stock(1), [("ABC", 0)])

    def test_I4_unknown_quantity_is_zero(self):
        self.assertEqual(self.inv().quantity("NOPE"), 0)

    def test_I5_persisted_immediately(self):
        self.inv().add("ABC", 4)
        self.assertEqual(Inventory(self.path).quantity("ABC"), 4)

    def test_I5_missing_file_not_created_by_reads(self):
        inv = self.inv()
        inv.quantity("X")
        inv.low_stock(3)
        self.assertFalse(os.path.exists(self.path))

    def test_I5_corrupt_file_rejected(self):
        with open(self.path, "w", encoding="utf-8") as f:
            f.write("{not json")
        with self.assertRaises(ValueError):
            Inventory(self.path)

    def test_I6_low_stock_order(self):
        inv = self.inv()
        for sku, qty in (("B", 2), ("A", 2), ("C", 1), ("D", 9)):
            inv.add(sku, qty)
        self.assertEqual(inv.low_stock(3), [("C", 1), ("A", 2), ("B", 2)])

    def test_I6_threshold_is_strict(self):
        inv = self.inv()
        inv.add("A", 3)
        self.assertEqual(inv.low_stock(3), [])


if __name__ == "__main__":
    unittest.main()
