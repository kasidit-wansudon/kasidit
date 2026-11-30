#!/usr/bin/env bash
# kasi_delegate.sh — Kasidit /kasi-delegate bridge.
# Hand a task to GPT (OpenAI Codex CLI) or Gemini (Google Antigravity CLI `agy`).
# Claude plans and reviews; this script only runs the other model, headless and sandboxed.
#
# Usage:
#   kasi_delegate.sh <gpt|gemini|both> <write|read|image> <workdir> <prompt-file|-> [image-basename]
#
#   write  - may edit files inside <workdir> only; shell commands are blocked (Claude runs tests)
#   read   - read-only: answers, reviews, plans; no file changes
#   image  - generate an image; saved as <workdir>/<engine>_<image-basename>.<ext>
#   both   - run GPT and Gemini in parallel with the same prompt (for comparing)
#
# Never passes --dangerously-skip-permissions / --dangerously-bypass-approvals-and-sandbox.
set -euo pipefail

AGY="${AGY_BIN:-$HOME/.local/bin/agy}"
CODEX="${CODEX_BIN:-$(command -v codex || echo /opt/homebrew/bin/codex)}"
BRAIN="$HOME/.gemini/antigravity-cli/brain"
TIMEOUT="${KASI_DELEGATE_TIMEOUT:-600}"

die() { echo "kasi-delegate: $*" >&2; exit 2; }

# ---- Global share settings (Kasidit center config) ------------------------------
# Global:  ~/.claude/skills/kasidit/center/config.json  -> "delegate": {enabled, share{claude,gpt,gemini}}
# Project: <workdir>/.kasidit/config.json "delegate" key overrides the global one.
#   kasi_delegate.sh config show [workdir]
#   kasi_delegate.sh config set claude=40 gpt=30 gemini=30      (must add up to 100)
#   kasi_delegate.sh config on|off
#   kasi_delegate.sh config strategy auto|random                 (auto = Claude decides per task)
#   kasi_delegate.sh config modes image                          (only these modes may be delegated)
#   kasi_delegate.sh pick <write|read|image> [workdir]           -> auto | claude | gpt | gemini
#   kasi_delegate.sh log <claude|gpt|gemini|skip> <mode> [note]  (record who did a task)
#   kasi_delegate.sh stats [days]                                (actual split vs target, default 7 days)
CENTER_CFG="${KASI_CENTER_CONFIG:-$HOME/.claude/skills/kasidit/center/config.json}"
DELEGATE_LOG="${KASI_DELEGATE_LOG:-$HOME/.claude/skills/kasidit/center/logs/delegate.jsonl}"

