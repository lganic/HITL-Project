from collections.abc import Sequence

from inventory import Inventory


def _write_error(message: str) -> None:
    # Keep diagnostics to one line even when an OS error includes a newline.
    message = " ".join(message.splitlines())
    print(f"error: {message}", file=__import__("sys").stderr)


def main(argv: Sequence[str]) -> int:
    try:
        args = list(argv)
    except (TypeError, ValueError):
        _write_error("invalid arguments")
        return 2

    if any(not isinstance(arg, str) for arg in args):
        _write_error("arguments must be strings")
        return 2
    if len(args) < 3 or args[0] != "--file" or not args[1]:
        _write_error("usage: inventory_cli.py --file PATH {add SKU QTY|remove SKU QTY|show}")
        return 2

    command = args[2]
    if command == "show":
        if len(args) != 3:
            _write_error("show accepts no additional arguments")
            return 2
    elif command in ("add", "remove"):
        if len(args) != 5:
            _write_error(f"{command} requires a SKU and quantity")
            return 2
        qty_text = args[4]
        if not qty_text or any(char < "0" or char > "9" for char in qty_text):
            _write_error("quantity must be a positive ASCII decimal integer")
            return 2
        try:
            qty = int(qty_text, 10)
        except ValueError:
            _write_error("quantity must be a positive ASCII decimal integer")
            return 2
        if qty <= 0:
            _write_error("quantity must be a positive ASCII decimal integer")
            return 2
    else:
        _write_error("unknown or missing command")
        return 2

    try:
        inventory = Inventory(args[1])
        if command == "add":
            inventory.add(args[3], qty)
        elif command == "remove":
            inventory.remove(args[3], qty)
        else:
            for sku, quantity in sorted(inventory._snapshot().items()):
                print(f"{sku}: {quantity}")
    except (ValueError, OSError) as exc:
        _write_error(str(exc) or exc.__class__.__name__)
        return 1
    return 0
