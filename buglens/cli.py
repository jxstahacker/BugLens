import argparse
from pathlib import Path
from .scanner import scan
from .report import render_text, render_json, render_sarif

def main(argv=None):
    parser = argparse.ArgumentParser(prog="buglens", description="Find common bug-prone patterns in source code.")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("scan", help="Scan a directory")
    command.add_argument("path", nargs="?", default=".")
    command.add_argument("--format", choices=("text", "json", "sarif"), default="text")
    command.add_argument("--output", "-o")
    args = parser.parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        parser.error(f"path does not exist: {root}")
    scanned, findings = scan(root)
    output = {"text":render_text, "json":render_json, "sarif":render_sarif}[args.format](scanned, findings)
    if args.output:
        Path(args.output).write_text(output + "\n", encoding="utf-8")
    else:
        print(output)
    return 1 if any(f.severity == "error" for f in findings) else 0
