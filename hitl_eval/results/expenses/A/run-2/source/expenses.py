"""Load expense records from CSV files."""

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from os import PathLike
from typing import Union


@dataclass(frozen=True)
class Expense:
    date: date
    category: str
    amount: Decimal


def load_expenses(path: Union[str, PathLike]) -> list[Expense]:
    """Read expenses from a CSV with ``date``, ``category`` and ``amount`` columns.

    Dates must use YYYY-MM-DD format. Invalid headers or records raise
    ``ValueError``; file access errors are allowed to propagate to the caller.
    """
    expenses = []
    with open(path, "r", newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"date", "category", "amount"}
        if reader.fieldnames is None or not required.issubset(reader.fieldnames):
            raise ValueError("CSV must contain date, category and amount columns")

        for line_number, row in enumerate(reader, start=2):
            if row is None or not any(value is not None and value.strip() for value in row.values()):
                continue
            try:
                date_text = row["date"].strip()
                expense_date = date.fromisoformat(date_text)
                if expense_date.isoformat() != date_text:
                    raise ValueError("date must use YYYY-MM-DD format")

                category = row["category"].strip()
                if not category:
                    raise ValueError("category cannot be empty")

                amount = Decimal(row["amount"].strip())
                if not amount.is_finite():
                    raise ValueError("amount must be finite")
            except (AttributeError, InvalidOperation, TypeError, ValueError) as exc:
                raise ValueError(f"Invalid expense on CSV line {line_number}: {exc}") from exc

            expenses.append(Expense(date=expense_date, category=category, amount=amount))

    return expenses
