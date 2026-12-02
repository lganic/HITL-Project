"""Command-line interface for the stock inventory."""

import argparse
import sys

from inventory import Inventory


class _ArgumentError(Exception):
    pass


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        raise _ArgumentError(message)


def _parser():
    parser = _Parser(description="Track stock quantities")
    parser.add_argument("--file", required=True, help="inventory JSON file")
    commands = parser.add_subparsers(dest="command", required=True)

    add_parser = commands.add_parser("add", help="add stock")
    add_parser.add_argument("sku")
    add_parser.add_argument("qty")

    remove_parser = commands.add_parser("remove", help="remove stock")
    remove_parser.add_argument("sku")
    remove_parser.add_argument("qty")

    commands.add_parser("show", help="show all stock")
    return parser


def main(argv):
    """Run the CLI with arguments excluding the program name; return an exit code."""
    if argv is None:
        argv = sys.argv[1:]

    try:
        args = _parser().parse_args(argv)
        inventory = Inventory(args.file)

        if args.command == "show":
            for sku, qty in inventory.items():
                print("{} {}".format(sku, qty))
            return 0

        try:
            qty = int(args.qty)
        except (TypeError, ValueError) as exc:
            raise ValueError("Quantity must be an integer") from exc

        if args.command == "add":
            inventory.add(args.sku, qty)
        else:
            inventory.remove(args.sku, qty)
        return 0
    except SystemExit as exc:
        # argparse uses this for --help; parser errors are handled below.
        return int(exc.code or 0)
    except _ArgumentError as exc:
        message = str(exc)
    except (ValueError, TypeError, KeyError, OSError) as exc:
        message = str(exc) or exc.__class__.__name__

    message = " ".join(message.splitlines())
    print("Error: {}".format(message), file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
