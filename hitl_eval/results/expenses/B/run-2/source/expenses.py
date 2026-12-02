import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


@dataclass
class Expense:
    date: date
    category: str
    amount: Decimal


def load_expenses(path) -> list[Expense]:
    """Load and validate expenses from a UTF-8 CSV file."""
    expenses = []

    try:
        with open(path, "r", encoding="utf-8", newline="") as csv_file:
            reader = csv.reader(csv_file, strict=True)
            try:
                headers = next(reader)
            except StopIteration:
                raise ValueError("CSV is missing the required header row") from None

            if len(set(headers)) != len(headers):
                raise ValueError("CSV headers must be unique")

            required = ("date", "category", "amount")
            missing = [name for name in required if name not in headers]
            if missing:
                raise ValueError(
                    "CSV is missing required header(s): " + ", ".join(missing)
                )

            positions = {name: headers.index(name) for name in required}
            for row in reader:
                if all(not field.strip() for field in row):
                    continue
                if len(row) != len(headers):
                    raise ValueError(
                        f"CSV row {reader.line_num} has {len(row)} fields; "
                        f"expected {len(headers)}"
                    )

                date_text = row[positions["date"]]
                try:
                    expense_date = date.fromisoformat(date_text)
                    if expense_date.isoformat() != date_text:
                        raise ValueError("date must use YYYY-MM-DD format")
                except ValueError as exc:
                    raise ValueError(
                        f"invalid date on CSV row {reader.line_num}: {date_text!r}"
                    ) from exc

                category = row[positions["category"]].strip()
                if not category:
                    raise ValueError(
                        f"empty category on CSV row {reader.line_num}"
                    )

                amount_text = row[positions["amount"]].strip()
                try:
                    amount = Decimal(amount_text)
                except (InvalidOperation, ValueError) as exc:
                    raise ValueError(
                        f"invalid amount on CSV row {reader.line_num}: {amount_text!r}"
                    ) from exc

                expenses.append(Expense(expense_date, category, amount))
    except csv.Error as exc:
        raise ValueError(f"invalid CSV content: {exc}") from exc

    return expenses
