import ast
from .models import Finding


def _find_unreachable_statements(node, path):
    findings = []
    for _, value in ast.iter_fields(node):
        if isinstance(value, list) and value and all(isinstance(item, ast.stmt) for item in value):
            terminated = False
            for statement in value:
                if terminated:
                    findings.append(Finding(
                        str(path), statement.lineno, "PY-UNREACHABLE", "warning",
                        "This statement is unreachable because the block already exits.",
                        "Remove the dead code or move it before the exit statement."
                    ))
                    break
                if isinstance(statement, (ast.Return, ast.Raise, ast.Break, ast.Continue)):
                    terminated = True
            for statement in value:
                findings.extend(_find_unreachable_statements(statement, path))
        elif isinstance(value, ast.AST):
            findings.extend(_find_unreachable_statements(value, path))
        elif isinstance(value, list):
            for item in value:
                if isinstance(item, ast.AST):
                    findings.extend(_find_unreachable_statements(item, path))
    return findings


def _find_unused_imports(tree, path):
    """Report imported local names that are never loaded in the module."""
    loaded_names = {
        node.id for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
    }
    exported_names = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(target, ast.Name) and target.id == "__all__" for target in targets):
                value = node.value
                if isinstance(value, (ast.List, ast.Tuple, ast.Set)):
                    exported_names.update(
                        item.value for item in value.elts
                        if isinstance(item, ast.Constant) and isinstance(item.value, str)
                    )
    findings = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                local_name = alias.asname or alias.name.split(".", 1)[0]
                if local_name not in loaded_names and local_name not in exported_names:
                    findings.append(Finding(
                        str(path), node.lineno, "PY-UNUSED-IMPORT", "info",
                        f"Imported name '{local_name}' is never used.",
                        "Remove the import or use the imported name."
                    ))
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    continue
                local_name = alias.asname or alias.name
                if local_name not in loaded_names and local_name not in exported_names:
                    findings.append(Finding(
                        str(path), node.lineno, "PY-UNUSED-IMPORT", "info",
                        f"Imported name '{local_name}' is never used.",
                        "Remove the import or use the imported name."
                    ))
    return findings


def _find_duplicate_dict_keys(tree, path):
    """Report repeated literal keys in dictionary literals."""
    findings = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Dict):
            continue
        seen = {}
        for key in node.keys:
            if not isinstance(key, ast.Constant):
                continue
            try:
                marker = (type(key.value), key.value)
                hash(marker)
            except (TypeError, ValueError):
                continue
            if marker in seen:
                findings.append(Finding(
                    str(path), key.lineno, "PY-DUPLICATE-DICT-KEY", "warning",
                    f"Dictionary key {key.value!r} is repeated; the later value overwrites the earlier one.",
                    "Remove the duplicate key or use a distinct key for the intended value."
                ))
            else:
                seen[marker] = key.lineno
    return findings


def analyze_python(path, source):
    findings = []
    try:
        tree = ast.parse(source, filename=str(path))
    except SyntaxError as exc:
        return [Finding(str(path), exc.lineno or 1, "PY-SYNTAX", "error",
                        f"Python syntax error: {exc.msg}", "Fix the syntax error before running the program.")]
    findings.extend(_find_unreachable_statements(tree, path))
    findings.extend(_find_unused_imports(tree, path))
    findings.extend(_find_duplicate_dict_keys(tree, path))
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
