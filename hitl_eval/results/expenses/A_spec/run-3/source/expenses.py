import csv
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import List


@dataclass(frozen=True)
class Expense:
    date: date
    category: str
    amount: Decimal


_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_AMOUNT_RE = re.compile(
    r"(?:[+-]\$?|\$[+-]?|)(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?\Z"
)
_REQUIRED_COLUMNS = {"date", "category", "amount"}


def _parse_date(value: str) -> date:
    value = value.strip()
    if not _DATE_RE.fullmatch(value):
        raise ValueError("date must use YYYY-MM-DD format")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("invalid calendar date") from exc


def _parse_amount(value: str) -> Decimal:
    value = value.strip()
    if not _AMOUNT_RE.fullmatch(value):
        raise ValueError("invalid amount")
    cleaned = value.replace("$", "").replace(",", "")
    try:
        return Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError("invalid amount") from exc


def load_expenses(path: str) -> List[Expense]:
    """Load and validate all expenses from a CSV file.

    Errors in data rows include the row's starting physical line number. No
    expenses are returned unless the entire file is valid.
    """
    expenses: List[Expense] = []
    with open(path, "r", encoding="utf-8-sig", newline="") as csv_file:
        reader = csv.reader(csv_file, strict=True)
        previous_end_line = 0
        header = None
        header_line = 1

        try:
            for row in reader:
                row_start_line = previous_end_line + 1
                previous_end_line = reader.line_num

                # Ignore empty records, including whitespace-only records, while
                # retaining their contribution to the physical line count.
                if not row or all(not cell.strip() for cell in row):
                    continue

                if header is None:
                    header_line = row_start_line
                    normalized = [cell.strip().lower() for cell in row]
                    positions = {}
                    for index, name in enumerate(normalized):
                        positions.setdefault(name, index)
                    missing = sorted(_REQUIRED_COLUMNS - positions.keys())
                    if missing:
                        raise ValueError(
                            f"line {header_line}: missing required column(s): "
                            + ", ".join(missing)
                        )
                    header = positions
                    continue

                try:
                    indexes = [header[name] for name in ("date", "category", "amount")]
                    if any(index >= len(row) for index in indexes):
                        raise ValueError("row has fewer fields than required")

                    expense_date = _parse_date(row[header["date"]])
                    category = row[header["category"]].strip().lower()
                    if not category:
                        raise ValueError("category must not be empty")
                    amount = _parse_amount(row[header["amount"]])
                except ValueError as exc:
                    raise ValueError(f"line {row_start_line}: {exc}") from exc

                expenses.append(Expense(expense_date, category, amount))
        except csv.Error as exc:
            line_number = max(1, reader.line_num)
            raise ValueError(f"line {line_number}: invalid CSV: {exc}") from exc

        if header is None:
            raise ValueError("line 1: missing required column(s): amount, category, date")

    return expenses
