"""Command-line interface for the JSON stock inventory."""

import argparse
import sys

from inventory import Inventory


def _parser():
    parser = argparse.ArgumentParser(description="Manage stock in a JSON inventory file")
    parser.add_argument("--file", required=True, help="path to the inventory JSON file")
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="add stock")
    add_parser.add_argument("sku")
    add_parser.add_argument("qty", type=int)

    remove_parser = commands.add_parser("remove", help="remove stock")
    remove_parser.add_argument("sku")
    remove_parser.add_argument("qty", type=int)

    show_parser = commands.add_parser("show", help="show one SKU or all stock")
    show_parser.add_argument("sku", nargs="?", help="SKU to show (omit to show all)")
    return parser


def main(argv):
    """Run the CLI with an argument list and return its process exit code."""
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        # Keep this function easy to call from other Python code while
        # retaining argparse's normal help and usage output.
        return int(exc.code)

    try:
        inventory = Inventory(args.file)
        if args.command == "add":
            inventory.add(args.sku, args.qty)
        elif args.command == "remove":
            inventory.remove(args.sku, args.qty)
        elif args.command == "show":
            if args.sku is not None:
                print(f"{args.sku}: {inventory.quantity(args.sku)}")
            else:
                for sku, qty in sorted(inventory._stock.items()):
                    print(f"{sku}: {qty}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
