"""Run the same analysis from a file or stdin."""

import argparse
import json
import sys
from pathlib import Path

from . import OPERATIONS, operate


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("operation", choices=OPERATIONS)
    parser.add_argument("file", help="JSON request path or - for stdin")
    args = parser.parse_args(argv)
    try:
        raw = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        print(json.dumps(operate(args.operation, json.loads(raw)), indent=2))
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
