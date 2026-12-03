"""Load expense rows from CSV into Expense records; any bad row fails the whole load."""
import csv
import datetime
from dataclasses import dataclass
from decimal import Decimal

from parsing import parse_amount, parse_category, parse_date

REQUIRED = ("date", "category", "amount")


@dataclass(frozen=True)
class Expense:
    date: datetime.date
    category: str
    amount: Decimal


def load_expenses(path):
    with open(path, encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            raise ValueError("line 1: missing header")
        columns = {name.strip().lower(): i for i, name in enumerate(header)}
        missing = [name for name in REQUIRED if name not in columns]
        if missing:
            raise ValueError(f"line 1: missing column(s) {', '.join(missing)}")
        expenses = []
        for row in reader:
            if not row or all(not cell.strip() for cell in row):
                continue
            try:
                cells = {name: row[columns[name]] for name in REQUIRED}
                expenses.append(Expense(parse_date(cells["date"]), parse_category(cells["category"]),
                                        parse_amount(cells["amount"])))
            except IndexError:
                raise ValueError(f"line {reader.line_num}: too few columns") from None
            except ValueError as exc:
                raise ValueError(f"line {reader.line_num}: {exc}") from None
    return expenses
