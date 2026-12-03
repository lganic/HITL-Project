"""Command-line interface for the file-backed inventory."""

import argparse
import sys

from inventory import Inventory


def _parser():
    parser = argparse.ArgumentParser(description="Track stock quantities.")
    parser.add_argument(
        "--file", default="stock.json", help="inventory JSON file (default: stock.json)"
    )
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="add stock")
    add_parser.add_argument("sku")
    add_parser.add_argument("qty", type=int)

    remove_parser = commands.add_parser("remove", help="remove stock")
    remove_parser.add_argument("sku")
    remove_parser.add_argument("qty", type=int)

    remove_parser = commands.add_parser("history", help="show stock history")
    remove_parser.add_argument("sku")

    show_parser = commands.add_parser("show", help="show stock quantities")
    show_parser.add_argument("sku", nargs="?", help="show only this SKU")
    return parser


def main(argv=None):
    """Run the CLI and return its process exit code."""
    if argv is None:
        argv = sys.argv[1:]
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exc:
        return int(exc.code)

    try:
        inventory = Inventory(args.file)
        if args.command == "add":
            qty = inventory.add(args.sku, args.qty)
            print(f"{args.sku}: {qty}")
        elif args.command == "remove":
            qty = inventory.remove(args.sku, args.qty)
            print(f"{args.sku}: {qty}")
        elif args.command == "history":
            history = inventory.history(args.sku)
            print(f"{args.sku}: {history}")
        elif args.command == "show":
            if args.sku is not None:
                print(f"{args.sku}: {inventory.quantity(args.sku)}")
            else:
                for sku in sorted(inventory._stock):
                    print(f"{sku}: {inventory.quantity(sku)}")
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
