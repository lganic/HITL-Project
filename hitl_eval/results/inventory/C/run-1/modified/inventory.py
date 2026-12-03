# 
import json
import os
import tempfile
from pathlib import Path


def _normalize_sku(sku):
    if not isinstance(sku, str):
        raise TypeError("SKU must be a string")
    normalized = sku.strip().upper()
    if not normalized:
        raise ValueError("SKU must not be empty")
    return normalized


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON object key")
        result[key] = value
    return result


def _integer_value(value, name):
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError(f"{name} must be an integer")
    return int(value)


class Inventory:
    def __init__(self, path):
        self._path = Path(path)
        self._items, self._history = self._load()

    def _load(self):
        try:
            text = self._path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return {}, {}
        except (OSError, UnicodeError) as exc:
            raise ValueError("inventory file is unreadable") from exc

        try:
            data = json.loads(text, object_pairs_hook=_unique_object)
        except (ValueError, RecursionError) as exc:
            raise ValueError("inventory file contains invalid JSON") from exc

        if not isinstance(data, dict):
            raise ValueError("inventory JSON root must be an object")

        # Support both old and new inventory files.
        if set(data) == {"items", "history"} and isinstance(data["items"], dict):
            stock_data = data["items"]
            history_data = data["history"]
        else:
            stock_data = data
            history_data = {}

        items = {}

        for raw_sku, quantity in stock_data.items():
            try:
                sku = _normalize_sku(raw_sku)
            except (TypeError, ValueError) as exc:
                raise ValueError("inventory contains an invalid SKU") from exc

            if sku in items:
                raise ValueError("inventory contains SKUs that collide after normalization")

            if type(quantity) is not int or quantity < 0:
                raise ValueError("inventory quantities must be nonnegative integers")

            items[sku] = quantity

        if not isinstance(history_data, dict):
            raise ValueError("invalid inventory history")

        history = {}

        for raw_sku, entries in history_data.items():
            sku = _normalize_sku(raw_sku)

            if sku in history or sku not in items:
                raise ValueError("invalid history SKU")

            if not isinstance(entries, list):
                raise ValueError("invalid history entries")

            history[sku] = []

            for entry in entries:
                if not isinstance(entry, list) or len(entry) != 2:
                    raise ValueError("invalid history entry")

                action, qty = entry

                if action not in ("add", "remove"):
                    raise ValueError("invalid history action")

                if type(qty) is not int or qty <= 0:
                    raise ValueError("invalid history quantity")

                history[sku].append((action, qty))

        return items, history

    @staticmethod
    def _validate_quantity(qty):
        quantity = _integer_value(qty, "quantity")
        if quantity <= 0:
            raise ValueError("quantity must be positive")
        return quantity

    def _save(self, candidate, history):
        temp_path = None

        data = {
            "items": candidate,
            "history": history
        }

        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=str(self._path.parent),
                prefix=f".{self._path.name}.",
                suffix=".tmp",
                delete=False,
            ) as stream:
                temp_path = Path(stream.name)
                json.dump(data, stream)
                stream.flush()

            os.replace(temp_path, self._path)
            temp_path = None

        finally:
            if temp_path is not None:
                try:
                    temp_path.unlink()
                except OSError:
                    pass

    def add(self, sku, qty):
        normalized = _normalize_sku(sku)
        quantity = self._validate_quantity(qty)

        candidate = self._items.copy()
        candidate[normalized] = candidate.get(normalized, 0) + quantity

        history = {
            key: entries.copy()
            for key, entries in self._history.items()
        }

        history.setdefault(normalized, []).append(("add", quantity))

        self._save(candidate, history)

        self._items = candidate
        self._history = history

    def remove(self, sku, qty):
        normalized = _normalize_sku(sku)
        quantity = self._validate_quantity(qty)

        if normalized not in self._items:
            raise KeyError(normalized)

        available = self._items[normalized]

        if quantity > available:
            raise ValueError("cannot remove more stock than is available")

        candidate = self._items.copy()
        candidate[normalized] = available - quantity

        history = {
            key: entries.copy()
            for key, entries in self._history.items()
        }

        history.setdefault(normalized, []).append(("remove", quantity))

        self._save(candidate, history)

        self._items = candidate
        self._history = history

    def quantity(self, sku):
        return self._items.get(_normalize_sku(sku), 0)

    def history(self, sku):
        normalized = _normalize_sku(sku)
        return self._history.get(normalized, []).copy()

    def low_stock(self, threshold):
        threshold = _integer_value(threshold, "threshold")

        if threshold < 0:
            raise ValueError("threshold must be nonnegative")

        return sorted(
            (
                (sku, quantity)
                for sku, quantity in self._items.items()
                if quantity < threshold
            ),
            key=lambda entry: (entry[1], entry[0]),
        )
