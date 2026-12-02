"""Command-line front end: --file PATH add|remove SKU QTY, show, or history SKU."""
import argparse
import sys

from inventory import Inventory


def build_parser():
    parser = argparse.ArgumentParser(prog="inventory")
    parser.add_argument("--file", default="inventory.json")
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("add", "remove"):
        command = commands.add_parser(name)
        command.add_argument("sku")
        command.add_argument("qty")
    commands.add_parser("show")
    commands.add_parser("history").add_argument("sku")
    return parser


def parse_quantity(text):
    try:
        return int(text)
    except ValueError:
        raise ValueError(f"quantity must be a whole number, got {text!r}") from None


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        inventory = Inventory(args.file)
        if args.command == "add":
            inventory.add(args.sku, parse_quantity(args.qty))
        elif args.command == "remove":
            inventory.remove(args.sku, parse_quantity(args.qty))
        elif args.command == "history":
            for action, qty in inventory.history(args.sku):
                print(f"{action} {qty}")
        else:
            for sku, qty in inventory.items():
                print(f"{sku} {qty}")
    except KeyError as exc:
        print(f"error: unknown SKU {exc.args[0]}", file=sys.stderr)
        return 1
    except (ValueError, TypeError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
