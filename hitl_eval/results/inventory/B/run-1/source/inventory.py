import json
from pathlib import Path
from typing import Any


class Inventory:
    def __init__(self, path: Any):
        self._path = Path(path)
        self._stock: dict[str, int] = self._load()

    def _load(self) -> dict[str, int]:
        try:
            with self._path.open("r", encoding="utf-8") as inventory_file:
                data = json.load(inventory_file)
        except FileNotFoundError:
            return {}
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"Invalid inventory file: {exc}") from exc

        if not isinstance(data, dict):
            raise ValueError("Invalid inventory file: expected a JSON object")

        for sku, quantity in data.items():
            if not isinstance(sku, str) or not sku:
                raise ValueError("Invalid inventory file: SKUs must be nonempty strings")
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                raise ValueError("Invalid inventory file: quantities must be nonnegative integers")
        return data

    @staticmethod
    def _validate_sku(sku: Any) -> None:
        if not isinstance(sku, str) or not sku:
            raise ValueError("SKU must be a nonempty string")

    @staticmethod
    def _validate_integer(value: Any, name: str, *, positive: bool = False) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError(f"{name} must be an integer")
        if value < (1 if positive else 0):
            qualifier = "positive" if positive else "nonnegative"
            raise ValueError(f"{name} must be {qualifier}")

    def _save(self, stock: dict[str, int]) -> None:
        with self._path.open("w", encoding="utf-8") as inventory_file:
            json.dump(stock, inventory_file, ensure_ascii=False)
            inventory_file.write("\n")

    def add(self, sku: str, qty: int) -> None:
        self._validate_sku(sku)
        self._validate_integer(qty, "quantity", positive=True)
        updated = self._stock.copy()
        updated[sku] = updated.get(sku, 0) + qty
        self._save(updated)
        self._stock = updated

    def remove(self, sku: str, qty: int) -> None:
        self._validate_sku(sku)
        self._validate_integer(qty, "quantity", positive=True)
        current = self._stock.get(sku, 0)
        if qty > current:
            raise ValueError("Insufficient stock")
        updated = self._stock.copy()
        updated[sku] = current - qty
        self._save(updated)
        self._stock = updated

    def quantity(self, sku: str) -> int:
        self._validate_sku(sku)
        return self._stock.get(sku, 0)

    def low_stock(self, threshold: int) -> dict[str, int]:
        self._validate_integer(threshold, "threshold")
        return {sku: qty for sku, qty in self._stock.items() if qty <= threshold}

    def _snapshot(self) -> dict[str, int]:
        return self._stock.copy()
