#!/usr/bin/env python3
"""Run Kasidit behaviour evals against a real Claude Code session.

Each case copies a fixture project into a temp dir, makes it a git repo,
runs `claude -p` with this repo's plugin loaded, then grades the transcript
and the files left behind (see grade.py).

Usage:
  python3 evals/run_evals.py                       # all cases, model sonnet
  python3 evals/run_evals.py --case tdd_toggle_on   # one case (substring match)
  python3 evals/run_evals.py --repeat 3 --model haiku
  python3 evals/run_evals.py --dry-run             # print the commands only
  python3 evals/run_evals.py --regrade evals/results/<stamp>   # re-grade saved runs, no model calls

Isolation:
  - always: --plugin-dir <repo>/plugins/kasidit, --setting-sources project
    (your user settings, hooks and installed plugins are not loaded),
    --strict-mcp-config, --no-session-persistence.
  - with ANTHROPIC_API_KEY set: also --bare (no ~/.claude/CLAUDE.md, no auto-memory).
    Without it the run uses your Claude login and your global CLAUDE.md still loads;
    the report says "isolation: partial".

Costs real model usage. Exit 0 = every check of every run passed.
"""

import argparse
import datetime as dt
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
PLUGIN = os.path.join(REPO, "plugins", "kasidit")
sys.path.insert(0, HERE)
import grade  # noqa: E402

ALLOWED = ["Read", "Grep", "Glob", "Edit", "Write", "Skill", "TodoWrite",
           "Bash(python3:*)", "Bash(python:*)", "Bash(ls:*)", "Bash(cat:*)", "Bash(mkdir:*)",
           "Bash(git status:*)", "Bash(git diff:*)", "Bash(git log:*)"]


def load_cases(filt):
    out = []
    for name in sorted(os.listdir(os.path.join(HERE, "cases"))):
        if name.endswith(".json") and (not filt or filt in name):
            with open(os.path.join(HERE, "cases", name), encoding="utf-8") as fh:
                out.append(json.load(fh))
    return out


def prepare(case):
    work = tempfile.mkdtemp(prefix=f"kasi_eval_{case['id']}_")
    shutil.copytree(os.path.join(HERE, "fixtures", case["fixture"]), work, dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))
    for rel, text in (case.get("setup_files") or {}).items():
        path = os.path.join(work, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text)
    git = ["git", "-c", "user.name=kasi-eval", "-c", "user.email=eval@localhost"]
    subprocess.run(git + ["init", "-q"], cwd=work, check=True)
    subprocess.run(git + ["add", "-A"], cwd=work, check=True)
    subprocess.run(git + ["commit", "-qm", "fixture"], cwd=work, check=True)
    return work


def command(case, model):
    cmd = ["claude", "-p", case["prompt"], "--output-format", "stream-json", "--verbose",
           "--model", model, "--plugin-dir", PLUGIN, "--setting-sources", "project",
           "--strict-mcp-config", "--no-session-persistence",
           "--permission-mode", "acceptEdits", "--allowedTools", *ALLOWED]
    if os.environ.get("ANTHROPIC_API_KEY"):
        cmd.insert(1, "--bare")
    return cmd


def run_one(case, model, out_dir, run_no, keep):
    work = prepare(case)
    base = grade.baseline_for(case, work)
    tpath = os.path.join(out_dir, f"{case['id']}.{run_no}.jsonl")
    started = dt.datetime.now()
    timed_out = False
    with open(tpath, "w", encoding="utf-8") as fh:
        try:
            subprocess.run(command(case, model), cwd=work, stdout=fh, stderr=subprocess.STDOUT,
                           timeout=case.get("timeout_s", 600), stdin=subprocess.DEVNULL)
        except subprocess.TimeoutExpired:
            timed_out = True
    secs = (dt.datetime.now() - started).total_seconds()
    results = grade.grade(case, tpath, work, base)
    if timed_out:
        results.append({"check": "finished in time", "ok": False, "why": f"timeout {case.get('timeout_s')}s"})
    rec = {"case": case["id"], "run": run_no, "seconds": round(secs, 1), "workdir": work,
           "transcript": tpath, "baseline": base, "results": results,
           "passed": all(r["ok"] for r in results)}
    if not keep:
        snap = os.path.join(out_dir, f"{case['id']}.{run_no}.work")
        shutil.copytree(work, snap, ignore=shutil.ignore_patterns(".git", "__pycache__"))
        with open(os.path.join(snap, grade.COMMIT_COUNT_FILE), "w", encoding="utf-8") as fh:
            fh.write(str(grade._git_count(work)))
        shutil.rmtree(work, ignore_errors=True)
        rec["workdir"] = snap
    return rec


def print_report(records, model, isolation):
    print(f"\nmodel: {model}   isolation: {isolation}")
    cases = {}
    for r in records:
        cases.setdefault(r["case"], []).append(r)
    total = passed = 0
    for cid, runs in cases.items():
        ok = sum(r["passed"] for r in runs)
        total += len(runs)
        passed += ok
        print(f"\n{'PASS' if ok == len(runs) else 'FAIL'}  {cid}  {ok}/{len(runs)} runs")
        for r in runs:
            for c in r["results"]:
                mark = "  ok " if c["ok"] else "  XX "
                print(f"   {mark}{c['check']}: {c['why']}")
    print(f"\n{passed}/{total} runs passed")
    return passed == total


def regrade(stamp_dir):
    with open(os.path.join(stamp_dir, "summary.json"), encoding="utf-8") as fh:
        summary = json.load(fh)
    cases = {c["id"]: c for c in load_cases(None)}
    for rec in summary["records"]:
        rec["results"] = grade.grade(cases[rec["case"]], rec["transcript"], rec["workdir"], rec["baseline"])
        rec["passed"] = all(r["ok"] for r in rec["results"])
    return summary


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case")
    ap.add_argument("--model", default="sonnet")
    ap.add_argument("--repeat", type=int, default=1)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--keep", action="store_true", help="keep temp work dirs instead of snapshotting")
    ap.add_argument("--regrade", metavar="RESULTS_DIR")
    a = ap.parse_args()

    if a.regrade:
        s = regrade(a.regrade)
        sys.exit(0 if print_report(s["records"], s["model"], s["isolation"]) else 1)

    cases = load_cases(a.case)
    if not cases:
        sys.exit("no cases match")
    isolation = "full (--bare)" if os.environ.get("ANTHROPIC_API_KEY") else "partial (global CLAUDE.md loads)"
    if a.dry_run:
        for c in cases:
            print(c["id"], " ".join(json.dumps(x) if " " in x else x for x in command(c, a.model)))
        return

    stamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = os.path.join(HERE, "results", stamp)
    os.makedirs(out_dir)
    records = []
    for c in cases:
        for n in range(1, a.repeat + 1):
            print(f"running {c['id']} #{n} ...", flush=True)
            records.append(run_one(c, a.model, out_dir, n, a.keep))
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"model": a.model, "isolation": isolation, "records": records}, fh, indent=2)
    ok = print_report(records, a.model, isolation)
    print(f"saved: {out_dir}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
