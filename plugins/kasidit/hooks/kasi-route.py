#!/usr/bin/env python3
"""
kasi-route.py — UserPromptSubmit hook

Classify incoming user message + query route-memory → inject 1-line recommendation
into context. Keeps LLM side dumb and thin. All logic runs here.

Output (stdout, appended to turn context by Claude Code hook system):
  [kasidit] kind=<kind> mode=<recommended> history=<n_pass>/<n_total> avg_turns=<x>
  [kasidit main] always: ...     ← `## Always` from main.md, every prompt
  [kasidit main] reply language not set ...  ← until onboarding step 1 is done

Off-topic prompt with no history → only the main.md lines (language rule + Always).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from collections import defaultdict
from typing import List, Optional, Tuple

from kasi_records import records, valid_route

try:
    from kasi_mainfile import load_always, reply_language
except ImportError:  # helper not installed yet — routing must still work
    def load_always(cwd):
        return ""

    def reply_language(cwd):
        return "unknown"

CENTER = Path(os.environ.get("KASIDIT_CENTER",
    os.path.expanduser("~/.claude/skills/kasidit/center")))
MEM_FILE = CENTER / "route-memory.jsonl"

KEYWORDS = {
    "security": ("security-audit", "ultra"),
    "owasp": ("security-audit", "ultra"),
    "cve": ("security-audit", "ultra"),
    "migration": ("migration", "ultra"),
    "audit": ("audit", "full"),
    "review": ("review", "full"),
    "refactor": ("refactor", "full"),
    "perf": ("perf", "full"),
    "n+1": ("perf", "full"),
    "bug": ("bug-fix", "lite"),
    "fix": ("bug-fix", "lite"),
    "error": ("bug-fix", "lite"),
    "slow": ("perf", "lite"),
    "ui": ("ui", "lite"),
    "css": ("ui", "lite"),
    "layout": ("ui", "lite"),
    "rename": ("refactor-rename", "router"),
    "question": ("question", "router"),
    "explain": ("question", "router"),
    "what is": ("question", "router"),
    "how do i": ("question", "lite"),
}


UI_RE = re.compile(r"\b(ui|ux|css|layout|grid|button|page|screen|mobile|responsive|design|modal|scroll|dropdown|select|table|form|picker|toast|menu|tabs?|card|style|theme|icon|font|color|colour)\b"
                   r"|ปุ่ม|หน้าจอ|หน้าเว็บ|ดีไซน์|ฟอนต์|ไอคอน|เลย์เอาต์|สีปุ่ม|สีพื้น", re.I)


BUILD_RE = re.compile(r"\b(build|create|scaffold|new (app|project|service|api|feature)|structure|architecture|restructure|reorgani[sz]e|boilerplate|starter|set ?up)\b"
                      r"|สร้าง|ทำแอป|ทำเว็บ|ทำระบบ|โครงสร้าง|ขึ้นโปรเจกต์", re.I)


CHROME_RE = re.compile(r"\bchrome\b(?![\w-])|โครม(?!า)", re.I)


def classify(msg: str) -> Tuple[str, str]:
    m = msg.lower()
    for kw, (kind, mode) in KEYWORDS.items():
        if re.search(r'\b' + re.escape(kw) + r'\b', m):
            return kind, mode
    return "unclassified", "router"


def load_memory() -> List[dict]:
    try:
        with MEM_FILE.open("rb") as f:
            return [row for row in records(f) if valid_route(row)]
    except OSError:
        return []


def shortest_successful_mode(kind: str, records: List[dict]) -> Optional[dict]:
    matches = [r for r in records if r.get("kind") == kind and r.get("outcome") == "pass"]
    if not matches:
        return None
    by_mode = defaultdict(list)
    for r in matches:
        by_mode[r.get("mode_used", "router")].append(r)
    ranked = []
    for mode, rs in by_mode.items():
        avg_turns = sum(r.get("turns", 0) for r in rs) / len(rs)
        ranked.append({"mode": mode, "n_pass": len(rs), "avg_turns": avg_turns})
    ranked.sort(key=lambda x: (x["avg_turns"], -x["n_pass"]))
    return ranked[0]


def main():
    payload = json.load(sys.stdin) if not sys.stdin.isatty() else {}
    msg = payload.get("prompt", "") or " ".join(sys.argv[1:])
    if not msg.strip():
        return

    kind, default_mode = classify(msg)
    records = load_memory()
    best = shortest_successful_mode(kind, records)

    line = None
    if best and best["n_pass"] >= 3:
        total = sum(1 for r in records if r.get("kind") == kind)
        line = (f"[kasidit] kind={kind} mode={best['mode']} "
                f"history={best['n_pass']}/{total} avg_turns={best['avg_turns']:.1f}")
    elif kind != "unclassified":
        line = f"[kasidit] kind={kind} mode={default_mode} [low-history]"

    if line:
        print(line)

    # UI prompts get the UI-sense checklist, whatever kind won the classify race.
    if "<task-notification>" not in msg and (kind == "ui" or UI_RE.search(msg)):
        ck = os.path.expanduser("~/.claude/skills/kasidit/center/checklists/ui-sense.md")
        if os.path.exists(ck):
            print("[kasidit ui-sense]")
            print(open(ck, encoding="utf-8").read().strip())

    # Build / scaffold / restructure prompts get the structure-sense checklist.
    if "<task-notification>" not in msg and BUILD_RE.search(msg):
        ck = os.path.expanduser("~/.claude/skills/kasidit/center/checklists/structure-sense.md")
        if os.path.exists(ck):
            print("[kasidit structure-sense]")
            print(open(ck, encoding="utf-8").read().strip())

    # Plain `open -a` focuses a headless test Chrome and shows no window.
    if "<task-notification>" not in msg and CHROME_RE.search(msg):
        print("[kasidit chrome] to open Chrome, or when Claude in Chrome is not connected: "
              "bash ~/.claude/skills/kasidit/scripts/kasi_chrome.sh [url] — never `open -a`, never kill Chrome.")

    # Pinned rules ride on every prompt, classified or not — they fade otherwise.
    cwd = payload.get("cwd")
    if not reply_language(cwd):
        print("[kasidit main] reply language not set — ask the user which language to reply in "
              "before anything else (onboarding step 1).")
    always = load_always(cwd)
    if always:
        print("[kasidit main] always:")
        print(always)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
