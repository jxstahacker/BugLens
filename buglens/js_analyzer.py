import re
from .models import Finding

RULES = [
    (re.compile(r"\beval\s*\("), "JS-EVAL", "warning", "eval() executes a string as code.", "Avoid eval; use structured parsing."),
    (re.compile(r"\bdebugger\s*;?"), "JS-DEBUGGER", "info", "Debugger statement left in source.", "Remove debugger statements before release."),
    (re.compile(r"\bconsole\.log\s*\("), "JS-CONSOLE-LOG", "info", "console.log() may be leftover debugging output.", "Remove it or use a controlled logger."),
    (re.compile(r"==(?!=)"), "JS-LOOSE-EQUALITY", "info", "Loose equality can trigger implicit type coercion.", "Consider strict equality (===) when appropriate."),
]

def analyze_javascript(path, source):
    findings = []
    for number, line in enumerate(source.splitlines(), 1):
        for pattern, rule, severity, message, suggestion in RULES:
            if pattern.search(line):
                findings.append(Finding(str(path), number, rule, severity, message, suggestion))
    return findings
