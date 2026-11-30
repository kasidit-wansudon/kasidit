---
description: Delegate mode — Claude plans and reviews, GPT (Codex CLI) and Gemini (Antigravity CLI) execute; global share settings with an auto strategy
---

Claude stays the one the user talks to. Claude **plans**, hands execution to **GPT** (OpenAI Codex CLI) or **Gemini** (Google Antigravity CLI `agy`), then **reviews** before reporting. Claude owns the result: never forward their output as done without checking it.

**Usage:** `/kasi-delegate [config|stats|<task>]`

| Form | What it does |
|------|--------------|
| `/kasi-delegate` | show current settings (`config show`) and recent split (`stats`) |
| `/kasi-delegate config set claude=40 gpt=30 gemini=30` | set the global shares (must total 100) |
| `/kasi-delegate config on` / `off` | enable / disable delegation (default **off** — it sends code to third parties) |
| `/kasi-delegate config strategy auto\|random` | `auto` = Claude decides per sub-task (default); `random` = weighted pick |
| `/kasi-delegate config modes image` | which modes may leave Claude at all (default **image** only; `write read image` = full delegation) |
| `/kasi-delegate stats [days]` | actual split vs target |
| `/kasi-delegate <task>` | run a mission in delegate mode |

**Bridge script:** `~/.claude/skills/kasidit/scripts/kasi_delegate.sh`

```bash
S=~/.claude/skills/kasidit/scripts/kasi_delegate.sh
$S <gpt|gemini|both> <write|read|image> <workdir> <prompt-file|-> [image-basename]
$S config show [workdir] | config set k=N ... | config on|off | config strategy auto|random | config modes image
$S pick <write|read|image> [workdir]      # auto | claude | gpt | gemini
$S log <claude|gpt|gemini|skip> <mode> [note]
$S stats [days]
```

- `write` — edits files inside `<workdir>` only; shell commands are blocked, so **Claude runs tests/lint itself**.
- `read` — read-only answer / review / plan.
- `image` — image generation; saved as `<workdir>/gpt_<name>.png` and `gemini_<name>.<ext>` (Gemini's file is fetched from Antigravity's brain dir).
- `both` — same prompt to both engines in parallel, for comparisons.
- Runs take minutes: use a long Bash timeout (≥ 600000 ms) or run in the background.

**Default (v0.18.1): image-only.** `modes` defaults to `["image"]` with shares gpt 70 / gemini 30: Claude writes all code, reads, reviews and plans itself, and `pick write|read` always returns `claude`. Only image rendering is delegated. Widen with `config modes write read image` (then the strategy rules below apply to code too). An explicit engine from the user ("let GPT write this") still overrides for that task.

**Settings:** global in `~/.claude/skills/kasidit/center/config.json` → `"delegate": {enabled, strategy, modes, share{claude,gpt,gemini}}`. A project overrides with a `"delegate"` key in `.kasidit/config.json`. Usage log: `center/logs/delegate.jsonl` (GPT/Gemini runs log themselves; log Claude-done and skipped tasks with `log`).

**Strategy `auto`** — shares are a soft target over time, not a per-task rule. Per sub-task choose **claude**, **gpt**, **gemini** or **skip**:

1. **Claude does it:** architecture / cross-file design, hard or unknown bugs, anything touching secrets, `.env`, credentials, personal or business data, production config; changes under ~20 lines; work that needs running commands to figure out.
2. **Delegate** well-specified, self-contained work: new files from a clear spec, CRUD, boilerplate, tests for existing code, docs, translations, repetitive multi-file edits, images. GPT → images and exact instruction-following; Gemini → UI polish, broad reading, second opinion (`read`).
3. **Skip** (Claude does everything this round) when the request is small, urgent, sensitive, or both engines are failing.
4. **Balance** with `stats` at the start of larger missions; lean toward the side below target — never break rule 1 for a number.
5. Two delegated tasks never edit the same files at the same time.

Tell the user one line per sub-task: who does it and why. An explicit engine from the user ("let GPT do it") overrides everything. Engine fails (quota, login) → fall back to the other engine, then Claude, and say so.

**Flow:** Rule 1 scope → Rule 3 plan → split into sub-tasks → decide per sub-task → delegate with a precise spec (files, behavior, what not to touch) → review (`git diff`, run tests/build, open images before showing them) → report with confidence labels.

**Setup (one time, user runs these — they open a browser to sign in):**

```bash
curl -fsSL https://antigravity.google/cli/install.sh | bash   # installs agy to ~/.local/bin
agy                                                           # sign in with Google, then /quit
codex login                                                   # sign in with ChatGPT (Codex CLI)
```

The old Gemini CLI no longer accepts personal Google sign-in — use `agy`.

**Hard rules:**
- Never pass `--dangerously-skip-permissions` (agy) or `--dangerously-bypass-approvals-and-sandbox` (codex). If an engine needs a command, propose a scoped `permissions.allow` rule (agy: `~/.gemini/antigravity-cli/settings.json`) to the user first.
- No auto-commit, no push.
- Code and prompts leave the machine (OpenAI / Google). Never send secrets, `.env`, credentials or real personal/customer data.
- AI-generated product images are not real products — do not present them as such.
