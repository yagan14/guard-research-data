"""Tests with fictional paths. Run: python3 -m unittest -v"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from guard_research_data import evaluate

SCRIPT = Path(__file__).with_name("guard_research_data.py")


def asks(tool, **tool_input):
    return evaluate({"tool_name": tool, "tool_input": tool_input}) is not None


class GuardTests(unittest.TestCase):
    def test_file_tools(self):
        self.assertTrue(asks("Read", file_path="/tmp/study/survey.dta"))
        self.assertTrue(asks("Read", file_path="/tmp/study/data/records.json"))
        self.assertFalse(asks("Read", file_path="/tmp/study/package.json"))
        self.assertFalse(asks("Read", file_path="/tmp/study/analysis.py"))

    def test_shell(self):
        self.assertTrue(asks("Bash", command="head patients.csv"))
        self.assertTrue(asks("Bash", command="cat 70-datos/*"))
        self.assertFalse(asks("Bash", command="ls -la src"))

    def test_grep(self):
        self.assertTrue(asks("Grep", pattern="x", glob="*.{csv,tsv}"))
        self.assertTrue(asks("Grep", pattern="x", path="/tmp/study/data"))
        self.assertFalse(asks("Grep", pattern="x", glob="*.py"))

    def test_remote_tools(self):
        self.assertTrue(asks("mcp__drive__read_file_content", fileId="abc"))
        self.assertFalse(asks("mcp__drive__search_files", query="abc"))

    def test_end_to_end_and_bad_input(self):
        for payload in (b"not json",
                        json.dumps({"tool_name": "Read",
                                    "tool_input": {"file_path": "a.sav"}}).encode()):
            out = subprocess.run([sys.executable, str(SCRIPT)], input=payload,
                                 capture_output=True, check=True).stdout
            decision = json.loads(out)["hookSpecificOutput"]["permissionDecision"]
            self.assertEqual(decision, "ask")


if __name__ == "__main__":
    unittest.main()
