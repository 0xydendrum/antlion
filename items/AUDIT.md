# antlion Item Audit

**Status:** Final audit report for the `antlion` benchmark release.  
**Scope:** 990 kept items across 8 categories and `py | js | go | rs`; 61 defective items were dropped during the 2026-12-03 re-audit and 0 defects remain among kept items.

> **Core Finding:** The final audit confirms that all retained items pass the required checks, while two `security_fix` Go items (`S/M taskgraph sec-cron-range`) were dropped after a rebuild exposed gold build errors.

**Note:** Shuffled test order is not available through the grader; gold is run 3 times in plain order.

## Kept Items

| category | size | py | js | go | rs |
|---|---:|---:|---:|---:|---:|
| bug_hunt | S | 12 | 12 | 12 | 12 |
| bug_hunt | M | 12 | 12 | 12 | 12 |
| bug_hunt | L | 4 | 4 | 4 | 4 |
| debug_log | S | 12 | 12 | 12 | 12 |
| debug_log | M | 12 | 12 | 12 | 12 |
| debug_log | L | 4 | 4 | 4 | 4 |
| build_spec | S | 12 | 12 | 12 | 12 |
| build_spec | M | 12 | 12 | 12 | 12 |
| build_spec | L | 4 | 4 | 4 | 4 |
| security_fix | S | 12 | 12 | 11 | 12 |
| security_fix | M | 12 | 12 | 11 | 12 |
| security_fix | L | 4 | 4 | 4 | 4 |
| write_tests | S | 12 | 12 | 12 | 12 |
| write_tests | M | 12 | 12 | 12 | 12 |
| write_tests | L | 4 | 4 | 4 | 4 |
| refactor | S | 12 | 10 | 9 | 9 |
| refactor | M | 12 | 10 | 9 | 9 |
| refactor | L | 4 | 4 | 4 | 4 |
| vuln_hunt | S | 19 | 19 | 19 | 19 |
| vuln_hunt | M | 19 | 19 | 19 | 19 |
| vuln_hunt | L | 4 | 4 | 4 | 4 |
| clean_control | S | 19 | 19 | 19 | 19 |
| clean_control | M | 19 | 19 | 19 | 19 |
| clean_control | L | 4 | 4 | 4 | 4 |

## Defects

The following items were dropped because they failed the audit checks:

