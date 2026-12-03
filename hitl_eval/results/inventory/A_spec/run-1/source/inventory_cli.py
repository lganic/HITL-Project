"""Command-line interface for the stock inventory."""

import sys

from inventory import Inventory


def _parse_args(argv):
    args = list(argv)
    file_path = None
    remaining = []
    index = 0
    while index < len(args):
        arg = args[index]
        if arg == "--file":
            if file_path is not None or index + 1 >= len(args):
                raise ValueError("--file requires one path and may be specified only once")
            file_path = args[index + 1]
            index += 2
        elif arg.startswith("--file="):
            if file_path is not None:
                raise ValueError("--file may be specified only once")
            file_path = arg[len("--file="):]
            if not file_path:
                raise ValueError("--file requires a path")
            index += 1
        else:
            remaining.append(arg)
            index += 1

    if file_path is None:
        raise ValueError("Missing required --file path")
    if not remaining:
        raise ValueError("Missing command (add, remove, or show)")
    command = remaining[0]
    if command == "show":
        if len(remaining) != 1:
            raise ValueError("Usage: show")
        return file_path, command, None, None
    if command not in ("add", "remove"):
        raise ValueError("Unknown command: {}".format(command))
    if len(remaining) != 3:
        raise ValueError("Usage: {} SKU QTY".format(command))
    try:
        qty = int(remaining[2])
    except (TypeError, ValueError):
        raise TypeError("Quantity must be an integer") from None
    return file_path, command, remaining[1], qty


def main(argv):
    """Run the CLI and return its process exit code."""
    try:
        file_path, command, sku, qty = _parse_args(argv)
        inventory = Inventory(file_path)
        if command == "add":
            inventory.add(sku, qty)
        elif command == "remove":
            inventory.remove(sku, qty)
        else:
            for shown_sku in sorted(inventory._stock):
                print("{} {}".format(shown_sku, inventory._stock[shown_sku]))
        return 0
    except (TypeError, ValueError, KeyError, OSError) as exc:
        message = str(exc).strip().splitlines()
        print(message[0] if message and message[0] else exc.__class__.__name__, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
