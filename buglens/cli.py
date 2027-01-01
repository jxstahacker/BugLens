import argparse
import json
from pathlib import Path
from .scanner import scan
from .report import render_text, render_json, render_sarif, render_html

SEVERITY_ORDER = {"info": 1, "warning": 2, "error": 3}


def _finding_key(item):
    return (item["path"], item["line"], item["rule"], item["message"])


def main(argv=None):
    parser = argparse.ArgumentParser(prog="buglens", description="Find common bug-prone patterns in source code.")
    sub = parser.add_subparsers(dest="command", required=True)
    command = sub.add_parser("scan", help="Scan a directory")
    command.add_argument("path", nargs="?", default=".")
    command.add_argument("--format", choices=("text", "json", "sarif", "html"), default="text")
    command.add_argument("--output", "-o")
    command.add_argument("--exclude", action="append", default=[], metavar="PATTERN",
                         help="Exclude paths matching a glob pattern; may be supplied more than once.")
    command.add_argument("--max-file-size", type=int, default=2 * 1024 * 1024, metavar="BYTES",
                         help="Skip source files larger than this size (default: 2097152; 0 disables the limit).")
    command.add_argument(
        "--fail-on",
        choices=("none", "info", "warning", "error"),
        default="error",
        help="Exit with status 1 when a finding at or above this severity is reported (default: error).",
    )
    command.add_argument(
        "--baseline",
        help="JSON report to compare against; only findings not present in it are reported.",
    )
    command.add_argument(
        "--save-baseline",
        metavar="FILE",
        help="Save the complete current scan as a reusable JSON baseline.",
    )
    args = parser.parse_args(argv)
    root = Path(args.path)
    if not root.exists():
        parser.error(f"path does not exist: {root}")
    if args.max_file_size < 0:
        parser.error("--max-file-size must be zero or a positive number")
    scanned, findings = scan(root, exclude_patterns=args.exclude, max_file_size=args.max_file_size)

    if args.save_baseline:
        Path(args.save_baseline).write_text(render_json(scanned, findings) + "\n", encoding="utf-8")

    if args.baseline:
        baseline_path = Path(args.baseline)
        try:
            baseline_data = json.loads(baseline_path.read_text(encoding="utf-8"))
            baseline_items = baseline_data["findings"]
            if not isinstance(baseline_items, list):
                raise ValueError("the 'findings' field must be a list")
            known = {_finding_key(item) for item in baseline_items}
        except (OSError, UnicodeDecodeError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            parser.error(f"invalid baseline {baseline_path}: {exc}")
        findings = [item for item in findings if _finding_key(item.to_dict()) not in known]

    output = {"text":render_text, "json":render_json, "sarif":render_sarif, "html":render_html}[args.format](scanned, findings)
    if args.output:
        Path(args.output).write_text(output + "\n", encoding="utf-8")
    else:
        print(output)
    if args.fail_on == "none":
        return 0
    threshold = SEVERITY_ORDER[args.fail_on]
    return 1 if any(SEVERITY_ORDER.get(f.severity, 2) >= threshold for f in findings) else 0
