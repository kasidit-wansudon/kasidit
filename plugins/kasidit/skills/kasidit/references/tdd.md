# Kasidit — Test-First Mode (optional, v0.19)

> Loaded only when TDD is on: `/kasi-tdd`, or `.kasidit/config.json` → `"tdd": "on"`. Referenced from ../SKILL.md. Off by default — Kasidit does not force tests on a project that has none, and does not force test-first on UI, config, docs, spikes or throwaway scripts.

## Why

"Runtime is the judge" needs a judge that exists before the code does. A test written after the code tends to describe what the code does, not what it should do. A test that was seen failing first proves two things: the test can catch the problem, and the change is what made it pass.

## The loop

One behaviour at a time. Never batch several behaviours into one RED.

1. **RED — write one failing test.**
   - Name the behaviour in the test name (`test_rejects_feb_29_on_non_leap_year`), not the function.
   - Follow the project's existing framework, folder and fixture style. If the project has no test setup, stop and ask before adding one.
2. **Run it and watch it fail.** Required, not optional.
   - It must fail for the *expected reason* (assertion / missing function), not a typo, import path or syntax error. If it fails for the wrong reason, fix the test and run again.
   - If it passes already: the behaviour exists or the test is wrong. Say which; do not write code.
3. **GREEN — write the least code that makes it pass.** No extra branches "while I'm here" (Rule A–D still apply).
4. **Run the test again** plus the neighbouring tests in that file/module. All green, or you are not done.
5. **REFACTOR — optional, only while green.** Re-run after every refactor step.
6. Next behaviour → back to 1.

## One step per tool call

Make every test and code change with the Edit / Write tools, one file per call, and run the tests in their own Bash call. Do not write files from shell (`>>`, `sed -i`, heredocs, inline Python/Node scripts), and never change a test and production code in the same call. RED and GREEN have to be separate, visible steps in the transcript — that is what the user (and `evals/`) audit.

## Bug fixes

The first test reproduces the reported symptom exactly (input + wrong output from the report). It must fail on the current code before the fix is written. That test stays as the regression test.

## Code written before its test

If you notice you wrote production code before a failing test for it: say so, stash or revert that hunk, write the test, watch it fail, then re-apply. Do not keep the code and add a test that was never red — that test is unproven.

## Evidence in the report

Report the two runs, not a label:

```
RED:   python3 -m unittest tests/test_dates.py -k leap  → 1 failed (AssertionError: True is not false)
GREEN: python3 -m unittest tests/test_dates.py           → 6 passed
```

The `kasi-verify.py` Stop hook checks that the commands you cite were actually run in this session.

## When to skip (and say so)

- No test framework in the project and the user declined to add one.
- Pure UI/visual change → use visual verification (UI Override Mode) instead.
- Config, docs, generated code, one-off scripts, spikes the user called throwaway.
- The user said "no tests" for this task.

Write one line: `TDD skipped: <reason>` — never skip silently.

## Turning it on/off

```
/kasi-tdd on        # writes "tdd": "on" to .kasidit/config.json (project)
/kasi-tdd off       # writes "tdd": "off"
/kasi-tdd <task>    # run one task test-first without changing config
```

When `tdd` is on, `/kasi-fix` and `/kasi-backend fix` start with the regression test (§ Bug fixes) and `test-writer` is dispatched for RED before the implementer edits source.
