"""Human-operated local file boundary. Read-only transports never invoke this module."""

import argparse
import json
from pathlib import Path

from .exchange import _subset, export, preview


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("export", "preview"))
    parser.add_argument("source", type=Path)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--include", nargs="+", required=True)
    parser.add_argument("--save-as", type=Path)
    parser.add_argument("--confirm")
    args = parser.parse_args(argv)
    try:
        raw = json.loads(args.source.read_text(encoding="utf-8"))
        data = dict(request=raw, include=args.include)
        if args.action == "export":
            if args.save_as or args.confirm:
                parser.error("Use preview to review a proposal")
            files = export(data)
            args.folder.mkdir(mode=0o700)
            for key, value in files.items():
                with (args.folder / key).open("x", encoding="utf-8") as out:
                    out.write(value if key.endswith(".md") else json.dumps(value, indent=2) + "\n")
            return
        proposal = json.loads((args.folder / "proposal.json").read_text(encoding="utf-8"))
        report = preview(dict(**data, proposal=proposal))
        print(json.dumps(report, indent=2))
        if args.save_as or args.confirm:
            if not args.save_as or not report["acceptable"] or args.confirm != report["digest"]:
                parser.error("Review an acceptable proposal and provide --save-as and --confirm")
            if json.loads(args.source.read_text(encoding="utf-8")) != raw:
                parser.error("Source changed during review")
            with args.save_as.open("x", encoding="utf-8") as out:
                out.write(json.dumps(_subset(raw, report["keep"]), indent=2) + "\n")
    except (ValueError, OSError, RecursionError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
