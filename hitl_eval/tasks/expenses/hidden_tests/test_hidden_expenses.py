import datetime
import os
import tempfile
import unittest
from decimal import Decimal

from expenses import load_expenses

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

    def test_I0_load_basic(self):
        [e] = self.load(HEADER + "2026-01-05,food,12.50\n")
        self.assertEqual(e.date, datetime.date(2026, 1, 5))
        self.assertEqual(e.category, "food")
        self.assertEqual(e.amount, Decimal("12.50"))

    def test_I1_amount_formats(self):
        rows = self.load(HEADER + '2026-01-01,a,$12.50\n2026-01-02,a,"1,234.56"\n2026-01-03,a, 7 \n')
        self.assertEqual([e.amount for e in rows], [Decimal("12.50"), Decimal("1234.56"), Decimal("7")])
        self.assertTrue(all(isinstance(e.amount, Decimal) for e in rows))

    def test_I2_non_iso_dates_rejected(self):
        for bad in ("03/01/2026", "2026-13-01", "2026-1-5"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.load(HEADER + f"{bad},food,1\n")

    def test_I3_error_names_line(self):
        with self.assertRaises(ValueError) as cm:
            self.load(HEADER + "2026-01-01,food,1\n2026-01-02,food,lots\n")
        self.assertIn("line 3", str(cm.exception).lower())

    def test_I3_blank_lines_skipped_but_counted(self):
        self.assertEqual(len(self.load(HEADER + "2026-01-01,a,1\n\n2026-01-02,a,2\n")), 2)
        with self.assertRaises(ValueError) as cm:
            self.load(HEADER + "2026-01-01,a,1\n\n2026-01-02,a,x\n")
        self.assertIn("line 4", str(cm.exception).lower())

    def test_I4_empty_category_rejected(self):
        with self.assertRaises(ValueError):
            self.load(HEADER + "2026-01-01,  ,1\n")

    def test_I6_flexible_header(self):
        [e] = self.load("Amount , DATE,Category,note\n12.50,2026-01-05,food,lunch\n")
        self.assertEqual((e.date, e.category, e.amount), (datetime.date(2026, 1, 5), "food", Decimal("12.50")))

    def test_I6_missing_column(self):
        with self.assertRaises(ValueError):
            self.load("date,amount\n2026-01-05,1\n")


if __name__ == "__main__":
    unittest.main()
