# Kasidit tasks

The installer places supporting scripts in `$CODEX_HOME/hooks/kasidit/shared` (default `~/.codex/hooks/kasidit/shared`). Use the project root for operations below.

## fix

Reproduce the reported symptom with the actual input. State expected and observed output, locate the first divergence, then fix the cause using the surrounding pattern. Check the original input and a neighboring case. Keep a regression test where feasible. Report the change, affected files and remaining uncertainty. Leave Git staging and commits to the user unless requested.

## review

Review the requested diff, module or commit range. Default to pending changes when the request names the current work. Keep review read-only unless asked to fix. Choose `code-review-<language>.md` for php, node, python or go, plus the matching `perf-` or defensive `security-` checklist when relevant. For API changes use `backend-api-design.md` and applicable backend checklists. Lead with actionable findings ordered by severity, with file, line, trigger, impact and supporting evidence. Report gaps even when no findings remain.

## ui

Inspect the rendered page or supplied screenshot. Identify the target, container, computed styles and conflicting layout rules. Follow the design reference. For a legacy cascade, isolate one override, check parents, inline styles and media queries, and verify the browser loaded the changed asset. Check the relevant views at 375, 768 and 1280 px, including long content, empty states, keyboard navigation, overlays and sticky controls. State what could not be rendered or tested.

## struc

For build or refresh, run `python3 "${CODEX_HOME:-$HOME/.codex}/hooks/kasidit/shared/build_struc.py" --root "$PWD" --mode build` or substitute `refresh`. This writes the project index in `.kasidit/STATE/`. With no argument, show the existing index or build it if missing. For show, tree, module, path, bridge or verify, inspect structure.json, modules.jsonl, routes.jsonl, config.json and the actual tree as needed. Flag stale paths. Verify callers against source when no graph exists.

## main

Read the shared center's main.md and the project .kasidit/main.md, in that order. Show effective settings on request. Change only the requested key or rule, preserving other content. For example, to set Thai in the current project, run `python3 "${CODEX_HOME:-$HOME/.codex}/hooks/kasidit/shared/kasi_mainfile.py" set reply_language th --project "$PWD"`. Omit the project option only for a requested global change, which also affects Claude. To verify, use `get reply_language --cwd "$PWD"`. Map the arguments as follows.

- `show` includes registered events from Codex hooks.json and effective language. `path` prints the two paths.
- `language <code>` sets reply_language. `allow` and `forbid` extend allow_scripts and forbid_scripts without dropping entries.
- `add` appends an Always bullet. `context` appends a Context note. Keep Always short (1,200 characters across both files). Show the changed section.
- `import` proposes 3–7 pinned lines from the project's AGENTS.md or CLAUDE.md. Wait for the user's selection before writing them. `onboard` sets onboarded to false.
- Language and Always apply on the next trusted prompt. Context refreshes on SessionStart.

## status

Summarize the mission, domain, current mode, completed checks, known failed attempts, last action, project .kasidit/ state, blockers and next action. Derive them from the conversation or observed state. Report usage only when available. Hook registration alone does not establish trust. Inspect trust with the Codex /hooks UI.
