from pathlib import Path

def load_patterns(root: Path):
    path = root / ".buglensignore"
    if not path.exists():
        return []
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.lstrip().startswith("#")]

def is_ignored(relative_path: str, patterns):
    from fnmatch import fnmatch
    return any(fnmatch(relative_path, pattern) or fnmatch(Path(relative_path).name, pattern)
               for pattern in patterns)
