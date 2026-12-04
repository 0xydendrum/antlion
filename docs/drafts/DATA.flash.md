# Data dictionary

## Review notes

- The first draft stopped before `results.jsonl`, `metrics.json`, `per_cell.csv`, and `report.html`; it was incomplete.
- It did not fully cover the nested structures written by `metrics.py`, especially `metrics.json` beyond `M1`.
- It did not include every top-level field written by `metrics.py`, such as `models`, `pairs`, `items`, `harness_errors`, `conditional`, and `by_lang`.
- It did not explain `cluster_ci`, Wilson intervals, Holm adjustment, or the special meaning of `site` consistently enough.
- It did not distinguish fields that can be `null` when the underlying Inspect log lacks score metadata.
- It did not describe `report.html` without inventing fields. Since no `report.html` generator code is attached, the improved version keeps that section conservative and only describes the file as a generated HTML report derived from the same run data.
- `limit` in `results.jsonl` comes from Inspect log data, so its allowed values are not fully specified by the attached `antlion/metrics.py`. The improved version states that rather than inventing values.
- `failure` can come from scorer metadata or score explanation, so the improved version lists the preregistered failure kinds from `PLAN.md` but notes that the code can store a scorer explanation string.
- `M6.tokens_per_solved` and `M6.seconds_per_solved` are computed from all rows divided by solved rows, not only from solved rows. The improved version states that clearly.
- `M3` values can be `null` when there are no paired items. The improved version includes that.
- `cluster_ci` can contain `null` bounds when fewer than two clusters exist. The improved version includes that.

## items/<category>/<size>/<lang>.jsonl

One JSON object per line. Each line is one frozen item record.

| field | type | unit or allowed values | meaning |
|---|---|---|---|
| `id` | string | item id | Unique item identifier. |
| `version` | integer | `1` | Item record schema version. |
| `category` | string | `bug_hunt`, `security_fix`, `debug_log`, `build_spec`, `write_tests`, `refactor` | Task category. |
| `size` | string | `S`, `M`, `L` | Task scope: Small, Med, or Large. |
| `lang` | string | `py`, `js`, `go`, `rs` | Language key. |
| `seed` | string | app name or small-seed id | Seed source label, such as `ledgerline`. |
| `origin` | string | `operator`, `authored` | How the start-state defect was produced. |
| `base` | string | repo-relative path | Reference tree containing the correct solution. |
| `hidden` | string | repo-relative path | Hidden overlay tree copied into the grader workspace only. |
| `start_overlay` | object | path -> file text or `null` | Start-state changes applied to `base`. A `null` value means delete that path. |
| `editable` | array of strings | exact paths or globs | Paths whose model changes are harvested for grading. |
| `shown` | array of strings | repo-relative paths | Files shown in the prompt for Med items. |
| `splice` | object | Small items only | Target span for Small items. |
| `splice.file` | string | repo-relative path | File containing the target function. |
| `splice.func` | string | function name | Target function name. |
| `splice.start` | integer | 1-based line number | First line of the target span, inclusive. |
| `splice.end` | integer | 1-based line number | Last line of the target span, inclusive. |
| `site` | string | cluster id | Defect-site cluster id. `site` is the cluster used for every confidence interval. |
| `prompt` | string | free text | Task prompt text shown to the model. |
| `grade` | object | grading spec | Grader configuration for this item. |
| `grade.kind` | string | `suite`, `mutation`, `suite+struct` | Pass-rule kind. |
| `grade.expect_ids` | array of strings | test ids | Expected hidden test ids that must pass. |
| `grade.exploit_ids` | array of strings | test ids | Exploit-case test ids for security items. |
| `grade.mutants` | array of objects | mutation spec | Mutants used for Write Tests items. |
| `grade.mutants[].id` | string | mutant id | Mutant identifier. |
| `grade.mutants[].overlay` | object | path -> file text | File overlay that creates this mutant. |
| `grade.kill_threshold` | number | ratio from `0` to `1` | Required killed/total mutation ratio. |
| `grade.struct` | array of objects | structural checks | Structural checks for Refactor items. |
| `grade.struct[].check` | string | `max_ccn`, `max_nloc`, `max_params`, `no_duplicate`, `defines`, `calls`, `absent` | Structural check kind. |
| `grade.struct[].file` | string | repo-relative path | File checked by the structural rule. |
| `grade.struct[].func` | string | function name | Function checked by the structural rule. |
| `grade.struct[].value` | number | integer limit | Limit for checks such as `max_ccn`, `max_nloc`, and `max_params`. |
| `grade.struct[].files` | array of strings | repo-relative paths | Files checked by `no_duplicate` or `absent`. |
| `grade.struct[].min_tokens` | integer | token count | Minimum token overlap threshold for duplicate detection. |
| `grade.struct[].name` | string | identifier name | Name checked by `defines` or `calls`. |
| `grade.struct[].in` | array of arrays | pairs `[file, func]` | Call-site pairs checked by `calls`. |
| `grade.struct[].regex` | string | regular expression | Pattern checked by `absent`. |
| `grade.timeout_s` | integer | seconds | Grader timeout for this item. |
| `grade.tripwire_ids` | array of strings | test ids | Hidden tripwire test ids that must fail. |
| `grade.metamorphic` | object | path -> file text | Behaviour-equal variant of the correct code used by Write Tests. |
| `key` | object | answer key | Private grading information. |
| `key.fault` | array of objects | fault locations | Known