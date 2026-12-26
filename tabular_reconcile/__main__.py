"""Command-line interface."""
import argparse
import json
import sys
from pathlib import Path

from . import ReconcileError, __version__, reconcile


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Compare CSV tables locally using stable key columns.")
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("left")
    parser.add_argument("right")
    parser.add_argument("--key", action="append", required=True, help="Key column (repeat for composite keys)")
    parser.add_argument("--column", action="append", help="Compared column (repeat; default: all shared non-key columns)")
    parser.add_argument("--trim", action="store_true")
    parser.add_argument("--ignore-case", action="store_true")
    parser.add_argument("--delimiter", default=",")
    parser.add_argument("--include-values", action="store_true", help="Include potentially sensitive raw values in report")
    parser.add_argument("--output", help="Write JSON to a new file instead of stdout (never overwrite)")
    args = parser.parse_args(argv)
    try:
        report = reconcile(args.left, args.right, keys=args.key, columns=args.column,
                           trim=args.trim, ignore_case=args.ignore_case, delimiter=args.delimiter,
                           include_values=args.include_values)
        result = json.dumps(report, ensure_ascii=True, indent=2) + "\n"
        if args.output:
            with Path(args.output).open("x", encoding="utf-8") as file:
                file.write(result)
        else:
            sys.stdout.write(result)
        return 0 if report["equal"] else 1
    except (ReconcileError, OSError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
