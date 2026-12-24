# Changelog

All notable changes to Kasidit are documented here.

Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

## [0.24.0] — 2026-12-24

### Removed

- `/kasi-fix`. Measured with Haiku on a 37-check bug task, 8 runs each: plain requests averaged 36.8 and passed everything in 7 runs; a four-line version of the command averaged 35.6 and passed everything in none. The old and a longer version also scored below plain. Describe the bug without a command, or use `/kasi-tdd <bug>` for test-first.

### Fixed

- `/kasi-backend fix` follows `"tdd": "on"`. The instruction used to live only in `/kasi-fix`.
- `evals/grade.py` no longer crashes on transcript events whose `message` is plain text.

## [0.23.0] — 2026-12-23

### Added

- `/kasi-chrome [url]` and `kasi_chrome.sh`: open the user's real Chrome on macOS even when a headless test Chrome hides it. It never kills a process and confirms that a window appeared.
- The router hook names the script whenever a prompt mentions Chrome.

## [0.22.1] — 2026-12-16

### Fixed

- Isolate Codex prompt logs and feedback recall by Git checkout or working directory.
- Ignore Markdown examples and invalid record markers. Skip corrupt routing history without losing pinned instructions or checklists.
- Match complete verification commands and distinguish failed or unknown Codex execution results.
- Deduplicate repeated records while retaining distinct turns in routing history.
- Skip verification when the active transcript is unavailable. Language checks and marker recording still run.

### Added

- `install-codex.sh --uninstall` supports preview, backups and repeated removal. It preserves edited files, shared data and unrelated hooks.

## [0.22.0] — 2026-12-15

### Added

- Codex CLI skill with fix, review, UI, structure, pinned rules and status tasks.
- Repeatable Codex installer with a dry run, backups and shared checklist seeding.
- Four opt-in Codex hook events for pinned context, Rust feedback logging, progress reminders, reply checks and verification. Review them with `/hooks`.
- Isolated installer and adapter tests using Codex 0.166 rollout shapes.

## [0.21.2] — 2026-12-15

### Changed

- **`ui-sense.md`: two rules from real bugs.** Overlays vs sticky bars — open every sheet, dialog, drawer and toast at 375px and confirm its total and primary action are fully visible (sheet sits above the sticky bar, or the bar hides while open). Container fits content — never cap a form narrower than its card; constrain and center the card itself, and check every tab/page at 375, ~768 and 1280.

## [0.21.1] — 2026-12-15

### Changed

- **`ui-sense.md` default look.** When there is no ref and no existing design, build in the Lovable/shadcn style: rounded-xl white cards, hairline borders, soft shadows, subtle gradient background, polished app bar with brand mark, pill chips with counts, item tiles with image or emoji on a category tint, hover lift and short transitions, success toast, quick-action buttons; one violet/indigo accent with zinc/slate neutrals unless the brand says otherwise. An existing design or ref always wins.

## [0.21.0] — 2026-12-15

### Added

- **Structure sense checklist (`defaults/checklists/structure-sense.md`).** 14 rules from Google eng-practices, The Twelve-Factor App and feature-vs-layer guidance: match the existing project first; size the structure to the app (simple layers under 5 features, feature folders with colocated tests above); when to make a component (used ≥2 places, owns behavior, design-system piece, clear unit >~80 lines) and when not to (single-use small markup, class-only wrappers, pass-through wrappers, "maybe reuse later", boolean-prop sprawl); thin handlers, services for rules, one data layer; validate at the boundary and handle errors in one place; config in env with `.env.example`; small files and no speculative abstractions; money in minor units, UTC; locked deps; dev/test/build scripts and a short README; tests that fail when logic breaks; proof = tree + run + tests.
- `kasi-route.py` prints it as `[kasidit structure-sense]` on build / create / scaffold / structure / restructure prompts (and Thai สร้าง, ทำแอป, ทำระบบ, โครงสร้าง).

## [0.20.1] — 2026-12-15

### Changed

- **`ui-sense.md` color rules** (Ant Design colors spec, 60-30-10, Square POS): one accent scale (shade ~6) only for primary action, key numbers and active state; one neutral family (gray or slate, never mixed) at 70–90% of the screen; four semantic colors for status only; per-category tint or edge stripe from a fixed map, always with the category name; contrast check covers every pair including disabled buttons, chips, badges and white-on-accent (no opacity-based disabled states).

## [0.20.0] — 2026-12-15

### Added

- **UI sense checklist (`defaults/checklists/ui-sense.md`).** 15 checkable rules drawn from NN/G, Refactoring UI, Ant Design and Shopify/Square/MS Dynamics POS guidance: density fits the job (POS/dashboard dense, mobile POS grid ≥2 columns, whole card tappable), hierarchy by size + weight + color with the key number most prominent, one accent color, no card-in-card, progressive disclosure, cart/total always visible (sticky bottom bar on mobile), every state, no layout shift, 44px targets where a whole card counts, borrow a single component from a framework spec when no ref exists, and proof = screenshots placed next to a real product of the same kind (metrics passing is not enough).
- `kasi-route.py` prints the checklist as `[kasidit ui-sense]` on UI prompts (kind `ui` or UI words such as button, layout, dropdown, modal, ปุ่ม, หน้าจอ), skipping `<task-notification>` payloads.
- **`tools/kasi_log` — tiny Rust logger** (`kasi-log`, ~370 KB, <10 ms). `prompt` (UserPromptSubmit) appends every prompt to `center/logs/YYYY-MM-DD.jsonl` and complaint-like prompts to `center/feedback.jsonl`; `recent [n]` (SessionStart) prints the latest complaints as context; `stats` counts complaints per day. Build with `cargo build --release`, copy to `~/.claude/hooks/kasi-log`.

## [0.19.0] — 2026-12-10

### Added

