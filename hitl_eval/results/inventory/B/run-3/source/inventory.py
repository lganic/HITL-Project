import json
import os
import tempfile
from pathlib import Path


def _canonical_json(stock):
    return json.dumps(stock, indent=2, sort_keys=True) + "\n"


def _validate_sku(sku):
    if not isinstance(sku, str) or not sku:
        raise ValueError("sku must be a nonempty string")


def _validate_positive_integer(value, name="qty"):
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise ValueError(f"{name} must be a positive integer")


class Inventory:
    def __init__(self, path):
        self._path = Path(path)
        if not self._path.exists():
            self._stock = {}
            self._persist(self._stock)
            return

        with self._path.open("r", encoding="utf-8") as inventory_file:
            stock = json.load(inventory_file)
        self._validate_contents(stock)
        self._stock = stock

    @staticmethod
    def _validate_contents(stock):
        if not isinstance(stock, dict):
            raise ValueError("inventory must be a JSON object")
        for sku, quantity in stock.items():
            if not isinstance(sku, str) or not sku:
                raise ValueError("inventory SKUs must be nonempty strings")
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                raise ValueError("inventory quantities must be nonnegative integers")

    def _persist(self, stock):
        descriptor, temporary_path = tempfile.mkstemp(
            prefix=f".{self._path.name}.", suffix=".tmp", dir=str(self._path.parent)
        )
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8", newline="\n") as temporary_file:
                temporary_file.write(_canonical_json(stock))
            os.replace(temporary_path, self._path)
        except BaseException:
            try:
                os.unlink(temporary_path)
            except FileNotFoundError:
                pass
            raise

    def add(self, sku, qty):
        _validate_sku(sku)
        _validate_positive_integer(qty)
        updated = self._stock.copy()
        updated[sku] = updated.get(sku, 0) + qty
        self._persist(updated)
        self._stock = updated
        return updated[sku]

    def remove(self, sku, qty):
        _validate_sku(sku)
        _validate_positive_integer(qty)
        current = self._stock.get(sku, 0)
        if current < qty:
            raise ValueError("insufficient stock")
        updated = self._stock.copy()
        updated[sku] = current - qty
        self._persist(updated)
        self._stock = updated
        return updated[sku]

    def quantity(self, sku):
        _validate_sku(sku)
        return self._stock.get(sku, 0)

    def low_stock(self, threshold):
        if isinstance(threshold, bool) or not isinstance(threshold, int) or threshold < 0:
            raise ValueError("threshold must be a nonnegative integer")
        return {
            sku: quantity
            for sku, quantity in self._stock.items()
            if quantity <= threshold
        }

    def _snapshot(self):
        return self._stock.copy()
