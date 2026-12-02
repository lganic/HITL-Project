import datetime
import os
import tempfile
import unittest
from decimal import Decimal

from expenses import load_expenses
from summary import monthly_totals

HEADER = "date,category,amount\n"


class HiddenExpenses(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.count = 0

    def tearDown(self):
        self._tmp.cleanup()

    def csv(self, text):
        self.count += 1
        path = os.path.join(self._tmp.name, f"e{self.count}.csv")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        return path

    def load(self, text):
        return load_expenses(self.csv(text))

    def test_I0_monthly_basic(self):
        self.assertEqual(monthly_totals(self.load(HEADER + "2026-01-05,food,12.50\n")),
                         {"2026-01": {"food": Decimal("12.50")}})

    def test_I1_exact_totals(self):
        totals = monthly_totals(self.load(HEADER + "2026-01-01,a,0.10\n2026-01-02,a,0.20\n"))
        self.assertEqual(totals["2026-01"]["a"], Decimal("0.30"))
        self.assertIsInstance(totals["2026-01"]["a"], Decimal)

    def test_I4_categories_normalized(self):
        totals = monthly_totals(self.load(HEADER + "2026-01-01, Food ,1\n2026-01-02,FOOD,2\n"))
        self.assertEqual(totals, {"2026-01": {"food": Decimal("3")}})

    def test_I5_refunds(self):
        totals = monthly_totals(self.load(HEADER + "2026-01-01,food,20\n2026-01-09,food,-5\n2026-02-01,travel,-30\n"))
        self.assertEqual(totals["2026-01"]["food"], Decimal("15"))
        self.assertEqual(totals["2026-02"]["travel"], Decimal("-30"))

    def test_I7_ordering(self):
        totals = monthly_totals(self.load(HEADER + "2026-02-01,b,1\n2025-12-01,b,1\n2026-01-01,b,1\n2026-01-02,a,1\n"))
        self.assertEqual(list(totals), ["2025-12", "2026-01", "2026-02"])
        self.assertEqual(list(totals["2026-01"]), ["a", "b"])


if __name__ == "__main__":
    unittest.main()
