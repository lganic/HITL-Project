"""CSV loading and validation for expense records."""

import csv
import re
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation


@dataclass(frozen=True)
class Expense:
    date: date
    category: str
    amount: Decimal


_DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
_AMOUNT_RE = re.compile(
    r"(?P<sign>[+-])?\$?(?P<body>(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?)\Z"
)
_AMOUNT_RE_DOLLAR_BEFORE_SIGN = re.compile(
    r"\$(?P<sign>[+-])(?P<body>(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d+)?)\Z"
)
_REQUIRED_COLUMNS = ("date", "category", "amount")


def _parse_amount(value):
    text = value.strip()
    match = _AMOUNT_RE.fullmatch(text)
    if match is None:
        match = _AMOUNT_RE_DOLLAR_BEFORE_SIGN.fullmatch(text)
    if match is None:
        raise ValueError("invalid amount")

    sign = match.group("sign") or ""
    numeric_text = match.group("body").replace(",", "")
    if sign == "-":
        numeric_text = "-" + numeric_text
    try:
        return Decimal(numeric_text)
    except InvalidOperation as exc:
        raise ValueError("invalid amount") from exc


def load_expenses(path):
    """Read and validate expenses from a CSV file.

    Each row error is reported with the physical starting line number. The
    function builds its result locally, so a bad row never yields partial data.
    """
    expenses = []
    try:
        source = open(path, "r", encoding="utf-8-sig", newline="")
    except OSError:
        raise

    with source:
        reader = csv.reader(source, strict=True)
        previous_end_line = 0
        header = None
        column_indexes = None

        while True:
            start_line = previous_end_line + 1
            try:
                row = next(reader)
            except StopIteration:
                break
            except csv.Error as exc:
                line = max(reader.line_num, start_line)
                raise ValueError(f"line {line}: invalid CSV: {exc}") from exc

            previous_end_line = reader.line_num

            # csv.reader returns [] for a physically blank line. Also accept a
            # whitespace-only line as blank; both still count in line numbers.
            if row == [] or (len(row) == 1 and not row[0].strip()):
                continue

            if header is None:
                header = [cell.strip().lower() for cell in row]
                missing = [name for name in _REQUIRED_COLUMNS if name not in header]
                if missing:
                    raise ValueError(
                        f"line {start_line}: missing required column(s): "
                        + ", ".join(missing)
                    )
                duplicates = [name for name in _REQUIRED_COLUMNS if header.count(name) > 1]
                if duplicates:
                    raise ValueError(
                        f"line {start_line}: duplicate required column(s): "
                        + ", ".join(duplicates)
                    )
                column_indexes = {name: header.index(name) for name in _REQUIRED_COLUMNS}
                continue

            try:
                values = {}
                for name, index in column_indexes.items():
                    if index >= len(row):
                        raise ValueError(f"missing {name} value")
                    values[name] = row[index]

                date_text = values["date"].strip()
                if not _DATE_RE.fullmatch(date_text):
                    raise ValueError("date must use YYYY-MM-DD format")
                try:
                    expense_date = date.fromisoformat(date_text)
                except ValueError as exc:
                    raise ValueError("invalid date") from exc

                category = values["category"].strip().lower()
                if not category:
                    raise ValueError("category cannot be empty")

                amount = _parse_amount(values["amount"])
                expenses.append(Expense(expense_date, category, amount))
            except ValueError as exc:
                raise ValueError(f"line {start_line}: {exc}") from exc

        if header is None:
            raise ValueError("line 1: missing required column(s): date, category, amount")

    return expenses
