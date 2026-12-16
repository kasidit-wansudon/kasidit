"""Offline integration checks. Use the built Rust logger or build it with Cargo."""
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = Path(__file__).resolve().parents[3]
INSTALLER = REPO / "plugins/kasidit/install-codex.sh"


class CodexPort(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.built = REPO / "tools/kasi_log/target/release/kasi-log"
        if not cls.built.is_file():
            tmp = tempfile.TemporaryDirectory()
            cls.addClassCleanup(tmp.cleanup)
            cls.built = Path(tmp.name) / "release/kasi-log"
            subprocess.run(["cargo", "build", "--locked", "--release", "--target-dir", tmp.name],
                           cwd=REPO / "tools/kasi_log", check=True)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="kasidit test ")
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.project = self.home / "work"
        self.project.mkdir()
        self.codex = self.home / ".codex"
        self.center = self.home / ".claude/skills/kasidit/center"
        self.env = dict(os.environ, HOME=str(self.home), CODEX_HOME=str(self.codex),
                       CARGO_HOME=os.getenv("CARGO_HOME", str(Path.home() / ".cargo")),
                       RUSTUP_HOME=os.getenv("RUSTUP_HOME", str(Path.home() / ".rustup")))
        for name in ("KASIDIT_CENTER", "KASIDIT_PROJECT_DIR", "KASIDIT_NO_LOG"):
            self.env.pop(name, None)
        self.install("--dry-run")
        assert not self.codex.exists() and not self.center.exists()
        binary = self.home / ".claude/hooks/kasi-log"
        binary.parent.mkdir(parents=True)
        shutil.copy2(self.built, binary)
        self.codex.mkdir()
        self.config = self.codex / "hooks.json"
        self.original = '{"hooks":{"Stop":[{"hooks":[{"type":"command","command":"true"}]}]}}'
        self.config.write_text(self.original)
        self.install()
        self.hooks = json.loads(self.config.read_text())["hooks"]
        (self.center / "main.md").write_text(
            "---\nreply_language: th\nonboarded: true\nstatus_every: 1\n---\n"
            "## Always\nKeep this rule\n## Context\nSession only\n")
        local = self.project / ".kasidit"
        local.mkdir()
        (local / "main.md").write_text("## Always\nProject note\n")

    def install(self, *args):
        return subprocess.run(["bash", str(INSTALLER), *args], cwd=self.project, env=self.env,
                              capture_output=True, text=True, check=True).stdout

    def invoke(self, event, **kwargs):
        command = self.hooks[event][-1]["hooks"][0]["command"]
        payload = dict(hook_event_name=event, cwd=str(self.project), session_id="test",
                       turn_id="current", transcript_path=None)
        payload.update(kwargs)
        result = subprocess.run(shlex.split(command), input=json.dumps(payload), text=True,
                                cwd=self.project, env=self.env, capture_output=True, check=True)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def context(self, event, **kwargs):
        output = self.invoke(event, **kwargs)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], event)
        return output["additionalContext"]

    def test_install(self):
        self.assertEqual(self.hooks["Stop"][0]["hooks"][0]["command"], "true")
        self.assertEqual(next((self.codex / "backups").rglob("hooks.json")).read_text(), self.original)
        self.assertNotIn("Write ", self.install())
        self.assertIn("Keep this rule", (self.center / "main.md").read_text())
        self.assertEqual(len(json.loads(self.config.read_text())["hooks"]["Stop"]), 2)
        self.assertFalse((self.home / ".claude/settings.json").exists())
        self.assertFalse((self.codex / "config.toml").exists())
        self.assertNotIn("--dangerously", INSTALLER.read_text())
        self.assertEqual(len(list((self.center / "checklists").glob("*.md"))),
                         len(list((INSTALLER.parent / "defaults/checklists").glob("*.md"))))
        self.assertTrue((self.home / ".agents/skills/kasidit/SKILL.md").exists())
        self.assertNotIn("bypass", self.config.read_text())

    def test_update_preserves_user_files(self):
        saved = self.center / "checklists/ui-sense.md"
        original = saved.read_bytes()
        self.addCleanup(saved.write_bytes, original)
        saved.write_text("Local preference")
        target = self.codex / "hooks/kasidit/shared/build_struc.py"
        target.write_text("# Earlier revision")
        self.install("--dry-run")
        self.assertEqual(target.read_text(), "# Earlier revision")
        self.install()
        self.assertEqual(saved.read_text(), "Local preference")
        self.assertEqual(next((self.codex / "backups").rglob("build_struc.py")).read_text(),
                         "# Earlier revision")
        subprocess.run([sys.executable, str(target), "--root", str(self.project), "--mode", "build"],
                       env=self.env, capture_output=True, check=True)
        self.assertTrue((self.project / ".kasidit/STATE/structure.json").exists())

    def test_route(self):
        for prompt, ui, build in [("fix UI", True, False), ("สร้างระบบ", False, True),
                                  ("build page", True, True), ("hello", False, False)]:
            context = self.context("UserPromptSubmit", prompt=prompt)
            self.assertEqual("[kasidit ui-sense]" in context, ui)
            self.assertEqual("[kasidit structure-sense]" in context, build)
            self.assertIn("Keep this rule", context)
            self.assertIn("Project note", context)
            self.assertNotIn("Session only", context)

    def test_feedback(self):
        complaint = "ทำไมยังผิดอีกแล้ว"
        self.context("UserPromptSubmit", prompt=complaint)
        other = self.home / "other"
        other.mkdir()
        self.assertNotIn(complaint, self.context("SessionStart", cwd=str(other)))
        self.assertNotIn(complaint, self.context("SessionStart", cwd=None))
        self.assertFalse((self.center / "feedback.jsonl").exists())
        feedback = next((self.center / "projects").glob("*/feedback.jsonl"))
        record = json.loads(feedback.read_text().splitlines()[-1])
        self.assertEqual((record["text"], record["session"], record["cwd"]),
                         (complaint, "test", str(self.project)))
        startup = self.context("SessionStart", source="startup")
        self.assertIn("Session only", startup)
        self.assertIn(complaint, startup)

    def test_checkout_feedback(self):
        (self.project / ".git").mkdir()
        child = self.project / "src"
        child.mkdir()
        complaint = "slow checkout example"
        self.context("UserPromptSubmit", prompt=complaint, cwd=str(child))
        self.assertIn(complaint, self.context("SessionStart"))
        (child / ".git").write_text("gitdir: nested")
        self.assertNotIn(complaint, self.context("SessionStart", cwd=str(child)))

    def test_logging_opt_out(self):
        previous = self.env
        self.env = dict(previous, KASIDIT_NO_LOG="1")
        self.context("UserPromptSubmit", prompt="ผิด no-log-check")
        for entry in self.center.rglob("*.jsonl"):
            self.assertNotIn("no-log-check", entry.read_text())
        self.assertNotIn("[kasidit feedback]", self.context("SessionStart", source="resume"))

    def test_language_and_record(self):
        text = "你好\n[kasidit-log] kind=ui mode=lite turns=1 outcome=pass"
        log = self.center / "route-memory.jsonl"
        self.assertEqual(self.invoke("Stop", last_assistant_message=text)["decision"], "block")
        self.assertFalse(log.exists())
        self.assertEqual(self.invoke("Stop", last_assistant_message=text, stop_hook_active=True), {})
        self.assertEqual(json.loads(log.read_text())["mode_used"], "lite")
        self.assertEqual(self.invoke("Stop", last_assistant_message="ตัวอย่าง `你好`"), {})

    def test_transcript(self):
        # Match Codex CLI 0.166 rollout event_msg / item_completed shapes.
        path = self.home / "turn.jsonl"
        with path.open("w") as stream:
            for turn in ("old", "current"):
                for data in [dict(type="task_started"),
                             dict(type="item_completed", item=dict(type="UserMessage", id="prompt")),
                             dict(type="item_completed", item=dict(type="CommandExecution", id="cmd",
                                  command=["/bin/zsh", "-lc", "node --test " + turn], status="completed", exit_code=0))]:
                    data["turn_id"] = turn
                    stream.write(json.dumps(dict(type="event_msg", payload=data)) + "\n")
        kwargs = dict(transcript_path=str(path))
        self.assertIn("[kasidit status]", self.context("PostToolUse", **kwargs))
        self.assertEqual(self.invoke("PostToolUse", **kwargs), {})
        self.assertEqual(self.invoke("Stop", last_assistant_message="verified: node --test current", **kwargs), {})
        bad = self.invoke("Stop", last_assistant_message="verified: node --test old", **kwargs)
        self.assertIn("unbacked", bad["systemMessage"])

    def test_markdown_and_invalid_markers(self):
        sample = "[kasidit-log] kind=ui mode=lite turns=2 outcome=pass"
        for msg in [f"```text\n{sample}\n```", f"~~~~\n{sample}\n~~~~", "> " + sample,
                    f"`{sample}`", "    " + sample, sample.replace("2", "N"),
                    sample.replace("lite", "<mode>"), sample.replace("pass", "bad")]:
            self.invoke("Stop", last_assistant_message=msg)
        self.assertFalse((self.center / "route-memory.jsonl").exists())

    def test_corrupt_history(self):
        ok = dict(kind="ui", mode_used="full", turns=3, outcome="pass")
        history = self.center / "route-memory.jsonl"
        history.write_text("\n".join(json.dumps(row) for row in
                          [dict(ok, turns="N"), dict(ok, turns=True), dict(ok, mode_used=[]),
                           [], None, dict(ok, turns=1e300), ok, ok, ok]) + "\n{broken\n")
        original = history.read_bytes()
        context = self.context("UserPromptSubmit", prompt="UI layout")
        for expected in ("Keep this rule", "[kasidit ui-sense]", "history=3/3 avg_turns=3.0"):
            self.assertIn(expected, context)
        self.assertEqual(history.read_bytes(), original)

    def test_duplicate_records(self):
        msg = ('[kasidit-memory] fact="same fact"\n'
               '[kasidit-pattern] name=test file=a note="same note"\n'
               '[kasidit-rule] scope=project rule="same rule"\n'
               '[kasidit-log] kind=ui mode=lite turns=2 outcome=pass\n')
        for turn in ("current", "current", "next"):
            self.invoke("Stop", turn_id=turn, last_assistant_message=msg * 2)
        for f in (self.center / "memory.jsonl", self.center / "patterns.jsonl",
                  self.project / ".kasidit/rules.jsonl"):
            self.assertEqual(len(f.read_text().splitlines()), 1)
        self.assertEqual(len((self.center / "route-memory.jsonl").read_text().splitlines()), 2)

    def test_unavailable_transcript(self):
        path = self.home / "broken.jsonl"
        path.write_text('{"type":"event_msg","payload":null}\n{')
        for source in (None, str(path), str(self.home / "missing")):
            self.assertEqual(self.invoke("Stop", transcript_path=source,
                                         last_assistant_message="verified: npm test"), {})
        self.assertEqual(self.invoke("Stop", transcript_path=str(path),
                                     last_assistant_message="你好")["decision"], "block")

    def test_exact_command_and_outcome(self):
        path = self.home / "turn.jsonl"
        for cmd, claim, status, code, expected in [
                ("node --test one.js", "node --test", "completed", 0, "unbacked"),
                ("node --test", "node --test one.js", "completed", 0, "unbacked"),
                ("echo npm test", "npm test", "completed", 0, "unbacked"),
                ("npm test", "npm test", "failed", 0, "failed"),
                ("npm test", "npm test", "completed", 2, "failed"),
                ("npm test", "npm test", "completed", None, "unknown")]:
            with self.subTest(cmd=cmd, claim=claim, code=code):
                item = dict(type="CommandExecution", id="cmd", command=["zsh", "-lc", cmd],
                            status=status, exit_code=code)
                with path.open("w") as f:
                    for data in [dict(type="task_started"), dict(type="item_completed", item=item)]:
                        data["turn_id"] = "current"
                        f.write(json.dumps(dict(type="event_msg", payload=data)) + "\n")
                out = self.invoke("Stop", transcript_path=str(path), last_assistant_message=f"verified: `{claim}`")
                self.assertIn(expected, out.get("systemMessage", ""))

    def test_uninstall_linked_directory(self):
        folder = self.codex / "hooks/kasidit/shared"
        other = self.home / "user files"
        folder.rename(other)
        folder.symlink_to(other, target_is_directory=True)
        before = self.config.read_bytes()
        with self.assertRaises(subprocess.CalledProcessError):
            self.install("--uninstall")
        self.assertTrue((other / "kasi-record.py").is_file())
        self.assertEqual(self.config.read_bytes(), before)

    def test_uninstall(self):
        self.invoke("SessionStart")
        skill = self.home / ".agents/skills/kasidit"
        local = skill / "references/commands.md"
        local.write_text("user changes")
        handlers = self.hooks["Stop"][-1]["hooks"]
        custom = dict(type="command", command="echo kasi_adapter.py", statusMessage="Kasidit Stop")
        handlers.append(custom)
        self.config.write_text(json.dumps({"hooks": self.hooks, "other": True}))
        before = self.config.read_bytes()
        self.install("--uninstall", "--dry-run")
        self.assertTrue((skill / "SKILL.md").exists())
        self.assertEqual(self.config.read_bytes(), before)
        self.install("--uninstall")
        self.assertFalse((skill / "SKILL.md").exists())
        self.assertFalse((self.codex / "hooks/kasidit").exists())
        self.assertEqual(local.read_text(), "user changes")
        self.assertEqual(json.loads(self.config.read_text()), {"other": True, "hooks": {
            "Stop": [{"hooks": [{"type":"command","command":"true"}]}, {"hooks": [custom]}]}})
        self.assertTrue(any(f.read_bytes() == before for f in (self.codex / "backups").rglob("hooks.json")))
        self.assertTrue((self.center / "main.md").exists())
        self.assertTrue((self.home / ".claude/hooks/kasi-log").exists())
        self.assertNotIn("Backup", self.install("--uninstall"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