- **`/kasi-tdd [on|off|status|<task>]` — optional test-first mode.** Rules live in `skills/kasidit/references/tdd.md`, loaded only when TDD is on: one behaviour at a time, RED (write a test, run it, see it fail for the right reason) → GREEN (least code that passes, then run the test and its neighbours) → optional REFACTOR while green. Bug fixes start with a test that reproduces the reported symptom. Code written before its test is reverted and re-applied after RED. Skips are allowed only with a written `TDD skipped: <reason>` (no framework, pure UI, config/docs, throwaway). **Off by default**; project switch `.kasidit/config.json` → `"tdd": "on"`.
- `/kasi-fix` writes the regression test first when `tdd` is on. Router (`SKILL.md`) routes `/kasi-tdd` and `tdd: on` to `references/tdd.md`.
- **Behaviour evals (`evals/`).** `run_evals.py` copies a fixture project to a temp git repo, runs `claude -p` with the repo plugin (`--plugin-dir`, `--setting-sources project`, `--strict-mcp-config`; `--bare` when `ANTHROPIC_API_KEY` is set), and `grade.py` checks the stream-json transcript and the files left behind. 11 check types including `red_before_green` (a test run must fail between the test edit and the first source edit). 5 cases: Rule 1 narrowing, `/kasi-fix` scope and no-commit, `/kasi-tdd` task, `tdd: on` via config, `/kasi-tdd on`. `test_grade.py` self-tests the grader offline (18 tests). `--regrade` re-scores saved runs without model calls. Edits made from the shell (`>`/`>>`, `tee`, `sed -i`, inline scripts that open a file for writing) count as edits, and the git check never walks up into a parent repo.
- `tdd.md` § One step per tool call: test and code changes go through Edit/Write one file per call, tests run in their own call — RED and GREEN stay visible in the transcript.
- Command count 28 → 29.

### Fixed

- `/kasi-review` on a vague scope now asks with numbered options (Rule 1). The first eval run caught it answering with bullets.

### Eval results (2026-12-10, sonnet, isolation partial — global CLAUDE.md loaded)

| case | runs passed |
|---|---|
| `rule1_vague_review` (after the `/kasi-review` fix) | 4/4 |
| `fix_leap_year` | 2/2 |
| `tdd_command_clamp` (after the one-step rule) | 3/3 |
| `tdd_config_fix` | 5/5 |
| `tdd_toggle_on` | 2/2 |

Before the fixes: `rule1_vague_review` 0/1 (bullets, not numbers); `tdd_command_clamp` wrote code via `printf >>` / inline Python, so the RED step could not be audited from the transcript. Few runs per case — treat as a smoke signal, not a benchmark.

## [0.18.1] — 2026-11-30

### Changed

- **`/kasi-delegate` is image-only by default.** New `modes` setting (`config modes <write|read|image> ...`) decides which modes may leave Claude at all; default `["image"]` with shares gpt 70 / gemini 30. `pick write|read` returns `claude`, so Claude writes all code, reads, reviews and plans itself, and GPT/Gemini only render images. `config modes write read image` restores 0.18.0 behaviour. `config show` prints the active modes.

## [0.18.0] — 2026-11-26

### Added

- **`/kasi-delegate` — multi-model delegation.** Claude stays the planner and reviewer; execution goes to **GPT** (OpenAI Codex CLI, `codex exec`) or **Gemini** (Google Antigravity CLI, `agy -p`) through `scripts/kasi_delegate.sh`. Modes: `write` (edits inside the workdir only, shell blocked — Claude runs tests), `read` (answers / reviews), `image` (image generation; Gemini's output is fetched from Antigravity's brain dir into the workdir), and engine `both` for side-by-side comparisons. `--dangerously-skip-permissions` / `--dangerously-bypass-approvals-and-sandbox` are never passed.
- **Global share settings.** `center/config.json` → `"delegate": {enabled, strategy, share{claude,gpt,gemini}}`, set with `kasi_delegate.sh config set claude=N gpt=N gemini=N` (must total 100); per-project override via `.kasidit/config.json`. **Default off** — delegation sends code to third parties, so it is opt-in (`config on`).
- **Strategy `auto` (default) vs `random`.** `auto`: shares are a soft target over time; Claude decides per sub-task between claude / gpt / gemini / **skip** using fixed rules (Claude keeps architecture, hard bugs, secrets and personal/business data, prod config, sub-20-line edits). `random`: weighted pick per task (images never pick Claude).
- **Usage log + `stats`.** GPT/Gemini runs append to `center/logs/delegate.jsonl` automatically; Claude-done and skipped tasks via `log`. `stats [days]` prints actual split vs target.
- Command count 27 → 28. Plugin/marketplace descriptions corrected to 28 commands / 8 hooks.

### Notes

- Verified 2026-11-26 on macOS: agy 1.5.18 (Gemini 4 Hydrogen) and codex-cli 0.166.0 (GPT-6) — write mode and image mode on both; Gemini's image quota ran out after 3 images in a day and the script reported `GEMINI_IMAGE=NOT_FOUND` as designed.
- Gemini CLI personal sign-in now fails with "no longer supported for Gemini Code Assist for individuals"; use Antigravity CLI.

## [0.17.0] — 2026-10-13

### Added

