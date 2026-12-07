# Data Dictionary

This document defines the schema for every artifact produced by `antlion`: frozen item records, run manifests, per-item results, preregistered metrics, CSV tables, and the self-contained HTML report.

---

## 1. Item Records: `items/<category>/<size>/<lang>.jsonl`

One JSON object per line. Each line is one frozen item record.

| Field | Type | Unit or Allowed Values | Meaning |
|---|---|---|---|
| `id` | string | item id | Unique item identifier. |
| `version` | integer | `1` | Item record schema version. |
| `category` | string | `bug_hunt`, `security_fix`, `debug_log`, `build_spec`, `write_tests`, `refactor`, `vuln_hunt`, `clean_control` | Task category. |
| `size` | string | `S`, `M`, `L` | Task scope: Small, Med, or Large. |
| `lang` | string | `py`, `js`, `go`, `rs` | Language key. |
| `seed` | string | app name or small-seed id | Seed source label, such as `ledgerline`. |
| `origin` | string | `operator`, `authored`, `authored-flash` | How the start-state defect was produced. |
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
| `key.fault` | array of objects | fault locations | Known fault locations for grading. |
| `limits` | object | run limits | Turn, token, and seconds limits recorded for the item. |

---

## 2. Run Manifest: `results/20261204-smoke2/run.json`

Run manifest written before scoring.

| Field | Type | Unit or Allowed Values | Meaning |
|---|---|---|---|
| `run_id` | string | run id | Identifier for the run. |
| `started_est` | string | EST timestamp | When the run started. |
| `length` | string | `smoke`, `standard`, `full` | Run length profile. |
| `note` | string | free text | Human-readable run note. |
| `code` | object | git state | Commit and dirty flag for the code used. |
| `items` | object | item manifest | Manifest SHA-256 and number of item files. |
| `sandbox_image` | string | image digest | Sandbox image digest used by the run. |
| `harness` | object | harness versions | Inspect AI and Python versions. |
| `models` | array of objects | model specs | Model id, serving details, weights, and generation settings. |

---

## 3. Per-Item Results: `results/20261204-smoke2/results.jsonl`

One JSON object per line. Each line is one model x item result.

| Field | Type | Unit or Allowed Values | Meaning |
|---|---|---|---|
| `model` | string | model id | Model that produced the result. |
| `run` | string | run id | Run that produced the result. |
| `id` | string | item id | Item identifier. |
| `category` | string | `bug_hunt`, `security_fix`, `debug_log`, `build_spec`, `write_tests`, `refactor`, `vuln_hunt`, `clean_control` | Task category. |
| `size` | string | `S`, `M`, `L` | Task scope. |
| `lang` | string | `py`, `js`, `go`, `rs` | Language key. |
| `site` | string | cluster id | Defect-site cluster id. |
| `pass` | boolean | true or false | Whether the item passed. |
| `failure` | string or null | failure kind or scorer explanation | Failure kind, or null when passed. |
| `pass_share` | number or null | ratio from `0` to `1` | Share of hidden cases passing. |
| `mutation_score` | number or null | ratio from `0` to `1` | Killed/total mutation score for Write Tests. |
| `loc_exact` | boolean or null | true or false | Exact localization hit for Debug from Log or Vuln Hunt. |
| `loc_func` | boolean or null | true or false | Same-function localization hit. |
| `tokens` | integer | tokens | Total model usage tokens. |
| `seconds` | number | seconds | Total item time. |
| `turns` | integer | assistant turns | Number of assistant messages. |
| `limit` | string or null | Inspect limit type | Limit type recorded by Inspect, or null. |

---

## 4. Preregistered Metrics: `results/20261204-smoke2/metrics.json`

Preregistered metrics written by `antlion/metrics.py`.

| Field | Type | Unit or Allowed Values | Meaning |
|---|---|---|---|
| `models` | object | model id -> metrics | Per-model metrics. |
| `models[].items` | integer | count | Number of items for the model. |
| `models[].harness_errors` | integer | count | Number of harness errors. |
| `models[].M1` | object | `<category>.<size>` -> rate | Pass rate per category and size, languages pooled. |
| `models[].M1.<cell>.n` | integer | count | Number of items in the cell. |
| `models[].M1.<cell>.passed` | integer | count | Number passed. |
| `models[].M1.<cell>.rate` | number or null | ratio from `0` to `1` | Pass rate. |
| `models[].M1.<cell>.wilson` | array of numbers | `[lo, hi]` | Wilson 95% interval. |
| `models[].M1.<cell>.cluster_ci` | array of numbers or null | `[lo, hi]` | Cluster bootstrap 95% interval; bounds are null when fewer than two clusters exist. |
| `models[].M1.<cell>.sites` | integer | count | Number of defect-site clusters in the cell. |
| `models[].M2` | object | `S`, `M`, `L` -> rate | Antlion score per size, mean of category pass rates. |
| `models[].M3` | object | `S->M`, `S->L` -> paired result | Scope cliff paired difference, CI, and bootstrap p. Values can be null when there are no paired items. |
| `models[].M4` | object | `S`, `M`, `L` -> rate | Write Tests mutation score per size. |
| `models[].M5` | object | language -> localization | Debug from Log localization by language. |
| `models[].M5v` | object | language -> localization | Vuln Hunt localization by language. |
| `models[].M6` | object | cost metrics | Tokens per solved item, seconds per solved item, and mean Large turns. |
| `models[].M7` | object | failure kind -> count | Failure-kind counts (including `false_positive` for `clean_control`). |
| `models[].M8` | object | `S`, `M`, `L` -> calibration | `clean_control` calibration: `specificity`, `fpr`, `regression_rate`, `paired_n`, and `youden_j` paired with `vuln_hunt`. |
| `models[].conditional` | object | conditional rates | Pass rate given valid format and given build. |
| `models[].by_lang` | object | language -> rate | Pass rate by language. |
| `pairs` | array of objects | model pair -> size comparisons | Paired model comparison with Holm-adjusted p values. |
| `pairs[].a` | string | model id | First model. |
| `pairs[].b` | string | model id | Second model. |
| `pairs[].M2_by_size` | object | `S`, `M`, `L` -> paired result | Paired difference, CI, p, and `p_holm` by size. |

---

## 5. CSV Table: `results/20261204-smoke2/per_cell.csv`

CSV table with one row per model, category, size, and language.

| Column | Type | Unit or Allowed Values | Meaning |
|---|---|---|---|
| `model` | string | model id | Model. |
| `category` | string | `bug_hunt`, `security_fix`, `debug_log`, `build_spec`, `write_tests`, `refactor`, `vuln_hunt`, `clean_control` | Task category. |
| `size` | string | `S`, `M`, `L` | Task scope. |
| `lang` | string | `py`, `js`, `go`, `rs` | Language key. |
| `n` | integer | count | Number of items. |
| `passed` | integer | count | Number passed. |
| `rate` | number | ratio from `0` to `1` | Pass rate. |

---

## 6. HTML Report: `results/20261204-smoke2/report.html`

Self-contained HTML report generated from the same run data. It includes the scope cliff slope chart, category x size heat table, language table, other metrics, outcome bars, and paired model comparison. Hover text uses SVG `<title>`; no JavaScript is used.
