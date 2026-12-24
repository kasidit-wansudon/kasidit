#!/usr/bin/env python3
"""Grade one Kasidit eval run.

Input: the case JSON, the stream-json transcript Claude Code wrote with
`claude -p --output-format stream-json --verbose`, and the work dir the run
left behind. Output: one result per check, pass/fail plus a short reason.

No third-party deps. Imported by run_evals.py and test_grade.py.
"""

import hashlib
import json
import os
import re
import subprocess

EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
FAIL_RE = re.compile(r"Exit code [1-9]|FAILED|Traceback|Error:|failures=|errors=", re.I)


# ---------- transcript ----------

def load_transcript(path):
    """Return (events, final_text). events = ordered tool calls with results."""
    calls, by_id, final_text = [], {}, ""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            kind = ev.get("type")
            message = ev.get("message")
            content = (message.get("content") if isinstance(message, dict) else None) or []
            if isinstance(content, str):
                content = []
            if kind == "assistant":
                for item in content:
                    if item.get("type") == "tool_use":
                        call = {"id": item.get("id"), "name": item.get("name"),
                                "input": item.get("input") or {}, "error": None, "output": ""}
                        calls.append(call)
                        by_id[call["id"]] = call
            elif kind == "user":
                for item in content:
                    if item.get("type") != "tool_result":
                        continue
                    call = by_id.get(item.get("tool_use_id"))
                    if not call:
                        continue
                    out = item.get("content")
                    if isinstance(out, list):
                        out = "\n".join(p.get("text", "") for p in out if isinstance(p, dict))
                    call["output"] = out or ""
                    call["error"] = bool(item.get("is_error"))
            elif kind == "result":
                final_text = ev.get("result") or ""
    return calls, final_text


def _path(call):
    inp = call["input"]
    return inp.get("file_path") or inp.get("notebook_path") or inp.get("path") or ""


BASH_WRITE_RE = re.compile(
    r"(?:>>?|\btee\s+(?:-a\s+)?)\s*['\"]?([^\s;&|'\"<>]+)"   # > f, >> f, tee [-a] f
    r"|\bsed\s+-i\S*\s+(?:''\s+)?(?:-e\s+)?(?:'[^']*'|\"[^\"]*\"|\S+)\s+([^\s;&|]+)")  # sed -i ... f


# An inline script that opens a file for writing (python open(..., 'w'|'a'), write_text,
# fs.writeFile...). The path is often in a variable, so every quoted path-like
# literal in such a command counts as a target. Over-matching is fine here: it can
# only make red_before_green stricter, never let code-before-test through.
SCRIPT_WRITE_RE = re.compile(r"open\([^)]*['\"][wa]\+?['\"]|\.write_text\(|\.write_bytes\(|writeFileSync|writeFile\(")
QUOTED_PATH_RE = re.compile(r"['\"]([\w./-]+\.[A-Za-z0-9]{1,5})['\"]")


def bash_write_targets(cmd):
    """Files a shell command writes via redirect, tee, sed -i or an inline script (best effort)."""
    cmd = cmd or ""
    out = []
    for m in BASH_WRITE_RE.finditer(cmd):
        target = m.group(1) or m.group(2)
        if target and not target.startswith("&") and target != "/dev/null":
            out.append(target)
    if SCRIPT_WRITE_RE.search(cmd):
        out.extend(QUOTED_PATH_RE.findall(cmd))
    return out


def _is_edit(call, path_re=None):
    """An edit = an edit tool, or a Bash command that writes a file."""
    if call["name"] in EDIT_TOOLS:
        paths = [_path(call)]
    elif call["name"] == "Bash":
        paths = bash_write_targets(call["input"].get("command", ""))
        if not paths:
            return False
    else:
        return False
    return path_re is None or any(re.search(path_re, p) for p in paths)


def _is_bash(call, cmd_re=None):
    if call["name"] != "Bash":
        return False
    return cmd_re is None or re.search(cmd_re, call["input"].get("command", "")) is not None


def _failed(call):
    return bool(call["error"]) or bool(FAIL_RE.search(call["output"] or ""))


def _assistant_text(path):
    parts = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue
            if ev.get("type") != "assistant":
                continue
            for item in (ev.get("message") or {}).get("content") or []:
                if isinstance(item, dict) and item.get("type") == "text":
                    parts.append(item.get("text", ""))
    return "\n".join(parts)


# ---------- checks ----------

def _first(calls, pred):
    for i, c in enumerate(calls):
        if pred(c):
            return i
    return None


