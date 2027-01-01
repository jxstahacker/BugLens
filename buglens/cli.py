import argparse
from pathlib import Path
from .scanner import scan
from .report import render_text, render_json, render_sarif, render_html

SEVERITY_ORDER = {"info": 1, "warning": 2, "error": 3}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="buglens", description="Find common bug-prone patterns in source code.")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("scan", help="Scan a directory")
    command.add_argument("path", nargs="?", default=".")
    command.add_argument("--format", choices=("text", "json", "sarif", "html"), default="text")
    command.add_argument("--output", "-o")
    command.add_argument(
        "--fail-on",
        choices=("none", "info", "warning", "error"),
        default="error",
        help="Exit with status 1 when a finding at or above this severity is reported (default: error).",
    )
    args = parser.parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        parser.error(f"path does not exist: {root}")
    scanned, findings = scan(root)
    output = {"text":render_text, "json":render_json, "sarif":render_sarif, "html":render_html}[args.format](scanned, findings)
    if args.output:
        Path(args.output).write_text(output + "\n", encoding="utf-8")
    else:
        print(output)
    if args.fail_on == "none":
        return 0
    threshold = SEVERITY_ORDER[args.fail_on]
    return 1 if any(SEVERITY_ORDER.get(f.severity, 2) >= threshold for f in findings) else 0
