"""Persistent, JSON-backed stock inventory."""

import json
import os
import tempfile


class Inventory:
    def __init__(self, path):
        self.path = os.fspath(path)
        self._stock = {}
        try:
            with open(self.path, "r", encoding="utf-8") as stream:
                data = json.load(
                    stream,
                    object_pairs_hook=self._unique_object,
                    parse_constant=self._reject_constant,
                )
            self._stock = self._validate_file_data(data)
        except FileNotFoundError:
            # A missing file is an empty inventory; do not create it yet.
            pass
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as exc:
            raise ValueError("Unable to read a valid inventory file") from exc

    @staticmethod
    def _unique_object(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = value
        return result

    @staticmethod
    def _reject_constant(value):
        raise ValueError("Invalid JSON number")

    @classmethod
    def _validate_file_data(cls, data):
        if not isinstance(data, dict):
            raise ValueError("Inventory data must be a JSON object")
        stock = {}
        for sku, qty in data.items():
            if not isinstance(sku, str):
                raise ValueError("Inventory SKUs must be strings")
            canonical = cls._normalize_sku(sku)
            if canonical in stock:
                raise ValueError("Duplicate SKU")
            if isinstance(qty, bool) or not isinstance(qty, int) or qty < 0:
                raise ValueError("Inventory quantities must be non-negative integers")
            stock[canonical] = qty
        return stock

    @staticmethod
    def _normalize_sku(sku):
        if not isinstance(sku, str):
            raise TypeError("SKU must be a string")
        canonical = sku.strip().upper()
        if not canonical:
            raise ValueError("SKU cannot be empty")
        return canonical

    @staticmethod
    def _validate_quantity(qty):
        if isinstance(qty, bool) or not isinstance(qty, int):
            raise TypeError("Quantity must be an integer")
        if qty <= 0:
            raise ValueError("Quantity must be greater than zero")

    def _save(self):
        directory = os.path.dirname(os.path.abspath(self.path))
        prefix = "." + (os.path.basename(self.path) or "inventory") + "."
        fd, temp_path = tempfile.mkstemp(prefix=prefix, suffix=".tmp", dir=directory)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(self._stock, stream, sort_keys=True, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temp_path, self.path)
        except BaseException:
            try:
                os.unlink(temp_path)
            except OSError:
                pass
            raise

    def add(self, sku, qty):
        canonical = self._normalize_sku(sku)
        self._validate_quantity(qty)
        old_qty = self._stock.get(canonical)
        self._stock[canonical] = (old_qty or 0) + qty
        try:
            self._save()
        except BaseException:
            if old_qty is None:
                del self._stock[canonical]
            else:
                self._stock[canonical] = old_qty
            raise

    def remove(self, sku, qty):
        canonical = self._normalize_sku(sku)
        self._validate_quantity(qty)
        if canonical not in self._stock:
            raise KeyError(canonical)
        old_qty = self._stock[canonical]
        if qty > old_qty:
            raise ValueError("Cannot remove more stock than is available")
        self._stock[canonical] = old_qty - qty
        try:
            self._save()
        except BaseException:
            self._stock[canonical] = old_qty
            raise

    def quantity(self, sku):
        return self._stock.get(self._normalize_sku(sku), 0)

    def low_stock(self, threshold):
        if isinstance(threshold, bool) or not isinstance(threshold, int):
            raise TypeError("Threshold must be an integer")
        return sorted(
            ((sku, qty) for sku, qty in self._stock.items() if qty < threshold),
            key=lambda item: (item[1], item[0]),
        )