delegate_cfg() {  # $1 = action, rest = args
  python3 -I - "$CENTER_CFG" "$DELEGATE_LOG" "$@" <<'PY'
import json, os, sys, random, datetime
cfg_path, log_path, action, args = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
DEFAULT = {"enabled": False, "strategy": "auto", "modes": ["image"], "share": {"claude": 0, "gpt": 70, "gemini": 30}}

def load(p):
    try:
        with open(p) as f: return json.load(f)
    except FileNotFoundError: return {}

def save(c):
    c["last_changed"] = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(cfg_path, "w") as f: json.dump(c, f, indent=2); f.write("\n")

def effective(workdir):
    g = load(cfg_path).get("delegate") or DEFAULT
    src = "global"
    if workdir:
        proj = os.path.join(workdir, ".kasidit", "config.json")
        pd = load(proj).get("delegate") if os.path.exists(proj) else None
        if pd:
            g = {**g, **pd, "share": {**g.get("share", {}), **pd.get("share", {})}}
            src = "project " + proj
    return g, src

if action == "show":
    d, src = effective(args[0] if args else None)
    s = d.get("share", {})
    print(f"source: {src}")
    print(f"enabled: {d.get('enabled', True)}")
    print(f"strategy: {d.get('strategy', 'random')}")
    print(f"modes:    {', '.join(d.get('modes', ['image']))}  (other modes -> claude)")
    for k in ("claude", "gpt", "gemini"):
        print(f"{k:7s} {s.get(k, 0):3d}%  " + "#" * (s.get(k, 0) // 5))
elif action == "set":
    c = load(cfg_path); d = c.get("delegate") or json.loads(json.dumps(DEFAULT))
    share = dict(d.get("share", {}))
    for a in args:
        k, _, v = a.partition("=")
        if k not in ("claude", "gpt", "gemini") or not v.isdigit():
            sys.exit(f"bad value '{a}' (use claude=N gpt=N gemini=N)")
        share[k] = int(v)
    if sum(share.values()) != 100:
        sys.exit(f"shares must add up to 100, got {sum(share.values())}: {share}")
    d["share"] = share; c["delegate"] = d; save(c)
    print("saved:", share)
elif action in ("on", "off"):
    c = load(cfg_path); d = c.get("delegate") or json.loads(json.dumps(DEFAULT))
    d["enabled"] = action == "on"; c["delegate"] = d; save(c)
    print("delegate enabled:", d["enabled"])
elif action == "modes":
    ok = ("write", "read", "image")
    if not args or any(a not in ok for a in args):
        sys.exit("use: config modes <write|read|image> ...   e.g. config modes image")
    c = load(cfg_path); d = c.get("delegate") or json.loads(json.dumps(DEFAULT))
    d["modes"] = list(dict.fromkeys(args)); c["delegate"] = d; save(c)
    print("modes:", ", ".join(d["modes"]))
elif action == "strategy":
    if not args or args[0] not in ("auto", "random"):
        sys.exit("use: config strategy auto|random")
    c = load(cfg_path); d = c.get("delegate") or json.loads(json.dumps(DEFAULT))
    d["strategy"] = args[0]; c["delegate"] = d; save(c)
    print("strategy:", args[0])
elif action == "log":
    if not args or args[0] not in ("claude", "gpt", "gemini", "skip"):
        sys.exit("use: log <claude|gpt|gemini|skip> <mode> [note]")
    os.makedirs(os.path.dirname(log_path), exist_ok=True)
    rec = {"ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "engine": args[0], "mode": args[1] if len(args) > 1 else "write",
           "note": " ".join(args[2:])[:200], "cwd": os.getcwd()}
    with open(log_path, "a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print("logged:", rec["engine"], rec["mode"])
elif action == "stats":
    days = int(args[0]) if args and args[0].isdigit() else 7
    d, _ = effective(None)
    since = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=days)
    counts = {"claude": 0, "gpt": 0, "gemini": 0}; skipped = 0
    try:
        for line in open(log_path):
            try: r = json.loads(line)
            except ValueError: continue
            ts = datetime.datetime.strptime(r["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc)
            if ts < since: continue
            if r["engine"] == "skip": skipped += 1
            elif r["engine"] in counts: counts[r["engine"]] += 1
    except FileNotFoundError: pass
    total = sum(counts.values())
    print(f"last {days} days: {total} tasks done, {skipped} skipped (strategy: {d.get('strategy','random')})")
    tgt = d.get("share", {})
    for k in ("claude", "gpt", "gemini"):
        pct = round(100 * counts[k] / total) if total else 0
        print(f"{k:7s} actual {pct:3d}% ({counts[k]})  target {tgt.get(k,0):3d}%")
    add_t = tgt.get("gpt", 0) + tgt.get("gemini", 0)
    add_a = round(100 * (counts["gpt"] + counts["gemini"]) / total) if total else 0
    print(f"add-ons actual {add_a}%  target {add_t}%")
elif action == "pick":
    mode = args[0] if args else "write"
    d, _ = effective(args[1] if len(args) > 1 else None)
    if not d.get("enabled", True):
        print("claude"); sys.exit(0)
    if mode not in d.get("modes", ["image"]):
        print("claude"); sys.exit(0)  # this mode is not delegated: Claude does it
    if d.get("strategy", "random") == "auto":
        print("auto"); sys.exit(0)
    s = {k: max(0, int(v)) for k, v in d.get("share", {}).items()}
    if mode == "image":
        s["claude"] = 0  # Claude cannot generate images
    pool = {k: v for k, v in s.items() if v > 0}
    if not pool:
        print("gpt" if mode == "image" else "claude"); sys.exit(0)
    print(random.choices(list(pool), weights=list(pool.values()))[0])
else:
    sys.exit("unknown config action")
PY
}

case "${1:-}" in
  config)
    shift; act="${1:-show}"; shift || true
    delegate_cfg "$act" "$@"; exit $?;;
  pick)
    shift; delegate_cfg pick "${1:-write}" "${2:-}"; exit $?;;
  log)
    shift; delegate_cfg log "$@"; exit $?;;
  stats)
    shift; delegate_cfg stats "${1:-7}"; exit $?;;
esac

[ $# -ge 4 ] || die "usage: kasi_delegate.sh <gpt|gemini|both> <write|read|image> <workdir> <prompt-file|-> [image-basename]"
ENGINE="$1"; MODE="$2"; WORKDIR="$3"; PROMPT_SRC="$4"; IMG="${5:-image}"

case "$ENGINE" in gpt|gemini|both) ;; *) die "engine must be gpt, gemini or both";; esac
case "$MODE" in write|read|image) ;; *) die "mode must be write, read or image";; esac
[ -d "$WORKDIR" ] || die "workdir not found: $WORKDIR"
WORKDIR="$(cd "$WORKDIR" && pwd)"

