"""Persistent JSON-backed stock inventory."""

import json
import os
import tempfile
from pathlib import Path


_MISSING = object()


def _normalize_sku(sku):
    if not isinstance(sku, str):
        raise TypeError("SKU must be a string")
    normalized = sku.strip().upper()
    if not normalized:
        raise ValueError("SKU must not be empty")
    return normalized


def _validate_quantity(qty):
    if isinstance(qty, bool) or not isinstance(qty, int):
        raise TypeError("quantity must be an integer")
    if qty <= 0:
        raise ValueError("quantity must be greater than zero")
    return qty


class Inventory:
    """Store SKU quantities in a JSON file, saving each change immediately."""

    def __init__(self, path):
        self.path = Path(path)
        self._stock = {}

        try:
            with self.path.open("r", encoding="utf-8") as stock_file:
                data = json.load(stock_file)
        except FileNotFoundError:
            # A missing inventory is empty, but is not created until a change.
            return
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("could not read inventory file: {}".format(exc)) from exc

        if not isinstance(data, dict):
            raise ValueError("inventory file must contain a JSON object")

        loaded = {}
        try:
            for sku, qty in data.items():
                normalized = _normalize_sku(sku)
                if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
                    raise ValueError("inventory quantities must be non-negative integers")
                if normalized in loaded:
                    raise ValueError("inventory contains duplicate SKUs after normalization")
                loaded[normalized] = qty
        except (TypeError, ValueError) as exc:
            raise ValueError("invalid inventory file: {}".format(exc)) from exc
        self._stock = loaded

    def _save(self, stock):
        """Atomically write a candidate inventory without changing in-memory state."""
        parent = self.path.parent
        fd, temporary_path = tempfile.mkstemp(
            prefix="." + (self.path.name or "inventory") + ".",
            suffix=".tmp",
            dir=str(parent),
            text=True,
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stock_file:
                json.dump(stock, stock_file, sort_keys=True)
                stock_file.write("\n")
                stock_file.flush()
                os.fsync(stock_file.fileno())
            os.replace(temporary_path, self.path)
        except BaseException:
            try:
                os.unlink(temporary_path)
            except OSError:
                pass
            raise

    def add(self, sku, qty):
        """Add a positive integer quantity of an SKU."""
        qty = _validate_quantity(qty)
        sku = _normalize_sku(sku)
        updated = self._stock.copy()
        updated[sku] = updated.get(sku, 0) + qty
        self._save(updated)
        self._stock = updated

    def remove(self, sku, qty):
        """Remove a positive integer quantity, refusing to go below zero."""
        qty = _validate_quantity(qty)
        sku = _normalize_sku(sku)
        if sku not in self._stock:
            raise KeyError(sku)
        if qty > self._stock[sku]:
            raise ValueError("cannot remove more than is in stock")

        updated = self._stock.copy()
        updated[sku] -= qty
        self._save(updated)
        self._stock = updated

    def quantity(self, sku):
        """Return the quantity for an SKU, or zero if it has never been added."""
        return self._stock.get(_normalize_sku(sku), 0)

    def low_stock(self, threshold):
        """Return (SKU, quantity) pairs strictly below threshold, in stable order."""
        threshold = _validate_quantity(threshold)
        return sorted(
            ((sku, qty) for sku, qty in self._stock.items() if qty < threshold),
            key=lambda item: (item[1], item[0]),
        )
