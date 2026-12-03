import csv
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


@dataclass
class Expense:
    date: date
    category: str
    amount: Decimal


_DATE_PATTERN = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_AMOUNT_PATTERN = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")
_REQUIRED_HEADERS = ("date", "category", "amount")


def load_expenses(path) -> list[Expense]:
    """Read and validate a UTF-8 CSV file of expenses."""
    expenses = []
    try:
        with open(path, "r", encoding="utf-8-sig", newline="") as csv_file:
            reader = csv.reader(csv_file, strict=True)
            try:
                headers = next(reader)
            except StopIteration:
                raise ValueError("CSV is missing its header row") from None

            for name in _REQUIRED_HEADERS:
                count = headers.count(name)
                if count == 0:
                    raise ValueError(f"CSV is missing required header: {name}")
                if count > 1:
                    raise ValueError(f"CSV has duplicate required header: {name}")

            positions = {name: headers.index(name) for name in _REQUIRED_HEADERS}
            for row in reader:
                if not row or all(not value.strip() for value in row):
                    continue
                if len(row) != len(headers):
                    raise ValueError(
                        f"Malformed CSV row {reader.line_num}: expected "
                        f"{len(headers)} fields, got {len(row)}"
                    )

                values = {name: row[index].strip() for name, index in positions.items()}
                date_text = values["date"]
                if not _DATE_PATTERN.fullmatch(date_text):
                    raise ValueError(f"Invalid date on CSV row {reader.line_num}")
                try:
                    expense_date = date.fromisoformat(date_text)
                except ValueError as exc:
                    raise ValueError(f"Invalid date on CSV row {reader.line_num}") from exc

                category = values["category"]
                if not category:
                    raise ValueError(f"Empty category on CSV row {reader.line_num}")

                amount_text = values["amount"]
                if not _AMOUNT_PATTERN.fullmatch(amount_text):
                    raise ValueError(f"Invalid amount on CSV row {reader.line_num}")
                try:
                    amount = Decimal(amount_text)
                except InvalidOperation as exc:
                    raise ValueError(f"Invalid amount on CSV row {reader.line_num}") from exc
                if not amount.is_finite():
                    raise ValueError(f"Invalid amount on CSV row {reader.line_num}")

                expenses.append(Expense(expense_date, category, amount))
    except csv.Error as exc:
        raise ValueError(f"Invalid CSV: {exc}") from exc

    return expenses
