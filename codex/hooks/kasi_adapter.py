"""Codex command hook. Reserve stdout for the event's JSON response."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from kasi_transcript_adapter import project

LOGGER = Path.home() / ".claude/hooks/kasi-log"


def run(command, payload):
    try:
        result = subprocess.run(command, input=json.dumps(payload), text=True,
                                capture_output=True, timeout=4)
        if result.returncode == 0:
            return result.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        pass
    print(f"Kasidit hook failed: {Path(command[0]).name}", file=sys.stderr)
    return ""


def shared(name, payload):
    return run([sys.executable, "-E", "-s", "-B", str(ROOT / "shared" / name)], payload)


def context(event, *parts):
    value = "\n".join(part for part in parts if part)
    if value:
        return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": value}}
    return {}


def dispatch(payload):
    event = payload["hook_event_name"]
    logging = os.getenv("KASIDIT_NO_LOG") != "1"
    if event == "SessionStart":
        recent = run([str(LOGGER), "recent", "5"], {}) if logging else ""
        return context(event, shared("kasi-main.py", payload), recent)
    if event == "UserPromptSubmit":
        if logging:
            run([str(LOGGER), "prompt"], {k: payload.get(k, "") for k in ("prompt", "cwd", "session_id")})
        routed = shared("kasi-route.py", payload)
        # Let the upstream router decide when a structure review applies.
        if "[kasidit structure-sense]" in routed:
            routed += (
                "\n[kasidit build verification] For a new app, apply the structure checklist "
                "before writing code. Separate routes, business services, storage and public "
                "files into small folders when applicable. Include README.md and .env.example "
                "for runtime settings. Test the actual production service used by the app, "
                "never a duplicate formula inside a test. In an isolated copy, change one "
                "business operation, confirm the tests fail for that reason, and rerun the "
                "original tests. Check the file tree against the checklist before handoff."
            )
        return context(event, routed)
    if event not in ("PostToolUse", "Stop"):
        return {}
    with tempfile.TemporaryDirectory(prefix="kasidit_") as directory:
        path = Path(directory) / "turn.jsonl"
        with path.open("w", encoding="utf-8") as stream:
            project(payload, stream)
        current = dict(payload, transcript_path=str(path))
        if event == "PostToolUse":
            if not path.stat().st_size:
                return {}
            return json.loads(shared("kasi-status-nudge.py", current) or "{}")
        # A blocked reply is provisional. Record only the accepted answer.
        decision = shared("kasi-main-check.py", current)
        if decision:
            return json.loads(decision)
        warning = shared("kasi-verify.py", current)
        shared("kasi-record.py", current)
        return {"systemMessage": warning} if warning else {}


if __name__ == "__main__":
    os.umask(0o077)
    print(json.dumps(dispatch(json.load(sys.stdin))))
