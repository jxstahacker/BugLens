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
    rules = {}
    results = []
    for f in findings:
        rules.setdefault(f.rule, {"id": f.rule, "shortDescription": {"text": f.message}})
        results.append({"ruleId": f.rule, "level": {"error":"error","warning":"warning","info":"note"}.get(f.severity,"warning"),
          "message": {"text": f.message + " " + f.suggestion},
          "locations": [{"physicalLocation": {"artifactLocation": {"uri": f.path},
             "region": {"startLine": f.line}}}]})
    return json.dumps({"version":"2.1.0","$schema":"https://json.schemastore.org/sarif-2.1.0.json",
      "runs":[{"tool":{"driver":{"name":"BugLens","rules":list(rules.values())}},"results":results}]},
      indent=2, ensure_ascii=False)
