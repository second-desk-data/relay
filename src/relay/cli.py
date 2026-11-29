"""Command line interface.

Usage:
    python -m relay validate FILE.relay     -> JSON errors (or ok), exit 0/1
    python -m relay canon    FILE.relay     -> canonical Relay on stdout
    python -m relay convert  FILE.md        -> draft Relay on stdout,
                                               gap report JSON on stderr
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone

from .convert import convert_markdown
from .parser import parse
from .validator import validate
from .writer import write


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8") as fh:
        return fh.read()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="relay")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("validate", "canon", "convert"):
        p = sub.add_parser(name)
        p.add_argument("file")
    args = ap.parse_args(argv)

    if args.cmd == "convert":
        text = _read(args.file)
        ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        relay_text, gaps = convert_markdown(text, source_name=args.file,
                                            timestamp=ts)
        sys.stdout.write(relay_text)
        json.dump({"gaps": gaps}, sys.stderr, indent=2)
        sys.stderr.write("\n")
        return 0

    doc, parse_errors = parse(_read(args.file))
    errors = validate(doc, parse_errors)
    if args.cmd == "validate":
        if errors:
            json.dump([e.to_dict() for e in errors], sys.stdout, indent=2)
            sys.stdout.write("\n")
            return 1
        json.dump({"ok": True, "records": len(doc.records)}, sys.stdout)
        sys.stdout.write("\n")
        return 0
    if args.cmd == "canon":
        if errors:
            json.dump([e.to_dict() for e in errors], sys.stderr, indent=2)
            sys.stderr.write("\n")
            return 1
        sys.stdout.write(write(doc))
        return 0
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
