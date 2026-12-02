"""Read expense records from CSV files."""

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import List, Union


@dataclass(frozen=True)
class Expense:
    date: date
    category: str
    amount: Decimal


def load_expenses(path: Union[str, Path]) -> List[Expense]:
    """Load expenses from a CSV with ``date``, ``category`` and ``amount`` columns.

    Dates must use the ISO format accepted by :meth:`datetime.date.fromisoformat`.
    Invalid headers or records raise ``ValueError`` with the CSV row number where
    possible. File-related errors are allowed to propagate to the caller.
    """
    expenses = []
    with open(path, "r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.DictReader(csv_file)
        required = {"date", "category", "amount"}
        headers = reader.fieldnames
        if headers is None:
            raise ValueError("CSV file is missing a header row")
        missing = required.difference(headers)
        if missing:
            raise ValueError(
                "CSV file is missing required column(s): " + ", ".join(sorted(missing))
            )

        for row_number, row in enumerate(reader, start=2):
            try:
                date_value = (row.get("date") or "").strip()
                category = (row.get("category") or "").strip()
                amount_value = (row.get("amount") or "").strip()
                if not date_value:
                    raise ValueError("date is empty")
                if not category:
                    raise ValueError("category is empty")
                if not amount_value:
                    raise ValueError("amount is empty")

                expense_date = date.fromisoformat(date_value)
                amount = Decimal(amount_value)
                if not amount.is_finite():
                    raise ValueError("amount must be finite")
            except (ValueError, InvalidOperation) as exc:
                raise ValueError(f"Invalid expense on CSV row {row_number}: {exc}") from exc

            expenses.append(Expense(expense_date, category, amount))

    return expenses
