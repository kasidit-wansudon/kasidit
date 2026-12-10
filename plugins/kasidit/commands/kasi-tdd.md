---
description: Test-first mode (optional) — RED → GREEN → REFACTOR for one task, or turn TDD on/off for the project
argument-hint: "[on|off|status|<task>]"
---

Before anything else: load the Kasidit skill (Skill tool, `kasidit`), then Read `references/tdd.md` from that skill's base directory, and follow it.

**Argument:** `$ARGUMENTS`

- `on` / `off` → set `"tdd": "on"` / `"tdd": "off"` in the project's `.kasidit/config.json` (create the file with `{}` if missing; keep every other key). Print the resulting value. Do nothing else.
- `status` → print the `tdd` value from `.kasidit/config.json` (missing = `off`).
- empty → print usage (the block under "Turning it on/off" in `tdd.md`).
- anything else → treat it as the task and run the loop from `tdd.md` once per behaviour.

**Flow for a task:**
1. Narrow the mission (Rule 1). List the behaviours you will test, one line each, before writing any test.
2. Find the project's test framework and an existing test file to copy style from. None found → stop and ask.
3. For each behaviour: RED (write test) → run, see it fail for the right reason → GREEN (minimal code) → run test + neighbours → optional refactor while green.
4. Never edit production code for a behaviour before its failing test has been run.

**Output format:**
```
Mission: <one line>
Behaviours: <n> — <list>
RED:   <command> → <failing result>
GREEN: <command> → <passing result>
Changed: <files>
TDD skipped: <reason>   (only if skipped)
```

**Rules:**
- Leave changes in the working tree — never stage or commit.
- No `[high]` labels; cite the commands that ran.
