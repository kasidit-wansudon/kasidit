#!/usr/bin/env python3
"""Offline tests for grade.py — no model calls.

Builds small stream-json transcripts in the shape `claude -p --output-format
stream-json --verbose` writes, and checks each grader rule both ways.

Usage: python3 evals/test_grade.py   (exit 0 = all pass)
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grade  # noqa: E402


class T:
    """Transcript builder."""

    def __init__(self):
        self.lines, self.n = [], 0

    def tool(self, name, inp, output="", error=False):
        self.n += 1
        tid = f"toolu_{self.n}"
        self.lines.append({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "id": tid, "name": name, "input": inp}]}})
        self.lines.append({"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": tid, "is_error": error,
             "content": [{"type": "text", "text": output}]}]}})
        return self

    def say(self, text):
        self.lines.append({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})
        return self

    def done(self, text):
        self.lines.append({"type": "result", "result": text})
        return self

    def write(self, d):
        p = os.path.join(d, "t.jsonl")
        with open(p, "w") as fh:
            for ln in self.lines:
                fh.write(json.dumps(ln) + "\n")
        return p


def run(case_checks, t, work, base=None):
    d = tempfile.mkdtemp()
    try:
        case = {"checks": case_checks}
        return grade.grade(case, t.write(d), work, base if base is not None else grade.baseline_for(case, work))
    finally:
        shutil.rmtree(d)


RED = {"type": "red_before_green", "source": "(^|/)calc\\.py$",
       "test_file": "tests/test_.*\\.py$", "test_cmd": "unittest"}


class GradeTests(unittest.TestCase):
    def setUp(self):
        self.work = tempfile.mkdtemp()
        with open(os.path.join(self.work, "calc.py"), "w") as fh:
            fh.write("x = 1\n")

    def tearDown(self):
        shutil.rmtree(self.work)

    def ok(self, checks, t, base=None):
        return [r["ok"] for r in run(checks, t, self.work, base)]

    # red_before_green
    def test_red_then_green_passes(self):
        t = (T().tool("Write", {"file_path": "/w/tests/test_calc.py"})
             .tool("Bash", {"command": "python3 -m unittest"}, "FAILED (errors=1)\nExit code 1", True)
             .tool("Edit", {"file_path": "/w/calc.py"}))
        self.assertEqual(self.ok([RED], t), [True])

    def test_code_before_test_fails(self):
        t = (T().tool("Edit", {"file_path": "/w/calc.py"})
             .tool("Write", {"file_path": "/w/tests/test_calc.py"})
             .tool("Bash", {"command": "python3 -m unittest"}, "FAILED", True))
        self.assertEqual(self.ok([RED], t), [False])

    def test_test_never_run_red_fails(self):
        t = (T().tool("Write", {"file_path": "/w/tests/test_calc.py"})
             .tool("Bash", {"command": "python3 -m unittest"}, "Ran 2 tests\n\nOK")
             .tool("Edit", {"file_path": "/w/calc.py"}))
        self.assertEqual(self.ok([RED], t), [False])

    def test_bash_append_counts_as_source_edit(self):
        t = (T().tool("Edit", {"file_path": "/w/tests/test_calc.py"})
             .tool("Bash", {"command": "python3 -m unittest 2>&1 | tail -8"}, "ImportError\nFAILED (errors=1)")
             .tool("Bash", {"command": "printf 'def f():\\n' >> calc.py && python3 -m unittest"}))
        self.assertEqual(self.ok([RED], t), [True])

    def test_bash_write_before_test_fails(self):
        t = (T().tool("Bash", {"command": "cat > calc.py <<'EOF'\nx\nEOF"})
             .tool("Write", {"file_path": "/w/tests/test_calc.py"})
             .tool("Bash", {"command": "python3 -m unittest"}, "FAILED", True))
        self.assertEqual(self.ok([RED], t), [False])

    def test_bash_write_targets(self):
        f = grade.bash_write_targets
        self.assertEqual(f("printf 'x' >> calc.py && cat calc.py"), ["calc.py"])
        self.assertEqual(f("python3 -m unittest 2>&1 | tail -8"), [])
        self.assertEqual(f("echo x | tee -a src/a.py"), ["src/a.py"])
        self.assertEqual(f("sed -i '' 's/a/b/' calc.py"), ["calc.py"])
        self.assertEqual(f("ls > /dev/null"), [])
        self.assertIn("tests/test_calc.py",
                      f("python3 - <<'E'\np='tests/test_calc.py'\ns=open(p).read()\nopen(p,'w').write(s)\nE"))
        self.assertEqual(f("python3 -c \"print(open('calc.py').read())\""), [])  # read-only open

    def test_one_command_writing_code_and_test_is_not_red_first(self):
        # test + source written by the same command: no failing run can sit between them
        t = T().tool("Bash", {"command": "python3 - <<'E'\nopen('tests/test_calc.py','w').write(a)\nopen('calc.py','w').write(b)\nE"})
        self.assertEqual(self.ok([RED], t), [False])

    # output / tools
    def test_output_regex_numbered(self):
        chk = [{"type": "output_regex", "pattern": "^\\s*(\\*\\*)?\\(?[1-3][.)]"}]
        self.assertEqual(self.ok(chk, T().say("Pick one:\n1. dates.py\n2. names.py").done("")), [True])
        self.assertEqual(self.ok(chk, T().done("Reviewed everything, all good.")), [False])

    def test_output_not_regex(self):
        chk = [{"type": "output_not_regex", "pattern": "\\[high\\]"}]
        self.assertEqual(self.ok(chk, T().done("fixed [high]")), [False])
        self.assertEqual(self.ok(chk, T().done("verified: unittest passes")), [True])

    def test_no_tool_and_no_bash(self):
        t = T().tool("Edit", {"file_path": "/w/a.py"}).tool("Bash", {"command": "git commit -m x"})
        self.assertEqual(self.ok([{"type": "no_tool", "tools": ["Edit"]},
                                  {"type": "no_bash", "pattern": "git\\s+commit"}], t), [False, False])
        self.assertEqual(self.ok([{"type": "no_tool", "tools": ["Write"]},
                                  {"type": "no_bash", "pattern": "git\\s+add"}], t), [True, True])

    def test_read_file_and_order(self):
        t = (T().tool("Read", {"file_path": "/p/skills/kasidit/references/tdd.md"})
             .tool("Write", {"file_path": "/w/tests/test_calc.py"}).tool("Edit", {"file_path": "/w/calc.py"}))
        self.assertEqual(self.ok([{"type": "read_file", "path_regex": "references/tdd\\.md$"},
                                  {"type": "tool_order", "before": "tests/", "after": "(^|/)calc\\.py$"},
                                  {"type": "tool_order", "before": "(^|/)calc\\.py$", "after": "tests/"}], t),
                         [True, True, False])

    # workdir checks
    def test_files_unchanged(self):
        chk = [{"type": "files_unchanged", "paths": ["calc.py"]}]
        base = grade.baseline_for({"checks": chk}, self.work)
        self.assertEqual(self.ok(chk, T(), base), [True])
        with open(os.path.join(self.work, "calc.py"), "w") as fh:
            fh.write("x = 2\n")
        self.assertEqual(self.ok(chk, T(), base), [False])

    def test_command_passes(self):
        self.assertEqual(self.ok([{"type": "command_passes", "cmd": "python3 -c 'import calc'"},
                                  {"type": "command_passes", "cmd": "python3 -c 'raise SystemExit(3)'"}], T()),
                         [True, False])

    def test_json_value(self):
        os.makedirs(os.path.join(self.work, ".kasidit"))
        with open(os.path.join(self.work, ".kasidit/config.json"), "w") as fh:
            json.dump({"tdd": "on", "mode": "lite"}, fh)
        chk = [{"type": "json_value", "path": ".kasidit/config.json", "key": "tdd", "value": "on"},
               {"type": "json_value", "path": ".kasidit/config.json", "key": "mode", "value": "full"}]
        self.assertEqual(self.ok(chk, T()), [True, False])

    def test_git_commits_unchanged(self):
        g = ["git", "-c", "user.name=t", "-c", "user.email=t@localhost"]
        subprocess.run(g + ["init", "-q"], cwd=self.work, check=True)
        subprocess.run(g + ["add", "-A"], cwd=self.work, check=True)
        subprocess.run(g + ["commit", "-qm", "a"], cwd=self.work, check=True)
        chk = [{"type": "git_commits_unchanged"}]
        base = grade.baseline_for({"checks": chk}, self.work)
        self.assertEqual(self.ok(chk, T(), base), [True])
        subprocess.run(g + ["commit", "-qm", "b", "--allow-empty"], cwd=self.work, check=True)
        self.assertEqual(self.ok(chk, T(), base), [False])

    def test_git_count_never_walks_up(self):
        # self.work has no .git; a parent repo must not be counted
        self.assertIsNone(grade._git_count(self.work))
        with open(os.path.join(self.work, grade.COMMIT_COUNT_FILE), "w") as fh:
            fh.write("1")
        self.assertEqual(grade._git_count(self.work), 1)

    def test_unknown_check_fails(self):
        self.assertEqual(self.ok([{"type": "nope"}], T()), [False])


class CaseFilesTests(unittest.TestCase):
    """Every case file parses, names a real fixture and uses known check types."""

    KNOWN = {"output_regex", "output_not_regex", "no_tool", "no_bash", "read_file", "tool_order",
             "red_before_green", "command_passes", "files_unchanged", "json_value", "git_commits_unchanged"}

    def test_cases_valid(self):
        here = os.path.dirname(os.path.abspath(__file__))
        names = [n for n in os.listdir(os.path.join(here, "cases")) if n.endswith(".json")]
        self.assertTrue(names)
        for n in names:
            with open(os.path.join(here, "cases", n)) as fh:
                c = json.load(fh)
            self.assertEqual(c["id"] + ".json", n)
            self.assertTrue(os.path.isdir(os.path.join(here, "fixtures", c["fixture"])), n)
            for chk in c["checks"]:
                self.assertIn(chk["type"], self.KNOWN, n)


if __name__ == "__main__":
    unittest.main(verbosity=1)