if [ "$PROMPT_SRC" = "-" ]; then PROMPT="$(cat)"; else [ -f "$PROMPT_SRC" ] || die "prompt file not found"; PROMPT="$(cat "$PROMPT_SRC")"; fi
[ -n "$PROMPT" ] || die "empty prompt"

run_gpt() {
  local p="$1" sandbox
  [ -x "$CODEX" ] || die "codex not found"
  case "$MODE" in
    write) sandbox=workspace-write
           p="$p

Rules: edit files only inside this folder. Do not commit. Finish with a short list of files you changed.";;
    read)  sandbox=read-only;;
    image) sandbox=workspace-write
           p="Use your built-in image generation tool (not code, not SVG, not a script) to generate this image and save it in the current folder as gpt_${IMG}.png. If you have no image generation tool, reply exactly NO_IMAGE_TOOL and do nothing.

Prompt: $p";;
  esac
  (cd "$WORKDIR" && timeout "$TIMEOUT" "$CODEX" exec --skip-git-repo-check -s "$sandbox" "$p" </dev/null)
}

run_gemini() {
  local p="$1" mode marker
  [ -x "$AGY" ] || die "agy not found (install: curl -fsSL https://antigravity.google/cli/install.sh | bash, then run agy once to sign in)"
  case "$MODE" in
    write) mode=accept-edits
           p="$p

Rules: create and edit files ONLY with your file-writing/editing tools (write_file, edit). Do NOT use the shell or any terminal command - shell commands are blocked here and will make the task fail. Edit files only inside this folder. Do not commit. Finish with a short list of files you changed.";;
    read)  mode=plan;;
    image) mode=accept-edits
           p="Use your image generation tool (not code, not SVG) to generate this image and save it in the current folder as gemini_${IMG}.png.

Prompt: $p";;
  esac
  marker="$(mktemp)"
  (cd "$WORKDIR" && timeout "$TIMEOUT" "$AGY" -p "$p" --mode "$mode" --sandbox </dev/null) || true
  if [ "$MODE" = image ]; then
    # agy returns before its image subagent finishes and saves into its brain dir, not cwd.
    local f="" i
    for i in $(seq 1 60); do
      f="$(find "$BRAIN" "$WORKDIR" -newer "$marker" -type f \( -iname "gemini_${IMG}*.png" -o -iname "gemini_${IMG}*.jpg" -o -iname "gemini_${IMG}*.jpeg" -o -iname "gemini_${IMG}*.webp" \) -not -path '*/.system_generated/*' 2>/dev/null | head -1)"
      [ -n "$f" ] && break
      sleep 3
    done
    if [ -n "$f" ]; then
      local ext="${f##*.}" dest="$WORKDIR/gemini_${IMG}.${f##*.}"
      [ "$f" != "$dest" ] && cp "$f" "$dest"
      echo "GEMINI_IMAGE=$dest"
    else
      echo "GEMINI_IMAGE=NOT_FOUND" >&2
    fi
  fi
  rm -f "$marker"
}

NOTE="$(printf '%s' "$PROMPT" | head -c 80 | tr '\n' ' ')"
case "$ENGINE" in
  gpt)    run_gpt "$PROMPT"; (cd "$WORKDIR" && delegate_cfg log gpt "$MODE" "$NOTE" >/dev/null);;
  gemini) run_gemini "$PROMPT"; (cd "$WORKDIR" && delegate_cfg log gemini "$MODE" "$NOTE" >/dev/null);;
  both)
    out_g="$(mktemp)"; out_m="$(mktemp)"
    run_gpt "$PROMPT" >"$out_g" 2>&1 & pid_g=$!
    run_gemini "$PROMPT" >"$out_m" 2>&1 & pid_m=$!
    wait $pid_g || true; wait $pid_m || true
    (cd "$WORKDIR" && delegate_cfg log gpt "$MODE" "$NOTE" >/dev/null && delegate_cfg log gemini "$MODE" "$NOTE" >/dev/null)
    echo "===== GPT (Codex) ====="; tail -20 "$out_g"
    echo "===== Gemini (Antigravity) ====="; tail -20 "$out_m"
    rm -f "$out_g" "$out_m";;
esac

if [ "$MODE" = image ]; then
  echo "===== images in $WORKDIR ====="
  ls -1 "$WORKDIR" | grep -E "^(gpt|gemini)_${IMG}\." || echo "(none found)"
fi