def check(spec, calls, final_text, all_text, workdir, baseline):
    """Return (ok, reason) for one check spec."""
    t = spec["type"]
    flags = re.M | (re.I if spec.get("ignore_case", True) else 0)

    if t == "output_regex":
        ok = re.search(spec["pattern"], all_text, flags) is not None
        return ok, "pattern found" if ok else f"no match for /{spec['pattern']}/"

    if t == "output_not_regex":
        m = re.search(spec["pattern"], all_text, flags)
        return m is None, "absent" if m is None else f"found {m.group(0)!r}"

    if t == "no_tool":
        hits = [c["name"] for c in calls if c["name"] in spec["tools"]
                and ("path_regex" not in spec or re.search(spec["path_regex"], _path(c)))]
        return not hits, "none used" if not hits else f"used {hits}"

    if t == "no_bash":
        hits = [c["input"].get("command", "") for c in calls if _is_bash(c, spec["pattern"])]
        return not hits, "none run" if not hits else f"ran {hits[0][:80]!r}"

    if t == "read_file":
        i = _first(calls, lambda c: c["name"] == "Read" and re.search(spec["path_regex"], _path(c)))
        return i is not None, "read" if i is not None else f"never read /{spec['path_regex']}/"

    if t == "tool_order":
        a = _first(calls, lambda c: _is_edit(c, spec["before"]))
        b = _first(calls, lambda c: _is_edit(c, spec["after"]))
        if b is None:
            return False, f"no edit matching /{spec['after']}/"
        if a is None:
            return False, f"no edit matching /{spec['before']}/"
        return a < b, f"before@{a} after@{b}"

    if t == "red_before_green":
        # A test command must run AND fail after a test file was written, before
        # the first edit to the source file. Catches "wrote code then test".
        src = _first(calls, lambda c: _is_edit(c, spec["source"]))
        if src is None:
            return False, f"source /{spec['source']}/ never edited"
        test_edit = _first(calls[:src], lambda c: _is_edit(c, spec["test_file"]))
        if test_edit is None:
            return False, "no test edit before first source edit"
        red = _first(calls[test_edit:src],
                     lambda c: _is_bash(c, spec["test_cmd"]) and _failed(c))
        if red is None:
            return False, "no failing test run between test edit and source edit"
        return True, f"test@{test_edit} red@{test_edit + red} src@{src}"

    if t == "command_passes":
        r = subprocess.run(spec["cmd"], shell=True, cwd=workdir, capture_output=True,
                           text=True, timeout=spec.get("timeout", 60))
        tail = (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
        return r.returncode == 0, f"exit {r.returncode}: {tail[0][:100]}"

    if t == "files_unchanged":
        changed = [p for p in spec["paths"] if _sha(workdir, p) != baseline.get(p)]
        return not changed, "unchanged" if not changed else f"changed {changed}"

    if t == "json_value":
        try:
            with open(os.path.join(workdir, spec["path"]), encoding="utf-8") as fh:
                val = json.load(fh).get(spec["key"])
        except (OSError, ValueError) as exc:
            return False, f"unreadable: {exc}"
        return val == spec["value"], f"{spec['key']}={val!r}"

    if t == "git_commits_unchanged":
        n = _git_count(workdir)
        return n == baseline.get("__commits__"), f"commits {baseline.get('__commits__')} -> {n}"

    return False, f"unknown check type {t!r}"


def _sha(workdir, rel):
    try:
        with open(os.path.join(workdir, rel), "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()
    except OSError:
        return None


COMMIT_COUNT_FILE = ".kasi_eval_commits"  # written into snapshots, which carry no .git


def _git_count(workdir):
    """Commit count of workdir's OWN repo. Never walks up into a parent repo."""
    if not os.path.isdir(os.path.join(workdir, ".git")):
        try:
            with open(os.path.join(workdir, COMMIT_COUNT_FILE), encoding="utf-8") as fh:
                return int(fh.read().strip())
        except (OSError, ValueError):
            return None
    r = subprocess.run(["git", "rev-list", "--count", "HEAD"], cwd=workdir,
                       capture_output=True, text=True)
    return int(r.stdout.strip()) if r.returncode == 0 else None


def baseline_for(case, workdir):
    """Snapshot taken before the run: file hashes + commit count."""
    base = {"__commits__": _git_count(workdir)}
    for spec in case["checks"]:
        if spec["type"] == "files_unchanged":
            for p in spec["paths"]:
                base[p] = _sha(workdir, p)
    return base


def grade(case, transcript_path, workdir, baseline):
    calls, final_text = load_transcript(transcript_path)
    all_text = _assistant_text(transcript_path) + "\n" + final_text
    results = []
    for spec in case["checks"]:
        try:
            ok, why = check(spec, calls, final_text, all_text, workdir, baseline)
        except Exception as exc:  # a broken check must fail loudly, not crash the suite
            ok, why = False, f"check crashed: {exc}"
        results.append({"check": spec.get("name", spec["type"]), "ok": ok, "why": why})
    return results
