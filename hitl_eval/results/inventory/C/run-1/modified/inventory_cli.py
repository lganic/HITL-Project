# 
import sys

from inventory import Inventory


def _parse_quantity(value):
    if not isinstance(value, str) or not value or any(
        char < "0" or char > "9" for char in value
    ):
        raise ValueError("quantity must contain only base-10 digits")

    quantity = int(value, 10)

    if quantity <= 0:
        raise ValueError("quantity must be positive")

    return quantity


def main(argv):
    try:
        if len(argv) < 3 or argv[0] != "--file":
            raise ValueError("invalid arguments")

        path = argv[1]
        command = argv[2]

        if command == "show":
            if len(argv) != 3:
                raise ValueError("invalid arguments")

            inventory = Inventory(path)

            output = "".join(
                f"{sku} {quantity}\n"
                for sku, quantity in sorted(inventory._items.items())
            )

            if output:
                sys.stdout.write(output)

            return 0

        if command == "history":
            if len(argv) != 4:
                raise ValueError("invalid arguments")

            inventory = Inventory(path)
            sku = argv[3]

            for action, quantity in inventory.history(sku):
                sys.stdout.write(f"{action} {quantity}\n")

            return 0

        if command not in ("add", "remove") or len(argv) != 5:
            raise ValueError("invalid arguments")

        sku = argv[3]
        quantity = _parse_quantity(argv[4])
        inventory = Inventory(path)

        if command == "add":
            inventory.add(sku, quantity)
        else:
            inventory.remove(sku, quantity)

        return 0

    except Exception as exc:
        message = " ".join(str(exc).splitlines())
        sys.stderr.write(f"error: {message}\n")
        return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
