import os
import tempfile
import unittest
from decimal import Decimal

from expenses import load_expenses
from summary import over_budget

HEADER = "date,category,amount\n"

ROWS = HEADER + "2026-01-05,food,20\n2026-01-06,food,10\n2026-01-07,travel,5\n2026-02-01,food,25\n"


class ChangeBudgets(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.csv = os.path.join(self._tmp.name, "e.csv")
        with open(self.csv, "w", encoding="utf-8", newline="") as f:
            f.write(ROWS)

    def tearDown(self):
        self._tmp.cleanup()

    def test_C1_over_budget(self):
        result = over_budget(load_expenses(self.csv), {"food": Decimal("25"), "travel": Decimal("10")})
        self.assertEqual(result, [("2026-01", "food", Decimal("30"), Decimal("25"))])

    def test_C2_equal_is_not_over(self):
        self.assertEqual(over_budget(load_expenses(self.csv), {"food": Decimal("30")}), [])

    def test_C3_budget_names_normalized_and_sorted(self):
        result = over_budget(load_expenses(self.csv), {" Food ": Decimal("1"), "TRAVEL": Decimal("1")})
        self.assertEqual([(m, c) for m, c, _, _ in result], [("2026-01", "food"), ("2026-01", "travel"), ("2026-02", "food")])


if __name__ == "__main__":
    unittest.main()
