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

if __name__ == "__main__":
    unittest.main()
