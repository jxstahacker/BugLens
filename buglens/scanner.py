from fnmatch import fnmatchcase
from pathlib import Path
from .ignore import is_ignored, load_patterns
from .python_analyzer import analyze_python
from .js_analyzer import analyze_javascript

SUPPORTED = {".py", ".js", ".jsx", ".ts", ".tsx"}


def scan(root, exclude_patterns=()):
    root = Path(root).resolve()
    patterns = load_patterns(root)
    findings, scanned = [], []
    for path in sorted(root.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in SUPPORTED:
            continue
        rel = path.relative_to(root).as_posix()
        if any(part in {".git", ".venv", "venv", "node_modules", "__pycache__"} for part in path.relative_to(root).parts):
            continue
        if is_ignored(rel, patterns):
            continue
        if any(fnmatchcase(rel, pattern) or fnmatchcase(path.name, pattern)
               for pattern in exclude_patterns):
            continue
        try:
            source = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        scanned.append(rel)
        if path.suffix.lower() == ".py":
            findings.extend(analyze_python(rel, source))
        else:
            findings.extend(analyze_javascript(rel, source))
    return scanned, sorted(findings, key=lambda f: (f.path, f.line, f.rule))
