#!/usr/bin/env python3
"""
kasi-record.py — Stop hook

Reads `transcript_path` from the Stop payload and reconstructs the current
turn's assistant text via kasi_transcript.read_turn() — the payload
itself carries no `assistant_text` field (see P0-1 audit, 2026-08-02).

Incremental backend save. AI emits tiny structured lines at mission end or
pattern discovery; this hook parses them out of assistant text and appends
to the appropriate backend store. Cost per mission: ~20-50 tokens on AI side.
Compounds into a rich router memory and pattern library over time.

Recognised emit formats (AI prints these as plain text in final output):

  [kasidit-log] kind=<kind> mode=<mode> turns=<n> outcome=<pass|fail|partial>
  [kasidit-pattern] name=<slug> file=<path> note=<short>
  [kasidit-memory] fact=<short-sentence>
  [kasidit-rule] scope=<project|global> rule=<short>

Lines are extracted by this hook to append to backend JSONL stores. They
remain visible in the assistant output as harmless telemetry breadcrumbs
(not removed from context).

Storage:
  route-memory.jsonl    ← [kasidit-log]
  patterns.jsonl        ← [kasidit-pattern]
  memory.jsonl          ← [kasidit-memory]
  rules.jsonl           ← [kasidit-rule]  (scope=project writes .kasidit/rules.jsonl)
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kasi_records import records, valid_route
from kasi_transcript import read_turn  # noqa: E402

CENTER = Path(os.environ.get("KASIDIT_CENTER",
    os.path.expanduser("~/.claude/skills/kasidit/center")))
ERROR_LOG = CENTER / "hook-errors.log"


def _log_error(hook: str, exc: Exception) -> None:
    try:
        CENTER.mkdir(parents=True, exist_ok=True)
        with ERROR_LOG.open("a") as f:
            f.write(json.dumps({
                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                "hook": hook,
                "error": repr(exc),
            }) + "\n")
    except Exception:
        pass

EMIT_RE = re.compile(r" {0,3}\[kasidit-(log|pattern|memory|rule)\][ \t]+(.+)")
FENCE = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
KV_RE = re.compile(r'(\w+)=("[^"]*"|[^\s"`]+)(?:\s+|$)')
NUMERIC_KEYS = {"turns", "tokens", "rounds", "n"}
MODE_ALIAS = {"mode": "mode_used"}
REQUIRED = {"memory": ("fact",), "rule": ("rule",), "pattern": ("name", "file", "note")}


def markers(text):
    fence = ""
    for line in text.splitlines():
        delimiter = FENCE.fullmatch(line)
        if delimiter:
            run, tail = delimiter.groups()
            if not fence:
                fence = run
            elif run.startswith(fence) and not tail.strip():
                fence = ""
        elif not fence:
            match = EMIT_RE.fullmatch(line)
            if match:
                yield match.groups()


def parse_kv(body: str) -> dict:
    out = {}
    pos = 0
    while pos < len(body):
        match = KV_RE.match(body, pos)
        if not match:
            return {}
        pos = match.end()
        key, value = match.groups()
        key = MODE_ALIAS.get(key, key)
        if key in out or key in ("ts", "turn_key"):
            return {}
        if value.startswith('"'):
            value = value[1:-1]
        else:
            value = value.rstrip(".,;:")
        if not value.strip() or (value.startswith("<") and value.endswith(">")):
            return {}
        if key in NUMERIC_KEYS:
            try:
                value = int(value)
            except ValueError:
                return {}
        out[key] = value
    return out


def append_jsonl(path: Path, record: dict) -> bool:
    """Serialize retries across hook processes without rewriting existing history."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        for previous in records(f):
            previous.pop("ts", None)
            if previous == record:
                return False
        # Preserve even a torn last line as a separate row.
        if f.tell():
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                f.write(b"\n")
        row = {"ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **record}
        f.write((json.dumps(row, ensure_ascii=False) + "\n").encode())
    return True


_PROJECT_KASIDIT: Optional[Path] = None


def _project_kasidit_dir() -> Path:
    """Resolve the project-scope .kasidit dir. Prefers the value set by main()
    (derived from payload cwd); falls back to env var or current working dir."""
    if _PROJECT_KASIDIT is not None:
        return _PROJECT_KASIDIT
    return Path(os.environ.get("KASIDIT_PROJECT_DIR",
        os.path.join(os.getcwd(), ".kasidit")))


def route_store(kind: str, scope: str) -> Path:
    if kind == "log":
        return CENTER / "route-memory.jsonl"
    if kind == "pattern":
        return CENTER / "patterns.jsonl"
    if kind == "memory":
        return CENTER / "memory.jsonl"
    if kind == "rule":
        if scope == "project":
            return _project_kasidit_dir() / "rules.jsonl"
        return CENTER / "rules.jsonl"
    return CENTER / "misc.jsonl"


def main():
    global _PROJECT_KASIDIT
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return

    cwd = payload.get("cwd") or os.environ.get("KASIDIT_PROJECT_DIR") or os.getcwd()
    # If KASIDIT_PROJECT_DIR is set, it already points at the .kasidit dir
    # directly (per original semantics); otherwise append ".kasidit".
    if os.environ.get("KASIDIT_PROJECT_DIR"):
        _PROJECT_KASIDIT = Path(os.environ["KASIDIT_PROJECT_DIR"])
    else:
        _PROJECT_KASIDIT = Path(cwd) / ".kasidit"

    transcript_path = payload.get("transcript_path") or ""
    if not transcript_path or not Path(transcript_path).exists():
        return
    text, _tool_events, prompt_id = read_turn(transcript_path)
    if "[kasidit-" not in text:
        return

    appended = 0
    for kind, body in markers(text):
        kv = parse_kv(body.strip())
        scope = kv.pop("scope", "global")
        if scope not in ("global", "project"):
            continue
        if kind == "log":
            if not valid_route(kv):
                continue
            turn = payload.get("turn_id") or prompt_id
            if turn:
                identity = json.dumps([payload.get("session_id"), turn])
                kv["turn_key"] = hashlib.sha256(identity.encode()).hexdigest()
        elif not all(kv.get(field) for field in REQUIRED[kind]):
            continue
        appended += append_jsonl(route_store(kind, scope), kv)

    if appended:
        print(f"[kasidit-record] +{appended} backend entries saved")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        _log_error("kasi-record", exc)
