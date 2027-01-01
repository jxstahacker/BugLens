# BugLens

BugLens is a lightweight static analyzer for Python and JavaScript/TypeScript. It detects common bug-prone patterns and exports text, JSON, and SARIF reports.

## Features

- Local static analysis for Python and JavaScript/TypeScript
- JavaScript checks for dynamic evaluation, debugger statements, debug logging, and loose equality
- JavaScript comment and string masking to reduce false positives while preserving source line numbers
- Configurable ignore file (.buglensignore)
- CLI output in text, JSON, and SARIF formats
- GitHub Actions test workflow

## Run

    python -m buglens scan .

## Tests

    python -m unittest discover -s tests -v

See the source and examples in this repository for details.
