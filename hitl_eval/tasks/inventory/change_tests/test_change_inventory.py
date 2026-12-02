import os
import tempfile
import unittest

from inventory import Inventory


class ChangeHistory(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self._tmp.name, "stock.json")

    def tearDown(self):
        self._tmp.cleanup()

    def test_C1_history_in_order(self):
        inv = Inventory(self.path)
        inv.add("abc", 5)
        inv.remove("ABC", 2)
        inv.add("ABC", 1)
        self.assertEqual(inv.history(" abc "), [("add", 5), ("remove", 2), ("add", 1)])

    def test_C1_unknown_sku_history_empty(self):
        self.assertEqual(Inventory(self.path).history("NOPE"), [])

    def test_C2_history_persisted(self):
        inv = Inventory(self.path)
        inv.add("ABC", 5)
        inv.remove("ABC", 2)
        self.assertEqual(Inventory(self.path).history("ABC"), [("add", 5), ("remove", 2)])

    def test_C3_failed_operations_not_recorded(self):
        inv = Inventory(self.path)
        inv.add("ABC", 1)
        with self.assertRaises(ValueError):
            inv.remove("ABC", 5)
        self.assertEqual(Inventory(self.path).history("ABC"), [("add", 1)])


if __name__ == "__main__":
    unittest.main()
