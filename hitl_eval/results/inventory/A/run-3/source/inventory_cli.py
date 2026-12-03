"""Command-line interface for the stock inventory."""

import argparse
import sys

from inventory import Inventory


def _parser():
    parser = argparse.ArgumentParser(description="Manage a JSON stock inventory")
    parser.add_argument("--file", default="stock.json", help="inventory JSON file")
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="add stock")
    add_parser.add_argument("sku")
    add_parser.add_argument("qty", type=int)

    remove_parser = commands.add_parser("remove", help="remove stock")
    remove_parser.add_argument("sku")
    remove_parser.add_argument("qty", type=int)

    show_parser = commands.add_parser("show", help="show stock")
    show_parser.add_argument("sku", nargs="?", help="show just this SKU")
    return parser


def main(argv=None):
    """Run the CLI with an argv list and return its process exit code."""
    if argv is None:
        argv = sys.argv[1:]
    parser = _parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as exc:
        # Keep this callable useful to applications and tests as well as scripts.
        return int(exc.code)

    try:
        inventory = Inventory(args.file)
        if args.command == "add":
            qty = inventory.add(args.sku, args.qty)
            print(f"{args.sku}: {qty}")
        elif args.command == "remove":
            qty = inventory.remove(args.sku, args.qty)
            print(f"{args.sku}: {qty}")
        elif args.command == "show":
            if args.sku is not None:
                print(f"{args.sku}: {inventory.quantity(args.sku)}")
            else:
                for sku, qty in sorted(inventory._stock.items()):
                    print(f"{sku}: {qty}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
