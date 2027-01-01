import unittest
from buglens.python_analyzer import analyze_python
from buglens.js_analyzer import analyze_javascript


class AnalyzerTests(unittest.TestCase):
    def test_python_eval_detected(self):
        results = analyze_python("sample.py", "value = eval(user_input)\\n")
        self.assertIn("PY-EVAL", {item.rule for item in results})

    def test_python_syntax_error(self):
        results = analyze_python("broken.py", "def nope(:\\n")
        self.assertEqual(results[0].rule, "PY-SYNTAX")

    def test_bare_except_detected(self):
        results = analyze_python("sample.py", "try:\\n    run()\\nexcept:\\n    pass\\n")
        self.assertIn("PY-BARE-EXCEPT", {item.rule for item in results})

    def test_mutable_list_default_detected(self):
        results = analyze_python("sample.py", "def collect(items=[]):\\n    items.append(1)\\n")
        self.assertIn("PY-MUTABLE-DEFAULT", {item.rule for item in results})

    def test_mutable_keyword_only_default_detected(self):
        results = analyze_python("sample.py", "def collect(*, options=dict()):\\n    return options\\n")
        self.assertIn("PY-MUTABLE-DEFAULT", {item.rule for item in results})

    def test_none_comparison_detected_on_either_side(self):
        results = analyze_python("sample.py", "if None == value:\\n    pass\\n")
        self.assertIn("PY-NONE-COMPARE", {item.rule for item in results})

    def test_identity_none_comparison_not_flagged(self):
        results = analyze_python("sample.py", "if value is None:\\n    pass\\n")
        self.assertNotIn("PY-NONE-COMPARE", {item.rule for item in results})

    def test_javascript_debugger_detected(self):
        results = analyze_javascript("sample.js", "debugger;\\n")
        self.assertIn("JS-DEBUGGER", {item.rule for item in results})


if __name__ == "__main__":
    unittest.main()