- `build_spec.S.ledgerline.reports.running_balance.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.enter.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.parse_and.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.parse_or.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rules.apply_rules.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rules.eval_expr.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.clock.from_parts.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.pacing.delay.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.pacing.delay_table.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.sched.set_deps.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.sched.set_limits.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.state.json_depth.go`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.reports.running_balance.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.enter.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.parse_and.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.parse_or.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rules.apply_rules.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rules.eval_expr.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.clock.from_parts.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.pacing.delay.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.pacing.delay_table.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.sched.set_deps.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.sched.set_limits.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.state.json_depth.js`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.reports.running_balance.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.enter.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.parse_and.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rulefmt.parse_or.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rules.apply_rules.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.ledgerline.rules.eval_expr.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.clock.from_parts.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.pacing.delay.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.pacing.delay_table.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.sched.set_deps.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.sched.set_limits.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `build_spec.S.taskgraph.state.json_depth.rs`: splice span does not reproduce the base file with the gold function; gold run status `build_error`
- `security_fix.L.ledgerline.sec-csv-formula.rs`: visible tests fail on the start state: `['ledgerline::cases::case_csv__csv_format_guard', 'ledgerline::cases::case_files__export_csv']`
- `security_fix.L.ledgerline.sec-html.rs`: visible tests fail on the start state: `['ledgerline::cases::case_files__export_html', 'ledgerline::cases::case_files__html_escape_op']`
- `security_fix.L.taskgraph.sec-state-depth.rs`: visible tests fail on the start state: `['taskgraph::cases::case_state__load_too_deep', 'taskgraph::unit::state_limits_and_depth']`
- `security_fix.M.taskgraph.sec-cron-range.go`: gold run status `build_error`
- `security_fix.M.ledgerline.sec-authz-void.rs`: visible tests fail on the start state: `['ledgerline::cases::case_auth__auth_viewer_read_only']`
- `security_fix.M.ledgerline.sec-csv-formula.rs`: visible tests fail on the start state: `['ledgerline::cases::case_csv__csv_format_guard', 'ledgerline::cases::case_files__export_csv']`
- `security_fix.M.ledgerline.sec-html.rs`: visible tests fail on the start state: `['ledgerline::cases::case_files__export_html', 'ledgerline::cases::case_files__html_escape_op']`
- `security_fix.M.ledgerline.sec-limit-nest.rs`: visible tests fail on the start state: `['ledgerline::cases::case_rules__rules_nest_limit', 'ledgerline::unit::rule_nest_limit']`
- `security_fix.M.ledgerline.sec-path-abs.rs`: visible tests fail on the start state: `['ledgerline::cases::case_files__files_path_reject', 'ledgerline::unit::path_normalize']`
- `security_fix.M.taskgraph.sec-argv-chars.rs`: visible tests fail on the start state: `['taskgraph::cases::case_argv__space_param', 'taskgraph::unit::argv_never_splits_and_rejects_injection']`
- `security_fix.M.taskgraph.sec-crlf.rs`: visible tests fail on the start state: `['taskgraph::cases::case_logs__format_strips_crlf', 'taskgraph::unit::log_line_cannot_be_split']`
- `security_fix.M.taskgraph.sec-cron-range.rs`: visible tests fail on the start state: `['taskgraph::cases::case_cron__parse_range_error', 'taskgraph::unit::cron_fields_and_next_fire']`
- `security_fix.M.taskgraph.sec-path.rs`: visible tests fail on the start state: `['taskgraph::cases::case_store__traversal', 'taskgraph::unit::store_paths']`
- `security_fix.M.taskgraph.sec-state-depth.rs`: visible tests fail on the start state: `['taskgraph::cases::case_state__load_too_deep', 'taskgraph::unit::state_limits_and_depth']`
- `security_fix.S.taskgraph.sec-cron-range.go`: gold run status `build_error`
- `security_fix.S.ledgerline.sec-authz-void.rs`: visible tests fail on the start state: `['ledgerline::cases::case_auth__auth_viewer_read_only']`
- `security_fix.S.ledgerline.sec-csv-formula.rs`: visible tests fail on the start state: `['ledgerline::cases::case_csv__csv_format_guard', 'ledgerline::cases::case_files__export_csv']`
- `security_fix.S.ledgerline.sec-html.rs`: visible tests fail on the start state: `['ledgerline::cases::case_files__export_html', 'ledgerline::cases::case_files__html_escape_op']`
- `security_fix.S.ledgerline.sec-limit-nest.rs`: visible tests fail on the start state: `['ledgerline::cases::case_rules__rules_nest_limit', 'ledgerline::unit::rule_nest_limit']`
- `security_fix.S.ledgerline.sec-path-abs.rs`: visible tests fail on the start state: `['ledgerline::cases::case_files__files_path_reject', 'ledgerline::unit::path_normalize']`
- `security_fix.S.taskgraph.sec-argv-chars.rs`: visible tests fail on the start state: `['taskgraph::cases::case_argv__space_param', 'taskgraph::unit::argv_never_splits_and_rejects_injection']`
- `security_fix.S.taskgraph.sec-crlf.rs`: visible tests fail on the start state: `['taskgraph::cases::case_logs__format_strips_crlf', 'taskgraph::unit::log_line_cannot_be_split']`
- `security_fix.S.taskgraph.sec-cron-range.rs`: visible tests fail on the start state: `['taskgraph::cases::case_cron__parse_range_error', 'taskgraph::unit::cron_fields_and_next_fire']`
- `security_fix.S.taskgraph.sec-path.rs`: visible tests fail on the start state: `['taskgraph::cases::case_store__traversal', 'taskgraph::unit::store_paths']`
- `security_fix.S.taskgraph.sec-state-depth.rs`: visible tests fail on the start state: `['taskgraph::cases::case_state__load_too_deep', 'taskgraph::unit::state_limits_and_depth']`

## Weak Sites

No weak sites were reported: none of the retained items had mutants that survived the hidden suite.

## Below the v1 Minimum

No items remained below the v1 minimum after the 2026-12-03 re-audit.

**Write Tests reference score:** min `0.9`, mean `1.00` over `112` items.

## Re-Audit: 2026-12-03 ~6:30 PM

`build_spec` and `security_fix` were rebuilt after two fixes (brace-language stub end line, Rust test binary) and re-audited alone:

- **Audited:** 224
- **Defective dropped:** 2 (`security_fix S/M taskgraph sec-cron-range go`: gold `build_error`)
- **Kept:** 222

The final full audit replaces this file before the release.

### Refactor Audit

`refactor py` (12 S, 12 M, 4 L, from Flash smells) was audited alone:

- **Audited:** 28
- **Defects:** 0

`refactor js/go/rs` (+ `py` again) was audited alone on 2026-12-03 ~9:30 PM:

- **Audited:** 96
- **Defects:** 0
- **Kept:** 96 (`py 12/12/4`, `js 10/10/4`, `go 9/9/4`, `rs 9/9/4`)

## vuln_hunt (Added 2026-12-04)

`vuln_hunt` was added on 2026-12-04 and audited separately in `build/out/vuln/stage`, then merged.

- **Wall time:** 863 s
- **Concurrency:** 8 containers at a time
- **Audited:** 168
- **Defective dropped:** 0
- **Kept:** 168
- **Defects among kept:** 0

| category | size | py | js | go | rs |
|---|---:|---:|---:|---:|---:|
| vuln_hunt | S | 19 | 19 | 19 | 19 |
| vuln_hunt | M | 19 | 19 | 19 | 19 |
| vuln_hunt | L | 4 | 4 | 4 | 4 |
| clean_control | S | 19 | 19 | 19 | 19 |
| clean_control | M | 19 | 19 | 19 | 19 |
| clean_control | L | 4 | 4 | 4 | 4 |

**Flawed checks:** Qwen3.8 Flash Next (16 py) and Qwen4-35B-A3B (the rest), each accepted by `build/vuln_flash.py`'s mechanical check; 7 rejected (`build/out/vuln/rejected/`: a test-data backdoor x5, contrived state x1, 1 superseded).
