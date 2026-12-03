# Item builder notes (unit IB)

Files: `lex.py` (string/comment masking), `sites.py` (B1), `mutate.py` (B2), `logparse.py` (crash / got-vs-want / readable
logs), `items.py` (B3), `audit.py` (B4), `dockgrade.py` (+ `full_log=True`). Checks: `python3 build/mutate.py --selftest`,
`tests/build/` (pytest, no containers).

Run order: `python3 build/items.py --apps ledgerline taskgraph --langs py [js go rs]`, then `python3 build/audit.py`
(fills `expect_ids` / `tripwire_ids` / `exploit_ids` / `timeout_s`, drops defective items, writes `items/AUDIT.md` and
`items/MANIFEST.sha256`). Classification results are cached in `build/.cache/` (git-ignored), keyed by the exact files.
Site selection uses the intersection of the languages given, so re-running with more languages can change which sites
the py items use: re-run both scripts before the item hash is frozen.

## Decisions and deviations
- Function spans: Python uses `ast` (same result as indentation, safe with multi-line strings); brace languages match braces
  on the masked text (strings, comments, raw strings, templates, regex literals, lifetimes are hidden).
- `result.json` only keeps 2,000 chars of log, so `dockgrade.grade_files(..., full_log=True)` runs grade.py's own `main()` with
  the first `run_tests()` log added as `log_full` (the grader is not changed). Crash vs assertion mismatch, the wrong
  response in bug reports, and the Debug from Log text all come from that log.
- Value mutants: every failure is an assertion mismatch (py `E assert`, go no `panic:`, rs panics starting `assertion`, js
  `ERR_ASSERTION`), not more than 30% of the hidden cases fail, no timeout/build error. Mutant runs use a short job
  timeout (5x the base run + 30 s, at least 60 s) so a hanging mutant costs one minute.
- **Write Tests and TRUSTED:** `antlion/workspace.py grade_workspace` keeps every TRUSTED-listed test file in the mutation
  workspace, and the apps list their generated case tests (`tests/test_cases_*.py` ...) in TRUSTED. Left alone, an empty
  model file would pass and kill every mutant. The item therefore carries `start_overlay["TRUSTED"]` = the base TRUSTED
  without test files (the scorer reads TRUSTED from the start state). The audit proves it: an empty test file scores 0.
- Write Tests gold = every visible + hidden case file merged by `gen_tests.generate(lang, files, app, "model")` at the model's
  test path (hidden reference tests, as B4 says). Metamorphic variant = 3 comment lines on top + a blank line after each function.
- Build from Spec: the splice span starts at the doc comment for brace languages (it sits above the `def` line). A language whose
  function has code on the `{` line or a one-line body is skipped for that site; unused imports after stubbing make a Go site
  invalid and the site is replaced.
- Security regions: the S splice is the function around the region (not always an anchored function, e.g. `api.op_set_role`).
  The report text names the feature (FEATURE table in items.py), never the class or the fix.
- Debug from Log: the visible-only run of the mutated tree, from the first failure on, trimmed to 3,000 chars (head + summary).
- Bug reports: the smallest failing hidden case; the failing step is found from the got/want pair in the log. When it cannot be
  found (or two steps share the same response) the text lists the full request/expected-response sequence instead.
- The audit cannot shuffle test order or pass `-shuffle=on` (the grader has no such option); it runs gold 3 times in plain order.
  Python's hash seed is random per process anyway.
- Refactor is a stub: `CATEGORIES` in items.py has no entry for it; the audit counts it as 0 items.
