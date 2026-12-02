"""JSON-backed persistence for inventory stock."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Mapping, Protocol


class InventoryStorage(Protocol):
    """Storage boundary used by the inventory library."""

    def load(self) -> dict[str, int]:
        """Load and return all stock entries."""
        ...

    def save(self, stock: Mapping[str, int]) -> None:
        """Persist all stock entries."""
        ...


class JsonInventoryStorage:
    """Persist stock as a validated UTF-8 JSON object."""

    def __init__(self, path: str | os.PathLike[str]) -> None:
        self.path = Path(path)

    def load(self) -> dict[str, int]:
        try:
            with self.path.open("r", encoding="utf-8") as inventory_file:
                data = json.load(inventory_file)
        except FileNotFoundError:
            return {}

        if not isinstance(data, dict):
            raise ValueError("inventory JSON root must be an object")

        stock: dict[str, int] = {}
        for sku, quantity in data.items():
            if not isinstance(sku, str) or not sku:
                raise ValueError("inventory SKU keys must be nonempty strings")
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                raise ValueError("inventory quantities must be nonnegative integers")
            stock[sku] = quantity
        return stock

    def save(self, stock: Mapping[str, int]) -> None:
        validated: dict[str, int] = {}
        for sku, quantity in stock.items():
            if not isinstance(sku, str) or not sku:
                raise ValueError("inventory SKU keys must be nonempty strings")
            if isinstance(quantity, bool) or not isinstance(quantity, int) or quantity < 0:
                raise ValueError("inventory quantities must be nonnegative integers")
            validated[sku] = quantity

        serialized = json.dumps(
            validated,
            ensure_ascii=False,
            indent=2,
            sort_keys=True,
        ) + "\n"

        temporary_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as temporary_file:
                temporary_path = temporary_file.name
                temporary_file.write(serialized)
            os.replace(temporary_path, self.path)
            temporary_path = None
        finally:
            if temporary_path is not None:
                try:
                    os.unlink(temporary_path)
                except FileNotFoundError:
                    pass
