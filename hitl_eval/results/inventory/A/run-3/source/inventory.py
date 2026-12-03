"""Persistent, JSON-backed stock inventory."""

import json
import os
from pathlib import Path
import tempfile


class Inventory:
    """Store SKU quantities in a JSON file.

    Missing files start with an empty inventory. ``low_stock`` returns a
    dictionary of SKUs and quantities at or below the requested threshold.
    """

    def __init__(self, path):
        self.path = Path(path)
        self._stock = self._load()

    def _load(self):
        if not self.path.exists():
            return {}
        try:
            with self.path.open("r", encoding="utf-8") as stock_file:
                stock = json.load(stock_file)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid inventory JSON in {self.path}: {exc}") from exc

        if not isinstance(stock, dict):
            raise ValueError("Inventory file must contain a JSON object")
        for sku, qty in stock.items():
            if not isinstance(sku, str) or not sku.strip():
                raise ValueError("Inventory SKUs must be non-empty strings")
            if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
                raise ValueError(f"Invalid quantity for SKU {sku!r}")
        return stock

    @staticmethod
    def _validate_sku(sku):
        if not isinstance(sku, str) or not sku.strip():
            raise ValueError("SKU must be a non-empty string")

    @staticmethod
    def _validate_qty(qty):
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValueError("Quantity must be a positive integer")

    def _save(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=str(self.path.parent),
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as stock_file:
                temp_path = Path(stock_file.name)
                json.dump(self._stock, stock_file, indent=2, sort_keys=True)
                stock_file.write("\n")
            os.replace(temp_path, self.path)
        finally:
            if temp_path is not None and temp_path.exists():
                temp_path.unlink()

    def add(self, sku, qty):
        """Add a positive quantity and return the updated total."""
        self._validate_sku(sku)
        self._validate_qty(qty)
        self._stock[sku] = self._stock.get(sku, 0) + qty
        self._save()
        return self._stock[sku]

    def remove(self, sku, qty):
        """Remove a positive quantity, refusing to let stock go below zero."""
        self._validate_sku(sku)
        self._validate_qty(qty)
        current = self._stock.get(sku, 0)
        if qty > current:
            raise ValueError(
                f"Cannot remove {qty} of {sku!r}; only {current} in stock"
            )
        self._stock[sku] = current - qty
        self._save()
        return self._stock[sku]

    def quantity(self, sku):
        """Return the quantity for a SKU, or zero if it is not present."""
        self._validate_sku(sku)
        return self._stock.get(sku, 0)

    def low_stock(self, threshold):
        """Return a SKU-to-quantity dictionary for stock at or below threshold."""
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
            raise ValueError("Threshold must be a non-negative integer")
        return {
            sku: qty
            for sku, qty in sorted(self._stock.items())
            if qty <= threshold
        }
