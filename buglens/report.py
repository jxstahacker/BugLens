import html
import json


def render_text(scanned, findings):
    lines = [f"BugLens scanned {len(scanned)} file(s); found {len(findings)} issue(s).", ""]
    for item in findings:
        lines.append(f"{item.path}:{item.line}: [{item.severity.upper()}] {item.rule} — {item.message}")
        lines.append(f"  Suggestion: {item.suggestion}")
    return "\n".join(lines)


def render_json(scanned, findings):
    return json.dumps({"files_scanned": scanned, "findings": [f.to_dict() for f in findings]},
                      indent=2, ensure_ascii=False)


def render_sarif(scanned, findings):
    """Render SARIF 2.1.0 with stable fingerprints for code-scanning deduplication."""
    from hashlib import sha256
    from urllib.parse import quote

    rule_ids = list(dict.fromkeys(item.rule for item in findings))
    rule_indexes = {rule_id: index for index, rule_id in enumerate(rule_ids)}
    rules = [
        {
            "id": rule_id,
            "shortDescription": {"text": rule_id.replace("-", " ").title()},
            "defaultConfiguration": {
                "level": next(
                    ("error" if item.severity == "error" else
                     "note" if item.severity == "info" else "warning")
                    for item in findings if item.rule == rule_id
                )
            },
        }
        for rule_id in rule_ids
    ]

    results = []
    for item in findings:
        level = {"error": "error", "warning": "warning", "info": "note"}.get(
            item.severity, "warning"
        )
        identity = "\\0".join(
            (item.path, str(item.line), item.rule, item.message)
        ).encode("utf-8")
        fingerprint = sha256(identity).hexdigest()
        results.append({
            "ruleId": item.rule,
            "ruleIndex": rule_indexes[item.rule],
            "level": level,
            "message": {"text": item.message},
            "locations": [{
                "physicalLocation": {
                    "artifactLocation": {"uri": quote(item.path.replace("\\\\", "/"), safe="/.-_~")},
                    "region": {"startLine": max(1, item.line)},
                }
            }],
            "partialFingerprints": {"bugLens/v1": fingerprint},
            "properties": {"suggestion": item.suggestion, "severity": item.severity},
        })

    return json.dumps({
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": {"name": "BugLens", "rules": rules}},
            "results": results,
            "properties": {"filesScanned": len(scanned)},
        }],
    }, indent=2, ensure_ascii=False)


def render_html(scanned, findings):
    """Render a self-contained, safely escaped HTML report."""
    counts = {level: sum(1 for item in findings if item.severity == level)
              for level in ("error", "warning", "info")}
    rows = []
    for item in findings:
        severity = item.severity if item.severity in counts else "warning"
        rows.append(
            "<tr>"
            f"<td><span class=\"severity {severity}\">{html.escape(severity.upper())}</span></td>"
            f"<td><code>{html.escape(item.rule)}</code></td>"
            f"<td>{html.escape(item.path)}:{item.line}</td>"
            f"<td>{html.escape(item.message)}</td>"
            f"<td>{html.escape(item.suggestion)}</td>"
            "</tr>"
        )
    table_body = "\n".join(rows) if rows else '<tr><td colspan="5" class="empty">No findings. Your scan is clean.</td></tr>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BugLens scan report</title>
<style>
:root {{ color-scheme: light; font-family: Inter, ui-sans-serif, system-ui, sans-serif; color: #172033; background: #f4f6fb; }}
body {{ margin: 0; padding: 36px 20px; }}
main {{ max-width: 1100px; margin: auto; }}
header, .panel {{ background: white; border: 1px solid #e4e8f0; border-radius: 14px; padding: 24px; }}
h1 {{ margin: 0 0 8px; font-size: 28px; }} .muted {{ color: #647087; }}
.stats {{ display: flex; flex-wrap: wrap; gap: 12px; margin-top: 20px; }}
.stat {{ padding: 12px 16px; border-radius: 10px; background: #f4f6fb; min-width: 110px; }}
.stat strong {{ display: block; font-size: 22px; }} .panel {{ margin-top: 18px; overflow-x: auto; }}
table {{ border-collapse: collapse; width: 100%; font-size: 14px; }}
th, td {{ text-align: left; padding: 13px 12px; border-bottom: 1px solid #edf0f5; vertical-align: top; }}
th {{ color: #647087; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }}
.severity {{ font-size: 11px; font-weight: 700; border-radius: 20px; padding: 4px 8px; }}
.error {{ color: #a32132; background: #ffe8ec; }} .warning {{ color: #8a5700; background: #fff1d6; }}
.info {{ color: #2256a5; background: #e8f0ff; }} code {{ font-family: ui-monospace, monospace; }}
.empty {{ text-align: center; padding: 28px; color: #26734d; }}
footer {{ color: #778198; font-size: 12px; margin: 18px 4px; }}
</style>
</head>
<body>
<main>
<header>
<h1>BugLens scan report</h1>
<div class="muted">Static analysis summary</div>
<div class="stats">
<div class="stat"><strong>{len(scanned)}</strong>Files scanned</div>
<div class="stat"><strong>{len(findings)}</strong>Findings</div>
<div class="stat"><strong>{counts["error"]}</strong>Errors</div>
<div class="stat"><strong>{counts["warning"]}</strong>Warnings</div>
<div class="stat"><strong>{counts["info"]}</strong>Info</div>
</div>
</header>
<section class="panel">
<table>
<thead><tr><th>Severity</th><th>Rule</th><th>Location</th><th>Finding</th><th>Suggestion</th></tr></thead>
<tbody>{table_body}</tbody>
</table>
</section>
<footer>Generated by BugLens</footer>
</main>
</body>
</html>"""
