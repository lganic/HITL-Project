"""File-backed stock inventory."""

import json
import os
import tempfile
from pathlib import Path


class Inventory:
    """Store SKU quantities in a JSON file at ``path``.

    A missing file represents an empty inventory. Quantities must be
    non-negative integers in the file, and add/remove operations require a
    positive integer quantity.
    """

    def __init__(self, path):
        self.path = Path(path)
        self._stock = self._read()

    def _read(self):
        try:
            with self.path.open("r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return {}
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid inventory JSON in {self.path}: {exc}") from exc

        if not isinstance(data, dict):
            raise ValueError("inventory JSON must contain an object of SKU quantities")
        for sku, stock in data.items():
            if not isinstance(sku, str) or not sku:
                raise ValueError("inventory contains an invalid SKU")
            if not isinstance(stock, dict):
                raise ValueError(f"invalid data for SKU {sku!r}")
            quant = stock.get('quant')
            history = stock.get('history', [])
            if isinstance(quant, bool) or not isinstance(quant, int) or quant < 0:
                raise ValueError(f"invalid quantity for SKU {sku!r}")
            if not isinstance(history, list):
                raise ValueError(f"invalid history for SKU {sku!r}")
        return data

    @staticmethod
    def _validate_sku(sku):
        if not isinstance(sku, str) or not sku.strip():
            raise ValueError("SKU must be a non-empty string")

    @staticmethod
    def _validate_qty(qty):
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValueError("quantity must be a positive integer")

    def _save(self):
        directory = self.path.parent
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=directory,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as file:
                temp_path = Path(file.name)
                json.dump(self._stock, file, indent=2, sort_keys=True)
                file.write("\n")
            os.replace(temp_path, self.path)
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()

    def history(self, sku):

        """Returns a history for the given stock"""

        self._validate_sku(sku)
        return self._stock.get(sku, {}).get('history', [])

    def add(self, sku, qty):
        """Add ``qty`` units of ``sku`` and return its new quantity."""
        self._validate_sku(sku)
        self._validate_qty(qty)

        if sku not in self._stock:
            self._stock[sku] = {'quant': 0, 'history': []}

        self._stock[sku]['quant'] = self._stock.get(sku, {}).get('quant', 0) + qty
        self._stock[sku]['history'].append(f'add {qty}')

        self._save()
        return self._stock[sku]

    def remove(self, sku, qty):
        """Remove ``qty`` units of ``sku`` and return its new quantity."""
        self._validate_sku(sku)
        self._validate_qty(qty)
        current = self._stock.get(sku, {}).get('quant', 0)
        if qty > current:
            raise ValueError(
                f"cannot remove {qty} units of {sku!r}; only {current} in stock"
            )
        self._stock[sku]['quant'] = current - qty
        self._stock[sku]['history'].append(f'add {qty}')
        self._save()
        return self._stock[sku]

    def quantity(self, sku):
        """Return the quantity for ``sku``, or zero if it is not stocked."""
        self._validate_sku(sku)
        return self._stock.get(sku, {}).get('quant', 0)

    def low_stock(self, threshold):
        """Return a SKU-to-quantity mapping for stock at or below threshold."""
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
            raise ValueError("threshold must be a non-negative integer")
        return {
            sku: data.get('quant', 0)
            for sku, data in sorted(self._stock.items())
            if data.get('quant', 0) <= threshold
        }
