"""Command-line interface for the inventory library."""

from __future__ import annotations

import re
import sys
from collections.abc import Sequence

from inventory import Inventory


_QUANTITY_PATTERN = re.compile(r"[0-9]+\Z", re.ASCII)


def _parse_arguments(argv: Sequence[str]) -> tuple[str, str, str | None, int | None]:
    if not isinstance(argv, (list, tuple)) or len(argv) < 3:
        raise ValueError("usage: --file PATH {add SKU QTY|remove SKU QTY|show}")
    if argv[0] != "--file" or not isinstance(argv[1], str) or not argv[1]:
        raise ValueError("expected --file PATH before the command")

    command = argv[2]
    if command == "show" and len(argv) == 3:
        return argv[1], command, None, None
    if command not in ("add", "remove") or len(argv) != 5:
        raise ValueError("expected add SKU QTY, remove SKU QTY, or show")

    sku, quantity_text = argv[3], argv[4]
    if not isinstance(sku, str) or not isinstance(quantity_text, str):
        raise ValueError("SKU and quantity must be strings")
    if _QUANTITY_PATTERN.fullmatch(quantity_text) is None:
        raise ValueError("quantity must be a positive ASCII base-10 integer")
    quantity = int(quantity_text)
    if quantity <= 0:
        raise ValueError("quantity must be a positive ASCII base-10 integer")
    return argv[1], command, sku, quantity


def main(argv: list[str]) -> int:
    """Run a CLI command; argv excludes the program name."""
    try:
        path, command, sku, qty = _parse_arguments(argv)
        inventory = Inventory(path)

        if command == "show":
            stock = inventory._storage.load()
            output = "".join(f"{key} {stock[key]}\n" for key in sorted(stock))
            sys.stdout.write(output)
        elif command == "add":
            assert sku is not None and qty is not None
            inventory.add(sku, qty)
        else:
            assert sku is not None and qty is not None
            inventory.remove(sku, qty)
        return 0
    except Exception as error:
        message = str(error) or error.__class__.__name__
        print(f"error: {message}", file=sys.stderr)
        return 2
