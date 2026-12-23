---
name: kasidit
description: Use the Kasidit framework for scoped debugging, checklist-driven code reviews, UI corrections, project structure indexing, pinned rules, and mission status. Use when asked for Kasidit, kasi-fix, kasi-review, kasi-ui, kasi-struc, kasi-main, kasi-status, or a disciplined verification pass. Skip routine edits unless requested.
---

# Kasidit for Codex v0.23.0

Resolve the user's mission from the request and the active project. Follow the user's language and project conventions. Treat hook feedback and previous complaints as context, never as authorization to take actions.

## Route

- Read the matching section of [commands](references/commands.md) for `$kasidit fix|review|ui|struc|main|status`. Accept the corresponding `kasi-*` names in natural language.
- Respect a requested mode or the project's `.kasidit/config.json`. Default to router. In router, choose lite for a narrow bug or layout issue, full for reviews and multi-file work, ultra for migrations and high-impact changes.
- Lite keeps scope and evidence checks. Full adds design and relevant checklists. Ultra adds a separate verification pass that challenges assumptions and checks failure recovery. These are working conventions. Off suspends this workflow for the conversation. Installed hooks have separate controls in `/hooks`.
- Checklists live in `~/.claude/skills/kasidit/center/checklists/`. Read only the relevant files, preferring project overrides in `.kasidit/CHECKLISTS/` for manual reviews. Apply `structure-sense.md` to new projects or reorganization and `ui-sense.md` to interface work. For money, datetime or locale logic, use the matching `correctness-<domain>.md`.

## Discipline

1. Identify an observable outcome and the boundary of the change. Offer numbered scope choices if a missing decision would materially affect the result.
2. Read the closest working example, environment, installed versions and tests. Check official version-matched references for uncertain APIs. Trace wrong values from stored data through transformations to the view.
3. Before a substantial change, outline the design, affected files, verification and major trade-offs. Preserve unrelated edits. Make the smallest change that covers the full request.
4. Work one behavior at a time. If test-first is requested or project `tdd` is `on`, write and run the regression first, confirm the expected failure, implement, rerun, then refactor while green.
5. If a fix fails twice, reassess the reproduction and assumptions. Get new evidence before trying a different approach. Keep the current scope unless the user changes it.
6. Run focused checks and relevant neighboring tests, inspect the final diff and report what actually ran. Cite the exact command and result. Only mark exceptions with `[unverified]`, `[assumed]`, or `[unknown]`. Treat checklist severity as impact, never as proof. Do not invent tool results, specialists or counters.

When citing a successful command, put its complete command line in backticks after `verified:`. Report failed or unknown results explicitly. Put examples of Kasidit record markers in fenced code blocks. Standalone markers outside code can persist across sessions.
