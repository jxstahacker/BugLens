import unittest
from unittest.mock import patch
from buglens.models import Finding
from buglens.cli import main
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


if __name__ == "__main__":
    unittest.main()
