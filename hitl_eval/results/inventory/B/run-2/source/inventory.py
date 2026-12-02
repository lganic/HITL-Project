"""Public inventory operations backed by JSON storage."""

from __future__ import annotations

import os

from inventory_storage import InventoryStorage, JsonInventoryStorage


class Inventory:
    """Manage stock stored in a JSON file."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self._storage: InventoryStorage = JsonInventoryStorage(path)

    @staticmethod
    def _validate_sku_and_quantity(sku: str, qty: int) -> None:
        if not isinstance(sku, str) or not sku:
            raise ValueError("SKU must be a nonempty string")
        if isinstance(qty, bool) or not isinstance(qty, int) or qty <= 0:
            raise ValueError("quantity must be a positive integer")

    def add(self, sku: str, qty: int) -> None:
        self._validate_sku_and_quantity(sku, qty)
        stock = self._storage.load()
        stock[sku] = stock.get(sku, 0) + qty
        self._storage.save(stock)

    def remove(self, sku: str, qty: int) -> None:
        self._validate_sku_and_quantity(sku, qty)
        stock = self._storage.load()
        available = stock.get(sku, 0)
        if qty > available:
            raise ValueError(f"insufficient stock for SKU {sku!r}")

        remaining = available - qty
        if remaining:
            stock[sku] = remaining
        else:
            stock.pop(sku, None)
        self._storage.save(stock)

    def quantity(self, sku: str) -> int:
        return self._storage.load().get(sku, 0)

    def low_stock(self, threshold: int) -> dict[str, int]:
        if isinstance(threshold, bool) or not isinstance(threshold, int):
            raise ValueError("threshold must be an integer")
        stock = self._storage.load()
        if threshold < 0:
            return {}
        return {sku: qty for sku, qty in stock.items() if qty <= threshold}
