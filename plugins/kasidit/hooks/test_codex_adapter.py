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
        cls.tmp = tempfile.TemporaryDirectory(prefix="kasidit test ")
        cls.addClassCleanup(cls.tmp.cleanup)
        cls.home = Path(cls.tmp.name)
        cls.project = cls.home / "work"
        cls.project.mkdir()
        cls.codex = cls.home / ".codex"
        cls.center = cls.home / ".claude/skills/kasidit/center"
        cls.env = dict(os.environ, HOME=str(cls.home), CODEX_HOME=str(cls.codex),
                       CARGO_HOME=os.getenv("CARGO_HOME", str(Path.home() / ".cargo")),
                       RUSTUP_HOME=os.getenv("RUSTUP_HOME", str(Path.home() / ".rustup")))
        for name in ("KASIDIT_CENTER", "KASIDIT_PROJECT_DIR", "KASIDIT_NO_LOG"):
            cls.env.pop(name, None)
        cls.install("--dry-run")
        assert not cls.codex.exists() and not cls.center.exists()
        built = REPO / "tools/kasi_log/target/release/kasi-log"
        if built.is_file():
            binary = cls.home / ".claude/hooks/kasi-log"
            binary.parent.mkdir(parents=True)
            shutil.copy2(built, binary)
        cls.codex.mkdir()
        cls.config = cls.codex / "hooks.json"
        cls.original = '{"hooks":{"Stop":[{"hooks":[{"type":"command","command":"true"}]}]}}'
        cls.config.write_text(cls.original)
        cls.install()
        cls.hooks = json.loads(cls.config.read_text())["hooks"]
        (cls.center / "main.md").write_text(
            "---\nreply_language: th\nonboarded: true\nstatus_every: 1\n---\n"
            "## Always\nKeep this rule\n## Context\nSession only\n")
        local = cls.project / ".kasidit"
        local.mkdir()
        (local / "main.md").write_text("## Always\nProject note\n")

    @classmethod
    def install(cls, *args):
        return subprocess.run(["bash", str(INSTALLER), *args], cwd=cls.project, env=cls.env,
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
        record = json.loads((self.center / "feedback.jsonl").read_text().splitlines()[-1])
        self.assertEqual((record["text"], record["session"], record["cwd"]),
                         (complaint, "test", str(self.project)))
        startup = self.context("SessionStart", source="startup")
        self.assertIn("Session only", startup)
        self.assertIn(complaint, startup)

    def test_logging_opt_out(self):
        previous = self.env
        self.env = dict(previous, KASIDIT_NO_LOG="1")
        self.context("UserPromptSubmit", prompt="ผิด no-log-check")
        for entry in (self.center / "logs").glob("*.jsonl"):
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
                                  command=["/bin/zsh", "-lc", "node --test " + turn], status="completed"))]:
                    data["turn_id"] = turn
                    stream.write(json.dumps(dict(type="event_msg", payload=data)) + "\n")
        kwargs = dict(transcript_path=str(path))
        self.assertIn("[kasidit status]", self.context("PostToolUse", **kwargs))
        self.assertEqual(self.invoke("PostToolUse", **kwargs), {})
        self.assertEqual(self.invoke("Stop", last_assistant_message="verified: node --test current", **kwargs), {})
        bad = self.invoke("Stop", last_assistant_message="verified: node --test old", **kwargs)
        self.assertIn("unbacked", bad["systemMessage"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
