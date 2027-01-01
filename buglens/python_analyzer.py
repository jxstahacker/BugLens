import ast
from .models import Finding

def analyze_python(path, source):
    findings = []
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        return [Finding(str(path), exc.lineno or 1, "PY-SYNTAX", "error",
                        f"Python syntax error: {exc.msg}", "Fix the syntax error before running the program.")]
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(Finding(str(path), node.lineno, "PY-BARE-EXCEPT", "warning",
                "Bare except catches nearly every exception.", "Catch the expected exception types explicitly."))
        if (isinstance(node, ast.ExceptHandler) and node.type is not None
                and all(isinstance(statement, ast.Pass) for statement in node.body)):
            findings.append(Finding(str(path), node.lineno, "PY-SWALLOWED-EXCEPTION", "warning",
                "Exception handler silently discards the caught exception.",
                "Log the exception, handle it explicitly, or re-raise it."))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "eval":
                findings.append(Finding(str(path), node.lineno, "PY-EVAL", "warning",
                    "eval() executes dynamically supplied Python code.", "Prefer a safe parser or an explicit mapping."))
            if node.func.id == "exec":
                findings.append(Finding(str(path), node.lineno, "PY-EXEC", "warning",
                    "exec() executes dynamically supplied Python code.", "Avoid exec or strictly constrain the input."))
        if isinstance(node, ast.Compare) and any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
            if any(isinstance(v, ast.Constant) and v.value is None for v in node.comparators):
                findings.append(Finding(str(path), node.lineno, "PY-NONE-COMPARE", "info",
                    "Comparison with None should use identity semantics.", "Use 'is None' or 'is not None'."))
    return findings
