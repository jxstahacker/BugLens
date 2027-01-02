# BugLens

BugLens is a lightweight static analyzer for Python and JavaScript/TypeScript. It detects common bug-prone patterns and exports text, JSON, SARIF, and HTML reports.

## Features

- Local static analysis for Python and JavaScript/TypeScript
- Python detection for unused imports, silently swallowed typed exceptions, and unreachable statements after return/raise/break/continue
- JavaScript checks for dynamic evaluation, debugger statements, debug logging, and loose equality
- JavaScript comment and string masking to reduce false positives while preserving source line numbers
- Configurable ignore file (.buglensignore) and repeatable CLI glob exclusions
- Configurable maximum source-file size to avoid scanning huge generated files
- CLI output in text, JSON, SARIF, and standalone HTML formats
- Configurable CI failure threshold with `--fail-on`
- JSON baselines to report only newly introduced findings
- GitHub Actions test workflow

## Python unused-import detection\n\nBugLens reports imported names that are never referenced, including aliased imports. It respects names declared in a literal `__all__` list, tuple, or set, and skips wildcard imports because their individual names cannot be determined statically.\n\n## Duplicate dictionary keys

BugLens warns when a dictionary literal repeats a constant key, because Python silently keeps the later value and overwrites the earlier one. Dynamic keys are left alone because their values cannot be determined safely during static analysis.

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

## Baseline comparison

Create a baseline from the current scan, then compare future scans against it:

    python -m buglens scan . --save-baseline buglens-baseline.json --fail-on none
    python -m buglens scan . --baseline buglens-baseline.json

The baseline is a regular BugLens JSON report. When comparing, BugLens suppresses findings with the same file, line, rule, and message, so only newly introduced findings appear in the report and affect the CI exit code. The baseline file should be committed to your repository so CI can reuse it.

## Excluding files from a scan

Use one or more `--exclude` options to skip paths without editing `.buglensignore`:

    python -m buglens scan . --exclude "*.min.js" --exclude "vendor/*"

Patterns match the relative path or the file name. You can repeat the option to exclude several groups of files.

## File size safety limit

By default, BugLens skips source files larger than 2 MiB. This avoids spending time and memory on generated bundles or unexpectedly large files. Change the limit in bytes, or set it to `0` to disable the limit:

    python -m buglens scan . --max-file-size 524288
    python -m buglens scan . --max-file-size 0

The limit is checked before reading each file. Skipped files are not included in the scanned-file count.

## Tests

    python -m unittest discover -s tests -v

See the source and examples in this repository for details.

## SARIF output

SARIF 2.1.0 exports include rule metadata, severity levels, file locations, and each finding's suggested fix. BugLens also emits stable partial fingerprints so compatible code-scanning tools can deduplicate findings across repeated scans.

    python -m buglens scan . --format sarif -o results.sarif

