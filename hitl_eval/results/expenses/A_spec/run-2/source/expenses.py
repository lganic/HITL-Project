"""CSV loading and validation for expense records."""

import csv
import datetime
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class Expense:
    date: datetime.date
    category: str
    amount: Decimal


_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
_AMOUNT_RE = re.compile(
    r"(?P<sign>[+-]?)(?P<dollar>\$?)(?P<after_dollar_sign>[+-]?)"
    r"(?P<number>(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)(?:\.[0-9]+)?)\Z"
)


def _parse_date(value):
    value = value.strip()
    if not _DATE_RE.fullmatch(value):
        raise ValueError("date must use YYYY-MM-DD format")
    try:
        return datetime.date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("invalid calendar date") from exc


def _parse_amount(value):
    value = value.strip()
    match = _AMOUNT_RE.fullmatch(value)
    if not match:
        raise ValueError("invalid amount")

    sign = match.group("sign") or match.group("after_dollar_sign")
    if match.group("sign") and match.group("after_dollar_sign"):
        raise ValueError("invalid amount")
    numeric = match.group("number").replace(",", "")
    try:
        amount = Decimal(numeric)
    except InvalidOperation as exc:
        raise ValueError("invalid amount") from exc
    return -amount if sign == "-" else amount


def load_expenses(path):
    """Load all expenses from a CSV file, or raise ValueError for a bad row.

    Required columns are date, category, and amount. Header names are
    case-insensitive and may appear in any order; additional columns are
    ignored.
    """
    expenses = []
    try:
        source = open(path, "r", encoding="utf-8-sig", newline="")
    except (OSError, TypeError, ValueError):
        raise

    with source:
        reader = csv.reader(source, strict=True)
        header = None
        header_line = None

        while header is None:
            start_line = reader.line_num + 1
            try:
                row = next(reader)
            except StopIteration:
                raise ValueError("missing required columns: date, category, amount")
            except csv.Error as exc:
                line = max(reader.line_num, start_line)
                raise ValueError(f"line {line}: invalid CSV: {exc}") from exc
            if not row or all(not cell.strip() for cell in row):
                continue
            header = row
            header_line = start_line

        positions = {}
        for index, name in enumerate(header):
            normalized = name.strip().lower()
            if normalized in ("date", "category", "amount") and normalized not in positions:
                positions[normalized] = index
        missing = [name for name in ("date", "category", "amount") if name not in positions]
        if missing:
            raise ValueError(
                f"line {header_line}: missing required column(s): {', '.join(missing)}"
            )

        while True:
            start_line = reader.line_num + 1
            try:
                row = next(reader)
            except StopIteration:
                break
            except csv.Error as exc:
                line = max(reader.line_num, start_line)
                raise ValueError(f"line {line}: invalid CSV: {exc}") from exc

            if not row or all(not cell.strip() for cell in row):
                continue

            try:
                required_index = max(positions.values())
                if len(row) <= required_index:
                    raise ValueError("row is missing a required field")
                expense_date = _parse_date(row[positions["date"]])
                category = row[positions["category"]].strip().lower()
                if not category:
                    raise ValueError("category must not be empty")
                amount = _parse_amount(row[positions["amount"]])
            except (ValueError, IndexError) as exc:
                raise ValueError(f"line {start_line}: {exc}") from exc

            expenses.append(Expense(expense_date, category, amount))

    return expenses
