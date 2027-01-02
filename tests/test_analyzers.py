import unittest
import json
import tempfile
from pathlib import Path
from unittest.mock import patch
from buglens.models import Finding
from buglens.cli import main
from buglens.scanner import scan
from buglens.report import render_html, render_sarif
from buglens.python_analyzer import analyze_python
from buglens.js_analyzer import analyze_javascript


class AnalyzerTests(unittest.TestCase):
    def test_python_eval_detected(self):
        results = analyze_python("sample.py", "value = eval(user_input)\n")
        self.assertIn("PY-EVAL", {item.rule for item in results})

    def test_python_syntax_error(self):
        results = analyze_python("broken.py", "def nope(:\n")
        self.assertEqual(results[0].rule, "PY-SYNTAX")

    def test_bare_except_detected(self):
        results = analyze_python("sample.py", "try:\n    run()\nexcept:\n    pass\n")
        self.assertIn("PY-BARE-EXCEPT", {item.rule for item in results})


    def test_python_detects_swallowed_typed_exception(self):
        source = "try:\n    run()\nexcept ValueError:\n    pass\n"
        results = analyze_python("sample.py", source)
        self.assertIn("PY-SWALLOWED-EXCEPTION", {item.rule for item in results})

    def test_python_does_not_flag_handled_exception(self):
        source = "try:\n    run()\nexcept ValueError as exc:\n    log(exc)\n"
        results = analyze_python("sample.py", source)
        self.assertNotIn("PY-SWALLOWED-EXCEPTION", {item.rule for item in results})

    def test_javascript_debugger_detected(self):
        results = analyze_javascript("sample.js", "debugger;\n")
        self.assertIn("JS-DEBUGGER", {item.rule for item in results})

    def test_javascript_ignores_line_comments(self):
        results = analyze_javascript("sample.js", "// eval(userInput); console.log('x'); value == other\n")
        self.assertEqual(results, [])

    def test_javascript_ignores_block_comments(self):
        results = analyze_javascript("sample.js", "/* debugger; */\nconst ok = true;\n")
        self.assertEqual(results, [])

    def test_javascript_ignores_quoted_strings(self):
        source = 'const a = "eval(x)";\nconst b = \'console.log(x)\';\nconst c = "left == right";\n'
        results = analyze_javascript("sample.js", source)
        self.assertEqual(results, [])

    def test_javascript_preserves_line_numbers(self):
        source = "// ignored eval(x)\n\nconsole.log(value);\n"
        results = analyze_javascript("sample.js", source)
        self.assertEqual([(item.rule, item.line) for item in results], [("JS-CONSOLE-LOG", 3)])

    def test_javascript_detects_code_after_comment(self):
        source = "// eval(x)\nconst result = eval(input);\n"
        results = analyze_javascript("sample.js", source)
        self.assertEqual([(item.rule, item.line) for item in results], [("JS-EVAL", 2)])

    def test_fail_on_error_ignores_warning(self):
        warning = Finding("a.py", 1, "TEST", "warning", "warning", "fix it")
        with patch("buglens.cli.scan", return_value=(["a.py"], [warning])):
            self.assertEqual(main(["scan", ".", "--fail-on", "error"]), 0)

    def test_fail_on_warning_fails_for_warning(self):
        warning = Finding("a.py", 1, "TEST", "warning", "warning", "fix it")
        with patch("buglens.cli.scan", return_value=(["a.py"], [warning])):
            self.assertEqual(main(["scan", ".", "--fail-on", "warning"]), 1)

    def test_fail_on_none_never_fails(self):
        error = Finding("a.py", 1, "TEST", "error", "error", "fix it")
        with patch("buglens.cli.scan", return_value=(["a.py"], [error])):
            self.assertEqual(main(["scan", ".", "--fail-on", "none"]), 0)

    def test_html_report_contains_summary_and_finding(self):
        finding = Finding("src/app.py", 7, "PY-EVAL", "error", "Unsafe eval", "Avoid eval")
        report = render_html(["src/app.py"], [finding])
        self.assertIn("BugLens scan report", report)
        self.assertIn("1</strong>Files scanned", report)
        self.assertIn("PY-EVAL", report)
        self.assertIn("src/app.py:7", report)

    def test_html_report_escapes_untrusted_text(self):
        finding = Finding("x<script>.py", 2, "TEST", "warning", "<script>alert(1)</script>", "Use <safe> code")
        report = render_html(["x<script>.py"], [finding])
        self.assertNotIn("<script>alert(1)</script>", report)
        self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", report)
        self.assertIn("x&lt;script&gt;.py", report)

    def test_html_report_empty_state(self):
        report = render_html([], [])
        self.assertIn("No findings. Your scan is clean.", report)


    def test_baseline_filters_existing_findings(self):
        warning = Finding("a.py", 4, "TEST", "warning", "known issue", "fix it")
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory) / "baseline.json"
            baseline.write_text(json.dumps({"findings": [warning.to_dict()]}), encoding="utf-8")
            with patch("buglens.cli.scan", return_value=(["a.py"], [warning])):
                self.assertEqual(main(["scan", ".", "--baseline", str(baseline), "--fail-on", "warning"]), 0)

    def test_baseline_keeps_new_findings(self):
        known = Finding("a.py", 4, "TEST", "warning", "known issue", "fix it")
        fresh = Finding("b.py", 9, "TEST-2", "warning", "new issue", "fix it")
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory) / "baseline.json"
            baseline.write_text(json.dumps({"findings": [known.to_dict()]}), encoding="utf-8")
            with patch("buglens.cli.scan", return_value=(["a.py", "b.py"], [known, fresh])):
                self.assertEqual(main(["scan", ".", "--baseline", str(baseline), "--fail-on", "warning"]), 1)

    def test_save_baseline_writes_complete_json_report(self):
        finding = Finding("a.py", 4, "TEST", "warning", "known issue", "fix it")
        with tempfile.TemporaryDirectory() as directory:
            baseline = Path(directory) / "baseline.json"
            with patch("buglens.cli.scan", return_value=(["a.py"], [finding])):
                self.assertEqual(main(["scan", ".", "--save-baseline", str(baseline), "--fail-on", "none"]), 0)
            saved = json.loads(baseline.read_text(encoding="utf-8"))
            self.assertEqual(saved["findings"][0]["rule"], "TEST")


    def test_scanner_excludes_matching_filename(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "keep.py").write_text("value = 1\n", encoding="utf-8")
            (root / "generated.py").write_text("value = eval(input())\n", encoding="utf-8")
            scanned, findings = scan(root, exclude_patterns=["generated.py"])
            self.assertEqual(scanned, ["keep.py"])
            self.assertEqual(findings, [])

    def test_scanner_excludes_nested_glob(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "src").mkdir()
            (root / "vendor").mkdir()
            (root / "src" / "app.py").write_text("value = 1\n", encoding="utf-8")
            (root / "vendor" / "third_party.js").write_text("debugger;\n", encoding="utf-8")
            scanned, findings = scan(root, exclude_patterns=["vendor/*.js"])
            self.assertEqual(scanned, ["src/app.py"])
            self.assertEqual(findings, [])

    def test_cli_passes_multiple_exclude_patterns(self):
        with patch("buglens.cli.scan", return_value=([], [])) as mocked:
            self.assertEqual(main(["scan", ".", "--exclude", "*.min.js", "--exclude", "vendor/*"]), 0)
        mocked.assert_called_once_with(Path("."), exclude_patterns=["*.min.js", "vendor/*"], max_file_size=2 * 1024 * 1024)


    def test_scanner_skips_files_over_size_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "small.py").write_text("value = 1\n", encoding="utf-8")
            (root / "large.py").write_text("value = eval(input())\n", encoding="utf-8")
            scanned, findings = scan(root, max_file_size=10)
            self.assertEqual(scanned, ["small.py"])
            self.assertEqual(findings, [])

    def test_scanner_can_disable_size_limit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "large.py").write_text("value = eval(input())\n", encoding="utf-8")
            scanned, findings = scan(root, max_file_size=0)
            self.assertEqual(scanned, ["large.py"])
            self.assertIn("PY-EVAL", {item.rule for item in findings})

    def test_cli_passes_max_file_size(self):
        with patch("buglens.cli.scan", return_value=([], [])) as mocked:
            self.assertEqual(main(["scan", ".", "--max-file-size", "4096"]), 0)
        mocked.assert_called_once_with(Path("."), exclude_patterns=[], max_file_size=4096)

    def test_python_detects_unused_imports(self):
        source = "import os\nfrom pathlib import Path\nimport json as codec\nprint(codec.dumps({}))\n"
        results = analyze_python("sample.py", source)
        unused = [item for item in results if item.rule == "PY-UNUSED-IMPORT"]
        self.assertEqual([item.message for item in unused], [
            "Imported name 'os' is never used.",
            "Imported name 'Path' is never used.",
        ])

    def test_python_keeps_used_and_aliased_imports(self):
        source = "import json as codec\nfrom pathlib import Path as FilePath\nprint(codec.dumps(str(FilePath('.'))))\n"
        results = analyze_python("sample.py", source)
        self.assertNotIn("PY-UNUSED-IMPORT", {item.rule for item in results})

    def test_python_respects_all_exports(self):
        source = "import plugin\n__all__ = ['plugin']\n"
        results = analyze_python("sample.py", source)
        self.assertNotIn("PY-UNUSED-IMPORT", {item.rule for item in results})

    def test_python_ignores_wildcard_imports(self):
        source = "from package import *\n"
        results = analyze_python("sample.py", source)
        self.assertNotIn("PY-UNUSED-IMPORT", {item.rule for item in results})

    def test_python_detects_statement_after_return(self):
        source = "def calculate():\n    return 1\n    value = 2\n"
        results = analyze_python("sample.py", source)
        finding = next(item for item in results if item.rule == "PY-UNREACHABLE")
        self.assertEqual(finding.line, 3)

    def test_python_detects_statement_after_raise(self):
        source = "def fail():\n    raise RuntimeError()\n    recover()\n"
        results = analyze_python("sample.py", source)
        self.assertIn("PY-UNREACHABLE", {item.rule for item in results})

    def test_python_does_not_flag_code_in_separate_branch(self):
        source = "def choose(flag):\n    if flag:\n        return 1\n    return 2\n"
        results = analyze_python("sample.py", source)
        self.assertNotIn("PY-UNREACHABLE", {item.rule for item in results})

    def test_python_detects_duplicate_dictionary_keys(self):
        source = "settings = {'mode': 'safe', 'mode': 'fast', 1: 'one', True: 'true'}\n"
        results = analyze_python("sample.py", source)
        duplicates = [item for item in results if item.rule == "PY-DUPLICATE-DICT-KEY"]
        self.assertEqual(len(duplicates), 2)
        self.assertEqual([item.line for item in duplicates], [1, 1])

    def test_python_allows_distinct_dictionary_keys(self):
        source = "settings = {'mode': 'safe', 'theme': 'dark', 1: 'one'}\n"
        results = analyze_python("sample.py", source)
        self.assertNotIn("PY-DUPLICATE-DICT-KEY", {item.rule for item in results})

    def test_python_ignores_dynamic_dictionary_keys(self):
        source = "settings = {first: 1, second: 2}\n"
        results = analyze_python("sample.py", source)
        self.assertNotIn("PY-DUPLICATE-DICT-KEY", {item.rule for item in results})


    def test_sarif_report_has_rule_metadata_and_fingerprint(self):
        finding = Finding("src/my file.py", 7, "PY-EVAL", "error", "Unsafe eval", "Avoid eval")
        report = json.loads(render_sarif(["src/my file.py"], [finding]))
        run = report["runs"][0]
        self.assertEqual(report["version"], "2.1.0")
        self.assertEqual(run["tool"]["driver"]["rules"][0]["id"], "PY-EVAL")
        result = run["results"][0]
        self.assertEqual(result["ruleIndex"], 0)
        self.assertEqual(result["level"], "error")
        self.assertEqual(result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"], "src/my%20file.py")
        self.assertEqual(result["properties"]["suggestion"], "Avoid eval")
        self.assertEqual(len(result["partialFingerprints"]["bugLens/v1"]), 64)

    def test_sarif_fingerprint_is_stable(self):
        finding = Finding("a.py", 3, "TEST", "warning", "Issue", "Fix it")
        first = json.loads(render_sarif(["a.py"], [finding]))
        second = json.loads(render_sarif(["a.py"], [finding]))
        self.assertEqual(
            first["runs"][0]["results"][0]["partialFingerprints"],
            second["runs"][0]["results"][0]["partialFingerprints"],
        )

    def test_sarif_empty_report_is_valid(self):
        report = json.loads(render_sarif([], []))
        self.assertEqual(report["runs"][0]["results"], [])
        self.assertEqual(report["runs"][0]["tool"]["driver"]["rules"], [])
\nif __name__ == "__main__":
    unittest.main()
