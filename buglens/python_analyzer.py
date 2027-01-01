import ast
from .models import Finding


def _is_none(node):
    return isinstance(node, ast.Constant) and node.value is None


def _is_mutable_default(node):
    if isinstance(node, (ast.List, ast.Dict, ast.Set)):
        return True
    return isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in {"list", "dict", "set"}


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

        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            positional = list(zip(node.args.args[-len(node.args.defaults):], node.args.defaults)) if node.args.defaults else []
            keyword_only = [(arg, default) for arg, default in zip(node.args.kwonlyargs, node.args.kw_defaults) if default is not None]
            for arg, default in positional + keyword_only:
                if _is_mutable_default(default):
                    findings.append(Finding(str(path), default.lineno, "PY-MUTABLE-DEFAULT", "warning",
                        f"Mutable default for parameter '{arg.arg}' is shared between function calls.",
                        "Use None as the default and create a new list, dict, or set inside the function."))

        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            if node.func.id == "eval":
                findings.append(Finding(str(path), node.lineno, "PY-EVAL", "warning",
                    "eval() executes dynamically supplied Python code.", "Prefer a safe parser or an explicit mapping."))
            if node.func.id == "exec":
                findings.append(Finding(str(path), node.lineno, "PY-EXEC", "warning",
                    "exec() executes dynamically supplied Python code.", "Avoid exec or strictly constrain the input."))

        if isinstance(node, ast.Compare) and any(isinstance(op, (ast.Eq, ast.NotEq)) for op in node.ops):
            if _is_none(node.left) or any(_is_none(value) for value in node.comparators):
                findings.append(Finding(str(path), node.lineno, "PY-NONE-COMPARE", "info",
                    "Comparison with None should use identity semantics.", "Use 'is None' or 'is not None'."))

    return findings
