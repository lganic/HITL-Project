"""Persistent JSON-backed stock inventory."""

import json
import os
import tempfile


class Inventory:
    """Store SKU quantities in a JSON file, saving each successful change."""

    def __init__(self, path):
        self.path = os.fspath(path)
        self._stock = {}

        try:
            with open(self.path, "r", encoding="utf-8") as file:
                data = json.load(file)
        except FileNotFoundError:
            return
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise ValueError("Could not read inventory file: {}".format(exc)) from exc

        if not isinstance(data, dict):
            raise ValueError("Inventory file must contain a JSON object")

        for sku, qty in data.items():
            if not isinstance(sku, str):
                raise ValueError("Inventory file contains an invalid SKU")
            if not isinstance(qty, int) or isinstance(qty, bool) or qty < 0:
                raise ValueError("Inventory file contains an invalid quantity")
            normalized = self._normalize_sku(sku)
            if normalized in self._stock:
                raise ValueError("Inventory file contains duplicate SKUs")
            self._stock[normalized] = qty

    @staticmethod
    def _normalize_sku(sku):
        if not isinstance(sku, str):
            raise TypeError("SKU must be a string")
        return sku.strip().upper()

    @staticmethod
    def _validate_quantity(qty):
        if not isinstance(qty, int) or isinstance(qty, bool):
            raise TypeError("Quantity must be an integer")
        if qty <= 0:
            raise ValueError("Quantity must be greater than zero")

    @staticmethod
    def _validate_threshold(threshold):
        if not isinstance(threshold, int) or isinstance(threshold, bool):
            raise TypeError("Threshold must be an integer")

    def _save(self, stock):
        """Atomically replace the file so failed writes preserve its contents."""
        directory = os.path.dirname(os.path.abspath(self.path))
        temp_path = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", dir=directory, delete=False
            ) as file:
                temp_path = file.name
                json.dump(stock, file, sort_keys=True, indent=2)
                file.write("\n")
            os.replace(temp_path, self.path)
        finally:
            if temp_path is not None and os.path.exists(temp_path):
                os.unlink(temp_path)

    def add(self, sku, qty):
        """Add a positive integer quantity of an SKU."""
        normalized = self._normalize_sku(sku)
        self._validate_quantity(qty)
        updated = self._stock.copy()
        updated[normalized] = updated.get(normalized, 0) + qty
        self._save(updated)
        self._stock = updated

    def remove(self, sku, qty):
        """Remove a positive integer quantity, without allowing negative stock."""
        normalized = self._normalize_sku(sku)
        self._validate_quantity(qty)
        if normalized not in self._stock:
            raise KeyError(normalized)
        if qty > self._stock[normalized]:
            raise ValueError("Cannot remove more stock than is available")

        updated = self._stock.copy()
        updated[normalized] -= qty
        self._save(updated)
        self._stock = updated

    def quantity(self, sku):
        """Return the quantity for an SKU, or zero if it is not recorded."""
        return self._stock.get(self._normalize_sku(sku), 0)

    def low_stock(self, threshold):
        """Return recorded SKUs with quantities strictly below threshold."""
        self._validate_threshold(threshold)
        return sorted(
            ((sku, qty) for sku, qty in self._stock.items() if qty < threshold),
            key=lambda item: (item[1], item[0]),
        )

    def items(self):
        """Return all recorded SKU and quantity pairs, sorted by SKU."""
        return sorted(self._stock.items())
