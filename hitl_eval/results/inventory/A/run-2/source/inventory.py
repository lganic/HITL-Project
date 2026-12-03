"""Persistent JSON-backed stock inventory."""

import json
import os
import tempfile
from pathlib import Path


class Inventory:
    """Store stock quantities in a JSON file keyed by SKU.

    Missing inventories are created automatically. Quantities must be
    non-negative integers in storage and positive integers for changes.
    Removing the last units leaves the SKU in the inventory with quantity 0.
    """

    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self._write({})
        self._stock = self._read()

    @staticmethod
    def _validate_sku(sku):
        if not isinstance(sku, str) or not sku:
            raise ValueError("sku must be a non-empty string")

    @staticmethod
    def _validate_qty(qty):
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValueError("qty must be a positive integer")

    def _read(self):
        try:
            with self.path.open("r", encoding="utf-8") as file:
                stock = json.load(file)
        except json.JSONDecodeError as exc:
            raise ValueError(f"invalid inventory JSON in {self.path}: {exc}") from exc

        if not isinstance(stock, dict):
            raise ValueError("inventory JSON must contain an object of SKU quantities")
        for sku, qty in stock.items():
            if not isinstance(sku, str) or isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
                raise ValueError("inventory must map SKU strings to non-negative integers")
        return stock

    def _write(self, stock):
        # Replace atomically so an interrupted write does not leave partial JSON.
        fd, temporary_path = tempfile.mkstemp(prefix=f".{self.path.name}.", dir=self.path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                json.dump(stock, file, indent=2, sort_keys=True)
                file.write("\n")
            os.replace(temporary_path, self.path)
        except Exception:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
            raise

    def add(self, sku, qty):
        """Add ``qty`` units of ``sku`` and return its new quantity."""
        self._validate_sku(sku)
        self._validate_qty(qty)
        updated = dict(self._stock)
        updated[sku] = updated.get(sku, 0) + qty
        self._write(updated)
        self._stock = updated
        return updated[sku]

    def remove(self, sku, qty):
        """Remove ``qty`` units of ``sku`` and return its new quantity.

        Raises ValueError if the SKU does not have enough stock.
        """
        self._validate_sku(sku)
        self._validate_qty(qty)
        current = self._stock.get(sku, 0)
        if qty > current:
            raise ValueError(f"not enough stock for {sku!r}: have {current}, requested {qty}")
        updated = dict(self._stock)
        updated[sku] = current - qty
        self._write(updated)
        self._stock = updated
        return updated[sku]

    def quantity(self, sku):
        """Return the quantity for ``sku``, or 0 if it is not present."""
        self._validate_sku(sku)
        return self._stock.get(sku, 0)

    def low_stock(self, threshold):
        """Return a dictionary of SKUs whose quantity is below ``threshold``."""
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
            raise ValueError("threshold must be a non-negative integer")
        return {sku: qty for sku, qty in self._stock.items() if qty < threshold}
