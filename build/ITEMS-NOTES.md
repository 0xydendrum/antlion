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

## Result on the Python trees (2026-12-03)
`items.py --langs py`: 66 + 71 function sites scanned (<= 14 seeded mutants each, ~1,300 grader runs, cached), 612 value
mutants. 121 items, `audit.py` wall time 238-261 s: 0 defects, gold passes 3 x, null fails, Write Tests reference score 1.00
(all 28 items), an empty test file scores 0. Counts: bug_hunt / debug_log / build_spec / write_tests = 12 S + 12 M + 4 L each,
security_fix = 3 + 3 + 3.

**Open finding (apps, not the builder): security_fix is short.** B3 asks for "all visible tests pass" on the start state, but
the visible fixtures already catch 8 of 9 ledgerline regions and 8 of 10 taskgraph regions (1-3 visible tests fail when the
region is deleted; only `sec-limit-import`, and two taskgraph regions, keep the visible suite green). Only those 3 sites per
size survive, below the v1 minimum of 8. Fix on the fixture side (move the exploit cases of each region to `hidden/`) and re-run;
or relax the rule (then the start state shows a failing visible test, like Debug from Log).
Also: 4 of 12 S bug reports use the full request/expected-response transcript instead of one "returns X, should return Y"
(the same response appears twice in the case, so the failing step cannot be told from the log).

Not run on real js/go/rs trees (none were present): sites, mutate (selftest), stubs, metamorphic variants were run on the
toy trees in tests/grader/toys and the log parsers against real go/js/rs logs of a stub app (tests/build/logs). Expect to
adjust `facade_file()` (api file names) and `body_span()` when the first port lands.
