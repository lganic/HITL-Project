import re
import sys

from inventory import Inventory, _canonical_json


_USAGE = "usage: --file PATH (add SKU QTY | remove SKU QTY | show)"


def _error(message):
    print(message, file=sys.stderr)
    return 2


def main(argv):
    if not isinstance(argv, (list, tuple)) or any(not isinstance(arg, str) for arg in argv):
        return _error(_USAGE)
    if len(argv) < 3 or argv[0] != "--file" or not argv[1]:
        return _error(_USAGE)

    path = argv[1]
    command = argv[2]
    if command == "show" and len(argv) == 3:
        pass
    elif command in ("add", "remove") and len(argv) == 5:
        sku, quantity_text = argv[3], argv[4]
        if not sku or re.fullmatch(r"[0-9]+", quantity_text) is None:
            return _error("SKU must be nonempty and QTY must be a positive base-10 integer")
        try:
            quantity = int(quantity_text, 10)
        except ValueError:
            return _error("QTY must be a positive base-10 integer")
        if quantity <= 0:
            return _error("QTY must be a positive base-10 integer")
    else:
        return _error(_USAGE)

    try:
        inventory = Inventory(path)
        if command == "add":
            inventory.add(sku, quantity)
        elif command == "remove":
            inventory.remove(sku, quantity)
        else:
            sys.stdout.write(_canonical_json(inventory._snapshot()))
    except (OSError, ValueError, TypeError) as error:
        return _error(str(error) or "inventory operation failed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
