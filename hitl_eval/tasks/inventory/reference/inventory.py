"""Stock levels keyed by normalised SKU, saved to disk after every change."""
from storage import load, save


def normalize_sku(sku):
    if not isinstance(sku, str) or not sku.strip():
        raise ValueError("SKU must be a non-empty string")
    return sku.strip().upper()


def check_quantity(qty):
    if type(qty) is not int:
        raise TypeError("quantity must be an integer")
    if qty <= 0:
        raise ValueError("quantity must be positive")
    return qty


class Inventory:
    def __init__(self, path):
        self.path = path
        self._stock = load(path)

    def add(self, sku, qty):
        sku, qty = normalize_sku(sku), check_quantity(qty)
        self._stock[sku] = self._stock.get(sku, 0) + qty
        save(self.path, self._stock)

    def remove(self, sku, qty):
        sku, qty = normalize_sku(sku), check_quantity(qty)
        if sku not in self._stock:
            raise KeyError(sku)
        if qty > self._stock[sku]:
            raise ValueError(f"only {self._stock[sku]} of {sku} in stock")
        self._stock[sku] -= qty
        save(self.path, self._stock)

    def quantity(self, sku):
        return self._stock.get(normalize_sku(sku), 0)

    def low_stock(self, threshold):
        return sorted(((s, q) for s, q in self._stock.items() if q < threshold), key=lambda item: (item[1], item[0]))

    def items(self):
        return sorted(self._stock.items())
