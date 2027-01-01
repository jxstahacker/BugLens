# BugLens

BugLens is a lightweight static analyzer for Python and JavaScript/TypeScript. It detects common bug-prone patterns and exports text, JSON, and SARIF reports.

## Features

- Local static analysis for Python and JavaScript/TypeScript
- Python checks for bare `except`, dynamic `eval`/`exec`, unsafe comparisons with `None`, and mutable function defaults
- Configurable ignore file (`.buglensignore`)
- CLI output in text, JSON, and SARIF formats
- GitHub Actions test workflow

## Run

```bash
python -m buglens scan .
```

## Tests

```bash
python -m unittest discover -s tests -v
```

See the source and examples in this repository for details.
