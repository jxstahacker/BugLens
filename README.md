# BugLens

BugLens is a lightweight static analyzer for Python and JavaScript/TypeScript. It detects common bug-prone patterns and exports text, JSON, SARIF, and HTML reports.

## Features

- Local static analysis for Python and JavaScript/TypeScript
- JavaScript checks for dynamic evaluation, debugger statements, debug logging, and loose equality
- JavaScript comment and string masking to reduce false positives while preserving source line numbers
- Configurable ignore file (.buglensignore)
- CLI output in text, JSON, SARIF, and standalone HTML formats
- Configurable CI failure threshold with `--fail-on`
- GitHub Actions test workflow

## Run

    python -m buglens scan .

Choose an output format:

    python -m buglens scan . --format text
    python -m buglens scan . --format json -o report.json
    python -m buglens scan . --format sarif -o report.sarif
    python -m buglens scan . --format html -o report.html

The HTML report is self-contained and can be opened locally in any modern browser. It includes a severity summary and a table of findings; report content is HTML-escaped before rendering.

Choose which finding severity should make the command return a failing exit code:

    python -m buglens scan . --fail-on warning
    python -m buglens scan . --fail-on error
    python -m buglens scan . --fail-on none

The default is `--fail-on error`. The available levels are `none`, `info`, `warning`, and `error`. A finding at or above the selected level returns exit status 1; `none` always returns 0. This is useful for tuning BugLens in CI without changing the report itself.

## Tests

    python -m unittest discover -s tests -v

See the source and examples in this repository for details.
