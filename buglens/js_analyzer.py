import re
from .models import Finding

RULES = [
    (re.compile(r"\beval\s*\("), "JS-EVAL", "warning", "eval() executes a string as code.", "Avoid eval; use structured parsing."),
    (re.compile(r"\bdebugger\s*;?"), "JS-DEBUGGER", "info", "Debugger statement left in source.", "Remove debugger statements before release."),
    (re.compile(r"\bconsole\.log\s*\("), "JS-CONSOLE-LOG", "info", "console.log() may be leftover debugging output.", "Remove it or use a controlled logger."),
    (re.compile(r"==(?!=)"), "JS-LOOSE-EQUALITY", "info", "Loose equality can trigger implicit type coercion.", "Consider strict equality (===) when appropriate."),
]


def _mask_non_code(source):
    """Replace comments and quoted text with spaces, preserving newlines and offsets."""
    chars = list(source)
    masked = list(source)
    state = "code"
    quote = None
    i = 0

    def blank(index):
        if masked[index] != "\n":
            masked[index] = " "

    while i < len(chars):
        current = chars[i]
        following = chars[i + 1] if i + 1 < len(chars) else ""

        if state == "code":
            if current == "/" and following == "/":
                blank(i)
                blank(i + 1)
                state = "line_comment"
                i += 2
                continue
            if current == "/" and following == "*":
                blank(i)
                blank(i + 1)
                state = "block_comment"
                i += 2
                continue
            if current in ("'", '"', chr(96)):
                quote = current
                blank(i)
                state = "quoted"
                i += 1
                continue
        elif state == "line_comment":
            if current == "\n":
                state = "code"
            else:
                blank(i)
        elif state == "block_comment":
            blank(i)
            if current == "*" and following == "/":
                blank(i + 1)
                i += 2
                state = "code"
                continue
        elif state == "quoted":
            blank(i)
            if current == "\\":
                if i + 1 < len(chars):
                    blank(i + 1)
                    i += 2
                    continue
            elif current == quote:
                state = "code"
                quote = None
            elif current == "\n" and quote != chr(96):
                state = "code"
                quote = None

        i += 1

    return "".join(masked)


def analyze_javascript(path, source):
    findings = []
    code = _mask_non_code(source)
    for number, line in enumerate(code.splitlines(), 1):
        for pattern, rule, severity, message, suggestion in RULES:
            if pattern.search(line):
                findings.append(Finding(str(path), number, rule, severity, message, suggestion))
    return findings
