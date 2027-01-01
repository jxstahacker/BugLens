import unittest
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


if __name__ == "__main__":
    unittest.main()
