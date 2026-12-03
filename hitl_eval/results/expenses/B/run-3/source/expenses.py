import csv
import datetime
import decimal
import re
from dataclasses import dataclass


@dataclass
class Expense:
    date: datetime.date
    category: str
    amount: decimal.Decimal


_DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_REQUIRED_HEADERS = ("date", "category", "amount")


def load_expenses(path):
    """Read and validate expenses from a UTF-8 CSV file."""
    expenses = []
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as source:
            reader = csv.reader(source, strict=True)
            try:
                headers = next(reader)
            except StopIteration as exc:
                raise ValueError("CSV file is missing its header row") from exc

            positions = {}
            for name in _REQUIRED_HEADERS:
                matches = [index for index, header in enumerate(headers) if header == name]
                if not matches:
                    raise ValueError(f"CSV header is missing required column {name!r}")
                if len(matches) > 1:
                    raise ValueError(f"CSV header contains duplicate required column {name!r}")
                positions[name] = matches[0]

            for row_number, row in enumerate(reader, start=2):
                if not row:
                    continue
                values = {}
                for name in _REQUIRED_HEADERS:
                    index = positions[name]
                    if index >= len(row) or row[index] == "":
                        raise ValueError(
                            f"row {row_number}: missing required value for {name!r}"
                        )
                    values[name] = row[index]

                date_text = values["date"]
                if not _DATE_PATTERN.fullmatch(date_text):
                    raise ValueError(
                        f"row {row_number}: date must use YYYY-MM-DD format"
                    )
                try:
                    expense_date = datetime.date.fromisoformat(date_text)
                except ValueError as exc:
                    raise ValueError(f"row {row_number}: invalid date {date_text!r}") from exc

                amount_text = values["amount"]
                try:
                    amount = decimal.Decimal(amount_text)
                except decimal.InvalidOperation as exc:
                    raise ValueError(
                        f"row {row_number}: invalid amount {amount_text!r}"
                    ) from exc
                if not amount.is_finite():
                    raise ValueError(
                        f"row {row_number}: amount must be finite, got {amount_text!r}"
                    )

                expenses.append(
                    Expense(
                        date=expense_date,
                        category=values["category"],
                        amount=amount,
                    )
                )
    except csv.Error as exc:
        raise ValueError(f"malformed CSV: {exc}") from exc

    return expenses