- **`/kasi-diagram [type] [--lang <tag>]` command.** Renders a Rule 3 design as an interactive standalone HTML diagram (architecture / workflow / sequence / dataflow / lifecycle) through a *soft* bridge to [Archify](https://github.com/tt-a1i/archify) (MIT). Archify is not bundled: `scripts/kasi_diagram.mjs find` locates an install (`ARCHIFY_HOME`, `~/.claude/skills/archify`, `~/.agents/skills/archify`, …); `ensure` auto-installs it on first use via `npx skills add tt-a1i/archify -g --agent claude-code -y`, selecting a Node >= 20.12 from nvm/Homebrew when the current runtime is older (the `skills` CLI needs `node:util.styleText`). Install failure exits 3 and the mission stays on the text diagram. The bridge stages a temp copy, injects the locale catalog, then runs Archify's `validate` → `render` → optional `visual-check`. Archify's network update check is disabled by default (`ARCHIFY_UPDATE_CHECK_DISABLED=1`).
- **Selectable diagram UI language.** Resolution: `--lang` → `.kasidit/config.json` `diagram.lang` → ask the user with numbered options from `kasi_diagram.mjs langs`. Built-in `en` / `zh-CN` (Archify), `th` shipped by Kasidit (`skills/kasidit/locales/th.json`, 438/438 keys, placeholders validated; machine-authored, not yet native-reviewed), and `de es fr it ja ko pt ru` from Archify's example catalogs.
- `install.sh` now copies `scripts/*.mjs` and `skills/kasidit/locales/*.json`.
- Command count 25 → 26.

## [0.16.1] — 2026-08-02

### Fixed

- **`kasi-verify.py` and `kasi-record.py` were dead on every real Stop/PostToolUse call.** Both read `assistant_text`/`tool_uses` fields the harness never actually sends — a bare `except: pass` silenced the failure since v0.10. Verified against a live session transcript rather than the payload shape the hooks themselves assumed. Fixed by reading `transcript_path` (new `kasi_transcript.py` helper) and reconstructing the current turn's text and tool calls. `kasi-verify.py` removed from `PostToolUse` entirely — that event carries no assistant text, so checking it there was a structural no-op — and now runs on `Stop` only. `install.sh` strips the stale `PostToolUse` registration on upgrade. Exceptions now log to `hook-errors.log` instead of vanishing.
- Two related bugs the fix above would otherwise have shipped with: `install.sh`'s hook-copy glob didn't pick up the new helper module (fixed), and `install-thclaws.sh` wired `kasi-verify.py` to `post_tool_use` — the identical structural bug, on a different harness (unwired; not confirmed whether any thClaws event carries an equivalent to `transcript_path`).

### Added

- **`test_hook_contract.py`.** Tests hooks against real transcript-shaped payloads (captured from a live session, not assumed) — the gap that let the above ship undetected for months. `test_hooks.py` kept as a unit-test suite with a header noting it is not proof of harness connectivity.
- **`correctness-money.md` / `correctness-datetime.md` / `correctness-locale.md`** checklists, selected by what the mission touches (money math, date/time handling, i18n/locale) rather than by language alone.

### Changed

- **Rule 11 (confidence labels) reworked.** `[high]` retired as a self-graded label — issued in practice on logic that later failed real tests, so it added no information. No label is now the default/normal state; `[unverified]` / `[assumed]` / `[unknown]` mark the exception. A `verified: <cmd>` citation replaces `[high]`; `kasi-verify.py` checks that the cited command actually ran as a Bash call in the transcript.
- **`SKILL.md` split** into a router-only file (~1.1k tokens) plus `references/{full,agents,gravity,ui}.md`, read on demand when the router escalates. Different from the v0.10 split-and-revert: that split kept both halves inside the same skill package with no on-demand read step, so full content loaded every time regardless; this one depends on the model actually reading a reference file before assuming its content — best-effort, not a guarantee.
- Checklist count 15 → 18 across `plugin.json` / `marketplace.json` / `README.md`.

## [0.16.0] — 2026-07-09

### Added

- **`/kasi-deploy <env>` command.** Deploy mission with a real execute path — first Kasidit command permitted to run a deploy command itself, and only under a fixed capability table. Cloudflare (`wrangler`), Vercel, and Netlify are **auto-executable** (first-party idempotent one-shot CLI); SSH/bare-VPS and infra-as-code platforms (Docker/k8s/Terraform/Serverless/Fly/Platform.sh) remain **plan-only** — Kasidit shows commands, user runs them, exactly as `/kasi-devopt deploy` always did. Prod execution requires a typed `confirm: deploy-prod` gate (plain yes is not accepted); staging/preview needs only a plain confirm. Dirty working tree forces plan-only unless `--allow-dirty`. Always runs the `/kasi-review-deploy` preflight first and blocks entirely on a NOT READY verdict. On failure: reports the error, does not auto-retry or auto-rollback.
- **`/kasi-review-deploy <env>` command.** Strict read-only extraction of the preflight checklist that used to live inside `/kasi-devopt deploy <env>`. Zero execution, zero file writes, any platform, any tier (including Haiku) — answers "is it safe to deploy", not "how do I deploy". Exists standalone so a user can review readiness without ever touching `/kasi-deploy`'s execute path.
- **Tier gating for deploy execution.** Haiku is restricted to the plan-only path on `/kasi-deploy` regardless of platform — auto-execute requires Sonnet or Opus. Matches the existing pattern of refusing high-stakes work at the cheapest tier (`/kasi-devopt infra`, `/kasi-backend security`).

### Changed

- **`/kasi-devopt`'s `deploy <env>` sub-mode superseded.** The sub-mode row now redirects to `/kasi-deploy` / `/kasi-review-deploy` on invocation; the original never-executes flow is kept inline for reference only, not run for new missions. `/kasi-devopt`'s other sub-modes (`env`, `data`, `infra`, `secrets`, `runbook`, `health`, `connect`) are unchanged.
- **Router auto-escalate table (`kasi.md`)** — added `/kasi-deploy` → `full` (prod target forces the typed confirm gate regardless of session mode) and `/kasi-review-deploy` → `lite`. `/kasi-deploy` added to the "minimum 2 parallel agents" list alongside the other action-taking heavy commands.
- **Command count** 23 → 25 across `plugin.json` / `marketplace.json` descriptions.

## [0.15.0] — 2026-06-02

### Added

- **Team Mode — `/kasi-team` command.** A HYBRID dev-team workflow: Main spawns a brainstorm **panel** (default N=3) whose role-agents each propose an approach + top-3 risks, synthesizes their input into 2–3 options with trade-offs, and presents them to the **user for a decision** (mandatory gate). After the pick, Main **dispatches** implementation specialists in parallel (reusing `/kasi-multi` fan-out mechanics) and runs a mandatory **QA pass** (`audit-specialist --focus=quality`) before the final synthesis. Distinct from `/kasi-multi`/`sudo` (which execute a known approach) — Team Mode decides the approach first.
- **Team composition: CORE + DYNAMIC.** Core roles (Lead = `architect-planner`, QA = `audit-specialist --focus=quality`) are always present; dynamic lenses (security/perf/migration) and implementation specialists are picked per mission from the Specialist Agent Registry. **No new agent files** — core roles are dispatch personas over existing registry agents.
- **`Team Mode` section** in `SKILL.md` (after the Master Orchestrator Rule) + a `/kasi-team` row in the `kasi.md` auto-escalate table (→ `full`, revert on command complete).

### Notes

- **Refinement Counter capped at 1 round** for the brainstorm phase (vs the framework default of 3) to prevent option proliferation. `--fast` skips the refinement round only — the QA pass is never skipped.
- **Haiku tier**: panel reduced to N=2, 0 refinement rounds, dispatch cap N=4; refuses missions that require a security/migration lens (directs to Sonnet/Opus).
- **No routing-logic change** — Team Mode adds no hook `KEYWORDS`; "team"/"brainstorm" route at the LLM layer per Rule 1. (`kasi-route.py`'s docstring header is renamed in the cleanup batch below, but its `KEYWORDS` dict and routing logic are unchanged.)

### Changed

- **`sudo` shorthand now defaults to N=6, matching `/kasi-multi`.** Previously bare `sudo <mission>` fanned out to only N=2; it now spawns the full default roster (N=6) unless an explicit number follows (`sudo 4 ...`). `sudo` remains a pacing signal, not a permission escalation. Haiku tier cap (N=4) unchanged. (`commands/kasi-multi.md`)
- **Hook internal references renamed `kasidit-*` → `kasi-*`.** Docstrings, comment headers, the `kasi-log.sh` → `kasi-log.py` cross-call, `hooks/README.md` install instructions, and the `/kasi-init` `settings.json` snippet now use the `kasi-*` filenames that ship in `hooks/`. JSONL log-marker tokens (`[kasidit-log]`, `[kasidit-pattern]`, …) are intentionally left unchanged so the `kasi-record.py` parser and its producers stay in sync.
- **Counter / tier specs made Sonnet-explicit.** `kasi-review.md` and `kasi-status.md` now show the Sonnet escalation threshold (4 Opus / 3 Sonnet / 2 Haiku) instead of omitting the Sonnet row. `kasi-devopt.md` `infra` row now recommends `audit-specialist --focus=security`; `kasi-multi.md` Haiku verifier slot pinned to `audit-specialist --focus=quality`.
- **Command-doc path corrections.** `kasi-cascade.md` orchestrator paths are now absolute (`~/.claude/skills/kasidit/orchestration/...`); `kasi-search.md` flags that embeddings are optional and not wired into `/kasi-init` (grep fallback is the working path).
- **Deprecated-agent stubs reworded to match reality.** `code-reviewer`, `perf-profiler`, `security-auditor`, and the `audit-specialist` deprecated list no longer claim "removed in v0.11" — they are **kept indefinitely** for name resolution. Added per-focus model-override notes to `audit-specialist` (security → opus) and `legacy-specialist` (read = Haiku frontmatter; modify path requires orchestrator override).

### Removed

- **Legacy `KASIDIT_CENTER_DIR` fallback** dropped from `kasi-drift-check.sh`; it now uses `KASIDIT_CENTER` only, consistent with the other four hooks. The var was a read-side fallback never seeded by `install.sh`, so no runtime path breaks.

## [0.14.0] — 2026-05-26

### Added

- **Dispatch brief — `DONE WHEN:` field.** Specialist briefs now must declare measurable completion signals (tests pass, no lint, curl returns expected shape, etc.). Addresses MAST taxonomy (arXiv 2503.13657, NeurIPS 2025) failure mode FM-1.5 "unaware of termination conditions" — 12.4% of multi-agent failures in 1,600+ production traces.
- **Dispatch brief — `PRIOR CONTEXT` split into `COMPLETED:` + `OPEN:` with `[agent-name]` attribution.** Addresses MAST FM-1.3 step repetition (15.7%, #1 multi-agent failure mode) by making progress state explicit and preventing specialists from re-executing finished work.
- **Specialist Agent Registry — `Default Tier` column.** Each agent now has an explicit model tier assignment: read-only research = Haiku, analytical/synthesis = Sonnet, creative/high-stakes = Opus. Includes 20% correction-rate watch to escalate Haiku → Sonnet when re-prompt cost negates savings.
- **Refinement Counter** (separate from Failure Counter). Caps same-hypothesis polish at 3 rounds; halts on confidence-same-or-lower across iterations. Prevents the "coherence trap" (Reflexion ICLR 2024 + Zylos 2026-05) — increasingly polished but still-wrong reasoning.

### Changed

- **Rule 8 reframed positive.** "Output direct, reserve explanation" replaces "Explain = Hallucinate" per Pink Elephant Problem evidence (arXiv 2503.22395, 2025) — LLMs systematically underperform under negation. Behavior identical; framing is now actionable rather than prohibitive.
- **Agent model tier defaults:**
  - `deep-researcher`: sonnet → **haiku** (3× cheaper for read-only paths)
  - `architect-planner`: opus → **sonnet** (was over-provisioned; Sonnet handles plan-only fine)
  - `legacy-specialist`: (inherited) → **haiku** explicit (read-only paths)
- Other 8 agents already aligned with the new tier spec; no edit needed.

### Performance

- Projected cost reduction on read-heavy multi-agent runs: **50-80%**. Example: `/kasi-multi 6` typical dispatch drops from ~$0.45 to ~$0.23.

### Sources

Evidence base: 80+ verified URLs from Anthropic official docs (Claude Code Best Practices, Effective Context Engineering, Building Agents with Agent SDK), arXiv 2025-2026 (MAST taxonomy, Pink Elephant, Reflexion, Constitutional AI, CoVe), production retrospectives (Shopify/Stripe/Airbnb/GitHub Copilot/Cursor), and 2026 framework guides (LangGraph, Microsoft Agent Framework, Claude Agent SDK).

## [0.13.2] — 2026-05-03

### Added

- **"No emoji in generated code" rule.** `SKILL.md` Communication Style + Anti-patterns now explicitly forbid emoji characters in HTML / JSX / Vue / Blade / any UI-shipping source code. The standard is **FontAwesome icons** (`<i class="fa fa-rocket"></i>`, `<i class="fa fa-check"></i>`, etc.) — deterministic, themeable, and accessible. Emojis remain allowed in chat replies, commit messages, and markdown docs (CHANGELOG, READMEs, wiki).

### Fixed

- **`SKILL.md` Version section now actually contains v0.12 + v0.13 + v0.13.1 entries.** v0.13.1 release was supposed to add these but the SKILL.md edit didn't make it into the commit (only manifests were bumped). v0.13.2 catches up — Version section now reflects the full release timeline.

## [0.13.1] — 2026-05-02

### Fixed

- **`SKILL.md` Version section now reflects v0.12 + v0.13.** Prior release-pipeline updates only bumped `marketplace.json` / `plugin.json` and `CHANGELOG.md`, leaving the in-skill `## Version` block stuck at v0.11. Result: when users asked Kasidit "what version", the framework reported v0.11 even though the marketplace was at v0.13.0. Added v0.13 + v0.12 entries to `plugins/kasidit/skills/kasidit/SKILL.md`.

### Pipeline note

The release pipeline checklist now includes "update SKILL.md Version section" alongside the existing manifest + CHANGELOG bumps. See `~/.claude/projects/.../memory/feedback_release_pipeline_full_loop.md`.

## [0.13.0] — 2026-05-02

### Added

Consolidated **thClaws Runtime Support** release — supersedes the partial v0.12.0/v0.12.1 sequence. Single complete install path; no migration steps required.

- **`plugins/kasidit/install-thclaws.sh`** — full installer for [thClaws](https://github.com/thClaws/thClaws). Targets `~/.config/thclaws/` paths and uses thClaws's shell-snippet hook config format. On a fresh install, produces:
  - `~/.config/thclaws/skills/kasidit/SKILL.md` — main framework spec
  - `~/.config/thclaws/skills/kasidit/includes/` — patterns + design-system templates
  - `~/.config/thclaws/skills/kasidit/center/` — Gravity hub (route-memory, patterns, memory, rules, missions JSONL × 5)
  - `~/.config/thclaws/skills/kasidit/scripts/` — `build_graph.{sh,py}` + `build_struc.{sh,py}`
  - `~/.config/thclaws/commands/kasi-*.md` — 22 slash commands
  - `~/.config/thclaws/agents/*.md` — 11 specialist agents (8 active + 3 deprecated stubs)
  - `~/.config/thclaws/hooks/kasi-{update-check,drift-check,verify,record}.{sh,py}` — 4 hooks
  - `~/.config/thclaws/settings.json` — 3 hook entries (`session_start`, `post_tool_use`, `session_end`)
- **Mirrored plugin manifests** under `.thclaws-plugin/marketplace.json` + `plugins/kasidit/.thclaws-plugin/plugin.json` (parallel to existing `.claude-plugin/`).
- **`docs/thclaws-setup.md`** — full guide for thClaws users.

### Hook event mapping

| Kasidit hook | Claude Code event | thClaws event | Status |
|---|---|---|---|
| `kasi-update-check.sh` | `SessionStart` | `session_start` | ✅ direct port |
| `kasi-drift-check.sh` | `SessionStart` | `session_start` | ✅ direct port |
| `kasi-verify.py` | `PostToolUse` + `Stop` | `post_tool_use` | ⚠️ per-tool only |
| `kasi-record.py` | `Stop` | `session_end` | ⚠️ per-session aggregation |
| `kasi-route.py` | `UserPromptSubmit` | — | ❌ skipped (no equivalent event) |
| `kasi-log.{sh,py}` | `UserPromptSubmit` | — | ❌ skipped (same reason) |

Net: ~85% feature parity. The 2 skipped hooks are the global prompt classifier and prompt log — useful but not load-bearing for the discipline framework.

### Verified

Real install on `~/.config/thclaws/` confirmed via `thclaws --cli` + `/skills`:

```
[commands] 22 command(s) loaded
[skills] 2 skill(s) loaded
  kasidit [+scripts] (user)
  kasidit-default (claude)
```

### Bug fix

`install.sh` (Claude Code installer) — leftover glob `kasidit-*` from before the v0.11 hook rename was preventing fresh installs from copying `kasi-*` hooks. Fixed.

### Notes

- v0.12.0 and v0.12.1 are superseded by this release. Both are kept on the GitHub release page for historical reference, but new installs should use v0.13.0.
- No breaking changes for Claude Code users.
- Cross-runtime Gravity hub sync is deferred to v0.14.

## [0.12.1] — 2026-05-02

Patch release. Fixed `install-thclaws.sh` missing copy of SKILL.md / commands / agents. Superseded by v0.13.0.

## [0.12.0] — 2026-05-02

### Added

- **thClaws runtime support.** Kasidit now installs on [thClaws](https://github.com/thClaws/thClaws) (native Rust agent harness from ThaiGPT Co.) alongside Claude Code.
  - New installer: `plugins/kasidit/install-thclaws.sh` — copies hooks to `~/.config/thclaws/hooks/`, seeds Gravity hub at `~/.config/thclaws/skills/kasidit/center/`, registers hooks in `~/.config/thclaws/settings.json`.
  - Mirrored manifests: `.thclaws-plugin/marketplace.json` + `plugins/kasidit/.thclaws-plugin/plugin.json` (parallel to existing `.claude-plugin/` layout).
  - New docs: `docs/thclaws-setup.md` — full guide including hook event mapping, install/uninstall, and limitations.
- Hook event mapping for thClaws:
  - `kasi-update-check.sh` → `session_start` (direct port)
  - `kasi-drift-check.sh` → `session_start` (direct port)
  - `kasi-verify.py` → `post_tool_use` (per-tool, no per-turn aggregation)
  - `kasi-record.py` → `session_end` (per-session aggregation; emit-token protocol still works)
  - `kasi-route.py` and `kasi-log.{sh,py}` are SKIPPED on thClaws — no `UserPromptSubmit` equivalent
- New keywords on plugin manifest: `thclaws`, `multi-runtime`.

### Changed

- Plugin metadata bumped 0.11.0 → 0.12.0 across `marketplace.json` + `plugin.json` files (4 manifests total).
- `install.sh` (Claude Code installer) — fixed leftover glob bug `kasidit-*` → `kasi-*` (was preventing fresh-install hook copy after the v0.11 file rename).
- README.md — added thClaws install section + link to `docs/thclaws-setup.md`.

### Notes

- Kasidit on thClaws runs in **degraded mode** for 2 hooks (route + log) — discipline framework, commands, agents, checklists, scripts all work fully. The framework's prompt-level rules (Master Orchestrator, tier-aware, confidence labels, mission-driven) are runtime-agnostic and apply identically on both runtimes.
- Gravity hub paths split per runtime: Claude Code `~/.claude/skills/kasidit/center/` vs thClaws `~/.config/thclaws/skills/kasidit/center/`. Cross-runtime sync is deferred to v0.13.
- No breaking changes for existing Claude Code installs.

## [0.11.0] — 2026-04-30

### Added

- New mission commands:
  - `/kasi-backend <fix|audit|scaffold|design|perf|security> <scope>` — backend counterpart of `/kasi-ui`. Auto-detects Laravel (composer.json) / Node (express|fastify|hono|nest|koa).
  - `/kasi-graph <build|show|extract|impact|trace|cycles|dead>` — function call graph; consumed by `/kasi-backend audit|perf` to scope specialists to a subgraph.
  - `/kasi-struc <build|refresh|show|tree|module|path|bridge|verify>` — project structure cache (`.kasidit/STATE/`); other kasi-* commands read state instead of rescanning.
  - `/kasi-devopt <deploy|env|data|infra|secrets|runbook|health|connect>` — DevOps mission. Outputs deploy plan, never executes the deploy itself.
  - `/kasi-acknowledge [capture|template|update|link]` — capture last-performed steps as a replayable runbook. Writes `.kasidit/knowledge/runbooks/<kind>/<slug>-<date>.md`.
  - `/kasi-knowledge-list [list|show|recent|tag|kind|search|replay|stats|stale]` — browse + step-by-step replay of stored runbooks.
- New checklists in `~/.claude/skills/kasidit/CHECKLISTS/`:
  - `backend-laravel.md` (A–M sections + severity guide)
  - `backend-node.md` (A–N sections)
  - `backend-api-design.md` (stack-agnostic API rules)
- New scripts in `~/.claude/skills/kasidit/scripts/`:
  - `build_graph.sh` — entry script (delegates to Python).
  - `build_graph.py` — regex MVP for PHP + JS/TS function call extraction. ast-grep AST path stubbed for future.

### Changed

- **File-path standardization** — all `kasidit-{route,verify,record,log,update-check,drift-check}.{py,sh}` hooks renamed to `kasi-*` in both `~/.claude/hooks/` and the plugin marketplace.
- Skill `~/.claude/skills/kasidit-default/` → `kasi-default/`.
- `~/.claude/settings.json` hook commands and permission glob updated to `kasi-*` paths.
- `install.sh`, `test_hooks.py`, SKILL.md, README.md, this CHANGELOG.md updated to reference the new file paths.
- Backward-compat symlinks (`kasidit-X` → `kasi-X`) added in `~/.claude/hooks/` so cached settings.json paths in running sessions keep working until the next Claude Code reload.

### Retained (intentionally not renamed)

- Internal emit-token protocol: `[kasidit-log]`, `[kasidit-pattern]`, `[kasidit-memory]`, `[kasidit-rule]`, `[kasidit-verify]`, `[kasidit-record]` — would break the AI-emit ↔ parser-regex contract and existing JSONL stores.
- Brand prefix in route output: `[kasidit] kind=... mode=...`.
- Env vars: `KASIDIT_CENTER`, `KASIDIT_PROJECT_DIR`, `KASIDIT_LOG_DIR`.
- Top-level skill / plugin / GitHub names: `~/.claude/skills/kasidit/`, `~/.claude/plugins/marketplaces/kasidit/`, `kasidit-wansudon/kasidit`.

### Notes

- `/kasi-struc` and `/kasi-devopt` ship as command specs; their bridge-state writers (`.kasidit/STATE/*.json`, `.kasidit/STATE/changelog.jsonl`) are spec-only in v0.11. The state schema is documented in the command files; a Python builder analogous to `build_graph.py` will land in v0.12.
- `/kasi-acknowledge` and `/kasi-knowledge-list` perform their work via the AI prompt + Read/Write tools; no separate runner script is required for v0.11.

## [0.10.0] — 2026-04-24

### Added

- **`/kasi` Mode command** — selects framework intensity for the current session. Values: `off` / `router` / `lite` / `full` / `ultra`. Default = `router`.
  - **Caveat (honest):** mode gating is a prompt-level convention. The AI reads the declared mode from `SKILL.md` sections and self-applies. The Claude Code harness does NOT enforce mode boundaries at runtime.
- **`SKILL.md` restructure** — Router Mode default section + Full Framework section live in the **same file**. No lazy-loading. The file explicitly documents that mode gating is prompt-level, not harness-enforced.
- **Backend hooks** (runtime-enforced, bundled under `plugins/kasidit/hooks/`):
  - `kasi-route.py` — `UserPromptSubmit` classifier + memory query. Routes prompts by mission-kind heuristic.
  - `kasi-verify.py` — `PostToolUse` + `Stop` cross-check. Flags missing confidence labels and detects master-orchestrator violations (main agent executing strong work instead of delegating).
  - `kasi-record.py` — `Stop` hook. Parses `[kasidit-log|pattern|memory|rule]` emit lines from the AI output and appends them to JSONL files.
  - `kasi-update-check.sh` — 1×/day GitHub release tag check. Soft-notifies on new versions.
- **Incremental backend save ("ออม")** — AI emits `[kasidit-log] kind=<mission-kind> mode=<mode> turns=<n> outcome=<pass|fail>` lines at mission end. `kasi-record.py` appends to JSONL. Router learns the shortest successful route per mission kind over successive sessions.
- **`audit-specialist` agent** — merges `code-reviewer` / `security-auditor` / `perf-profiler` behind a single entry point with `--focus=quality|security|perf|all`. Old agent files kept as thin stubs for name resolution; scheduled for removal in v0.11.
- **`sudo <mission>` keyword** — session-only speed shortcut. Minimum 2 parallel agents. **Not** a permission escalation, does not bypass destructive-op confirmation.
- **`/kasi-multi --fast` flag** — alternative surface for the same speed shortcut as `sudo`.
- **`install.sh`** — idempotent installer. Copies hooks, merges `~/.claude/settings.json` via `jq` with a `python3` stdlib fallback, seeds Gravity hub with 5 JSONL files and PHP / Node / Python / Go default checklists. Safe to re-run.
- **`test_hooks.py`** — 10 isolated snapshot tests for the new hook scripts. No shared state between tests.

### Changed

- `SKILL.md` reorganized into Router Mode (default, minimal) + Full Framework (opt-in via `/kasi full` or `ultra`). Router Mode is intentionally thin so the framework does not inflate short missions.
- Install path — `install.sh` is now the canonical install flow. Manual `cp` remains supported but is documented as a debugging path.

### Fixed

- Python 3.9 compatibility — added `from __future__ import annotations` to hook scripts so they run on macOS default Python without `TypeError` on PEP 604 unions.
- Isolated test state — `test_hooks.py` no longer shares temp paths between cases; fixes flake when run in parallel.

### Deprecated

- `code-reviewer`, `security-auditor`, `perf-profiler` agent files — now thin stubs that forward to `audit-specialist`. Scheduled for removal in **v0.11**.

### Removed

- Nothing removed in v0.10. (Old agent files deprecated but retained for name-resolution back-compat.)

### Honesty notes

- Mode gating (`off` / `router` / `lite` / `full` / `ultra`) is a **prompt-level convention**. The AI reads the declared mode and self-applies. The Claude Code harness does not enforce mode boundaries.
- Router does **not** auto-map old agent names to `audit-specialist` — old names still resolve to their stub files; no silent rerouting.
- Session mode precedence is resolved by user or AI applying config files directly. There is no runtime resolver.
- No new benchmark numbers. The v0.7.4 SWE-bench Lite sample (60.7% strict / 87.5% valid on 56/300) remains the published figure. A re-run on v0.10 has not been performed.

## [0.9.2] — 2026-04-23

### Added

- **Gravity Pattern** — canonical name for Kasidit's two-tier knowledge system.
  - **Centerlite** (global hub): `~/.claude/skills/kasidit/center/` — shared patterns, checklists, knowledge, rules, mission history, prompt logs. Lightweight, append-only, user scope.
  - **Dcenterlite** (project orbit): `<project>/.kasidit/` — full-fidelity project knowledge. Source of truth for each project.
  - **Sync logic:** read = local with Centerlite fallback. Write = local only. Promote and pull are explicit user actions; nothing moves automatically. Logs flow one-way (prompt → Centerlite).
  - Documented in new **Gravity Pattern** section of `SKILL.md`.

- **Four new commands** (Gravity + workflow):
  - `/kasi-promote <type> <name>` — lift pattern / checklist / knowledge / rule from `.kasidit/` into Centerlite. Always asks confirmation.
  - `/kasi-pull <type> <name>` — fetch a shared item from Centerlite into current `.kasidit/`. Always diffs before overwrite.
  - `/kasi-sync` — audit drift between local and hub. Read-only; prints per-item suggestions but does not mutate.
  - `/kasi-wiki-sync` — push `docs/wiki/*.md` into the GitHub wiki repo (`kasidit.wiki.git`). Dry-run by default; `apply` flag required to push. Manual only — not wired to commit hooks.

- **Multi-Agent Mode** — `/kasi-multi [N] [mission]` fan-out command dispatches N specialist agents in parallel (default N=6) with mission-kind-heuristic roster selection and a single-pass synthesis step. New `sudo <mission>` / `sudo <N> <mission>` keyword shorthand enters fan-out mode with reasonable-assumption pacing (does NOT bypass destructive-op confirmation). Haiku tier caps N at 4 to avoid synthesis collapse. See `commands/kasi-multi.md` + new SKILL.md section **Multi-Agent Mode — Fan-Out (v0.9.2)**.

- **`/kasi-init`** — one-shot project bootstrap. Chains `/kasi-scaffold` → `/kasi-docs` → `.kasidit/MISSION.md` seed → optional `/kasi-review` → registers project-level auto-invoke (SessionStart hook in `.claude/settings.local.json` + pointer in project `CLAUDE.md`). Skip flags: `skip docs`, `skip review`, `no auto-invoke`, `dry-run`.

- **Global prompt log** — new `UserPromptSubmit` hook (`~/.claude/hooks/kasi-log.sh` + `kasi-log.py`) writes every user prompt to `~/.claude/skills/kasidit/center/logs/YYYY-MM-DD.jsonl`. Prompts > 200 lines are trimmed to first 40 + last 20 lines with a `[trimmed N lines] ...` marker. Shared across all projects (user scope). Never blocks prompt; errors swallowed. Hook script + `README.md` bundled under `plugins/kasidit/hooks/` for install reference.

- **Default allow-list** for Kasidit workflows — adds `Bash(kasidit-*:*)`, `Read/Write(.kasidit/**)`, `Read(~/.claude/skills/kasidit/**)`, `Read(~/.claude/plugins/marketplaces/kasidit/**)`, and common read-only patterns (`grep`, `rg`, `find`, `git log/status/diff/blame/show`, version checks) so `kasi-*` missions run with fewer permission prompts.

- **Wiki source tree** — `docs/wiki/` with detailed per-version pages describing every release from `v0.1.0` to `v0.9.2` and the major subsystems (Gravity, Model Tiers, Multi-Agent Orchestration, Claude Design Integration, UI Override, Commands, FAQ). Intended to be pushed to the GitHub wiki via `/kasi-wiki-sync`.

### Changed

- `SKILL.md` — new sections **Gravity Pattern (v0.9.2)**, **Global Prompt Log (v0.9.2)**, **Project Init (v0.9.2)** inserted before User Commands. User Commands list gains five v0.9.2 entries (`/kasi-init`, `/kasi-promote`, `/kasi-pull`, `/kasi-sync`, `/kasi-wiki-sync`).
- `~/.claude/skills/kasidit/logs/` path canonicalized under Centerlite (`center/logs/`). Old path kept as a symlink for backward compat.
- `plugins/kasidit/hooks/kasi-log.sh` default `LOG_DIR` points at the new Centerlite path.

### Fixed

- Haiku guidance on `/kasi-init`: skip the light review step during init unless user insists — Haiku needs checklists that scaffold has not finished producing yet.
- Promote / pull flows explicitly refuse silent overwrite; conflict path surfaces a diff instead of guessing a winner.

## [0.9.1] — 2026-04-22

### Added
- **Master Orchestrator Rule** in SKILL.md. Master agent delegates strong work to specialists; never executes code, edits, tests, or searches beyond top-level index.
- **Specialist Agent Registry** — 10 agents total (3 existing + 7 new).
- **Dispatch brief format** — every specialist invocation requires mission + inputs + constraints + expected output + prior context.
- 7 new specialist agents:
  - `bug-hunter` — root-cause debugging, minimal-change fix, mandatory `git log --grep` / `git log -S`.
  - `architect-planner` — plan only, no code; trade-offs + open questions + step sequence.
  - `perf-profiler` — measure first, rank by impact × confidence, top 5 only, does not optimize.
  - `test-writer` — one target per invocation, regression case mandatory after bug fix.
  - `refactor-surgeon` — named refactor only, zero behavior change, test-parity verified.
  - `deep-researcher` — trust hierarchy (source > official docs > release notes > blogs), cache to `.kasidit/knowledge/`.
  - `migration-specialist` — expand-contract phases, rollback per phase, risk classification GREEN/YELLOW/RED.

### Changed
- Anti-patterns list expanded with 4 master/specialist violations.
- Existing "Multi-Agent Orchestration (v3)" section now framed as implementation detail of the Master rule.

## [0.9.0] — 2026-04-20

### Added
- **Claude Design Integration** section in SKILL.md. Routing protocol for mockup/wireframe/deck/one-pager work.
- **Design / Visual Mode** in Domain Detection. Triggers: `mockup`, `prototype`, `wireframe`, `pitch deck`, `slide`, `one-pager`, `landing page`.
- **`.kasidit/prototypes/`** storage for Claude Design exports.
- **`DESIGN_SYSTEM.md`** — visual counterpart to `PATTERNS.md` (colors, spacing, typography, components).
- **Mockup-to-code handoff flow** — save mockup, extract components, parity check per round.
- **UI Override Rule 8** — mockup-to-code token-level parity check.
- **New commands**: `design <what>`, `mockup <screen>`, `extract-system`, `parity <id>`, `report visual`.
- **Haiku rule**: never hand-code mockups. Always route to Claude Design.

### Changed
- **Rule 3 (Design before code)** — now offers Claude Design prototype for UI-touching missions.
- **UI Override Rule 1** — visual target options now include Claude Design mockup as a third path.
- **Review Mode step 8** — optional visual report via Claude Design for non-technical audiences.
- **Workflow diagram** updated to reflect design-mode routing and prototype saves.

### Fixed
- Anti-patterns list expanded with 3 Claude Design-specific items.

## [0.8.0] — 2026-04-15

### Added
- **Tier Cascade orchestration** — Opus plans, Sonnet works, Haiku greps.
- **Local embedding layer** — sentence-transformers scoped to `.kasidit/knowledge/`.

## [0.7.4] — 2026-04-10

### Added
- **Rule 2.3** — no fake metrics. Banned "analytical / theoretical / expected / projected" labels. Must measure before claiming numbers.
- **Rule 2.4** — number all options when asking user (1/2/3).
- **Rule 2.5** — native language reply (Thai user → Thai).
- **Rule 2.6** — mandatory `git log --grep` and `git log -S` before fixing bugs.

### Validated
- SWE-bench Lite sequential sample: 56/300 tasks. PASS strict 60.7% (34/56), valid rate 87.5% (49/56).
- 15 curated tasks: PASS 53% (8/15), valid 100% (15/15), 0 FAIL.
- 7 curated Opus tasks: PASS 86% (6/7), valid 100%.

## [0.3.0] — 2026-03-XX

### Added
- **Model tier adaptation** — Haiku / Sonnet / Opus rules.
- **Confidence labels** — `[high | medium | low | unsure]` on every non-trivial finding.
- **CHECKLISTS/** — pre-built audit lists (security, performance, framework-specific).
- **PATTERNS.md** — project-specific patterns AI copies, not reinvents.
- **Multi-agent orchestration** — subagents for parallel file/module review.
- **Verifier pass** — second agent removes false positives (mandatory on Haiku).
- **Vague mission detection** — refuse to start without narrowing.
- **CSS width audit protocol** — grep-before-fix for UI.
- **Review Mode** — checklist-driven audit flow.

## [0.2.1] — 2026-02-XX

### Added
- **Documentation retrieval protocol** — trust hierarchy, version matching, knowledge caching at `.kasidit/knowledge/<stack>-<version>-<topic>.md`.

## [0.2.0] — 2026-02-XX

### Added
- **UI Override Mode** — scoped class + `!important`, cache-aware, one-change-per-round.
- **Cache protocol** — version query bump + hard refresh verification.
- **Domain detection** — backend / UI / review routing.
- **Override-first strategy** — for legacy CSS, override beats audit.

## [0.1.0] — 2026-01-XX

### Added
- **Core principles** — mission-driven, minimal, design-before-code, docs-first, env-check, step-by-step, focused, terse, runtime-judged, data-before-UI.
- **Mission counter** — retry budget + Wave 1 / Wave 2 escalation.
- **สารบัญ system** — INDEX.md / RELATIONS.md / MEMORY.md for project-level knowledge.

[0.15.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.15.0
[0.14.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.14.0
[0.13.2]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.13.2
[0.13.1]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.13.1
[0.13.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.13.0
[0.12.1]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.12.1
[0.12.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.12.0
[0.11.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.11.0
[0.10.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.10.0
[0.9.2]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.9.2
[0.9.1]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.9.1
[0.9.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.9.0
[0.8.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.8.0
[0.7.4]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.7.4
[0.3.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.3.0
[0.2.1]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.2.1
[0.2.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.2.0
[0.1.0]: https://github.com/kasidit-wansudon/kasidit/releases/tag/v0.1.0
