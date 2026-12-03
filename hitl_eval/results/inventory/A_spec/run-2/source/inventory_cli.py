"""Command-line interface for the JSON-backed stock inventory."""

import re
import sys

from inventory import Inventory


_INTEGER = re.compile(r"[+-]?[0-9]+\Z")


def _parse_arguments(argv):
    args = list(argv)
    file_path = None
    remaining = []
    index = 0

    while index < len(args):
        token = args[index]
        if token == "--file":
            if file_path is not None:
                raise ValueError("--file may only be specified once")
            if index + 1 >= len(args):
                raise ValueError("--file requires a path")
            file_path = args[index + 1]
            index += 2
        elif token.startswith("--file="):
            if file_path is not None:
                raise ValueError("--file may only be specified once")
            file_path = token[len("--file="):]
            if not file_path:
                raise ValueError("--file requires a path")
            index += 1
        else:
            remaining.append(token)
            index += 1

    if file_path is None:
        raise ValueError("--file is required")
    if not remaining:
        raise ValueError("expected a command: add, remove, or show")
    return file_path, remaining


def _parse_quantity(value):
    if not _INTEGER.fullmatch(value):
        raise ValueError("quantity must be an integer")
    return int(value)


def main(argv):
    """Run the CLI using argv (excluding the executable name); return an exit code."""
    try:
        file_path, args = _parse_arguments(argv)
        command = args[0]

        if command == "show":
            if len(args) != 1:
                raise ValueError("show takes no arguments")
            inventory = Inventory(file_path)
            for sku in sorted(inventory._stock):
                print("{} {}".format(sku, inventory.quantity(sku)))
            return 0

        if command not in ("add", "remove"):
            raise ValueError("unknown command: {}".format(command))
        if len(args) != 3:
            raise ValueError("{} requires an SKU and a quantity".format(command))

        sku = args[1]
        qty = _parse_quantity(args[2])
        inventory = Inventory(file_path)
        if command == "add":
            inventory.add(sku, qty)
        else:
            inventory.remove(sku, qty)
        return 0
    except (ValueError, TypeError, KeyError, OSError) as exc:
        message = str(exc).replace("\r", " ").replace("\n", " ")
        sys.stderr.write("Error: {}\n".format(message))
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
