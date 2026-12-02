"""CSV loading and expense model."""

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import List


@dataclass(frozen=True)
class Expense:
    date: date
    category: str
    amount: Decimal


def load_expenses(path) -> List[Expense]:
    """Read expenses from a CSV file with date, category, and amount columns.

    Dates are parsed as ISO dates (YYYY-MM-DD). Invalid headers or row values
    raise ValueError with the CSV row number where applicable.
    """
    expenses = []
    required = {"date", "category", "amount"}

    with open(path, "r", newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)
        if reader.fieldnames is None:
            raise ValueError("CSV file is missing a header row")

        # Allow harmless whitespace around column names while retaining the
        # usual DictReader handling of the rows.
        reader.fieldnames = [name.strip() if name is not None else "" for name in reader.fieldnames]
        missing = required.difference(reader.fieldnames)
        if missing:
            raise ValueError("CSV file is missing required column(s): " + ", ".join(sorted(missing)))

        for row_number, row in enumerate(reader, start=2):
            try:
                raw_date = row.get("date")
                raw_category = row.get("category")
                raw_amount = row.get("amount")
                if raw_date is None or raw_category is None or raw_amount is None:
                    raise ValueError("row has a missing value")

                parsed_date = date.fromisoformat(raw_date.strip())
                category = raw_category.strip()
                if not category:
                    raise ValueError("category must not be empty")

                try:
                    amount = Decimal(raw_amount.strip())
                except (InvalidOperation, AttributeError) as exc:
                    raise ValueError("amount must be a valid decimal number") from exc
                if not amount.is_finite():
                    raise ValueError("amount must be finite")

                expenses.append(Expense(parsed_date, category, amount))
            except (AttributeError, TypeError, ValueError) as exc:
                raise ValueError(f"invalid CSV row {row_number}: {exc}") from exc

    return expenses
