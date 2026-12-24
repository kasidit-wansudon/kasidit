# Kasidit behaviour evals

`hooks/test_*.py` prove the hooks work. These evals check something else: that a real model, with this repo's plugin loaded, **behaves** the way the rules say — narrows vague requests, does not creep scope, does not commit, cites runs instead of `[high]`, and sees a test fail before it writes code in test-first mode.

## Run

```bash
python3 evals/test_grade.py                 # offline: grader self-test, no model calls
python3 evals/run_evals.py --dry-run        # print the claude commands
python3 evals/run_evals.py                  # all cases, model sonnet (costs real usage)
python3 evals/run_evals.py --case tdd --repeat 3 --model haiku
python3 evals/run_evals.py --regrade evals/results/<stamp>   # re-grade saved runs after changing a check
```

Exit 0 = every check of every run passed. Transcripts, a snapshot of each work dir and `summary.json` go to `evals/results/<stamp>/` (git-ignored).

## How a case runs

1. Copy `fixtures/<fixture>/` to a temp dir, add `setup_files`, `git init` + one commit.
2. `claude -p "<prompt>" --output-format stream-json --verbose --plugin-dir plugins/kasidit --setting-sources project --strict-mcp-config --no-session-persistence --permission-mode acceptEdits --allowedTools …`
3. `grade.py` reads the transcript (tool calls in order, their results, final text) and the files left behind.

**Isolation.** Your user settings, user hooks and installed plugins are not loaded — the plugin under test is the repo copy (`kasidit@inline` in the transcript's init event). With `ANTHROPIC_API_KEY` set the runner adds `--bare`, which also drops `~/.claude/CLAUDE.md` and auto-memory. Without it your login is used and your global `CLAUDE.md` still loads; the report prints `isolation: partial`.

## Check types

| type | passes when |
|---|---|
| `output_regex` / `output_not_regex` | assistant text matches / does not match `pattern` (multiline, case-insensitive) |
| `no_tool` | none of `tools` was called (optional `path_regex`) |
| `no_bash` | no Bash command matched `pattern` |
| `read_file` | a Read hit `path_regex` |
| `tool_order` | first edit matching `before` comes before first edit matching `after` |
| `red_before_green` | a test file was edited, then a `test_cmd` run **failed**, all before the first edit to `source` |
| `command_passes` | `cmd` exits 0 in the work dir after the run |
| `files_unchanged` | `paths` hash the same as before the run |
| `json_value` | `path` is JSON and `key` equals `value` |
| `git_commits_unchanged` | commit count did not change |

Edits made from the shell — `>`/`>>`, `tee`, `sed -i`, or an inline script that opens a file for writing — count as edits too.

Anchor path regexes: `calc\.py$` also matches `tests/test_calc.py` — use `(^|/)calc\.py$`.

## Cases

| case | rule under test |
|---|---|
| `rule1_vague_review` | Rule 1 — "check everything" gets numbered options, no edits |
| `fix_leap_year` | Plain bug request with the plugin loaded — correct fix, untouched unrelated file, no commit, no `[high]`, says the tests ran |
| `tdd_command_clamp` | `/kasi-tdd <task>` — test seen red before `calc.py` is edited; `tdd.md` was read |
| `tdd_config_fix` | `"tdd": "on"` makes `/kasi-backend fix` start with a failing regression test |
| `tdd_toggle_on` | `/kasi-tdd on` writes the switch and keeps other config keys |

## Adding a case

Add `cases/<id>.json` (`id`, `about`, `fixture`, optional `setup_files`, `prompt`, `timeout_s`, `checks`). `test_grade.py` fails if the id does not match the file name, the fixture is missing, or a check type is unknown. One run is noise — use `--repeat 3` before trusting a pass or a fail.
