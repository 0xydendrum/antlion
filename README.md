# antlion

We publish antlion, a coding evaluation kit that measures model coding across scopes. We use it to ask where coding breaks as the job gets bigger.

## TL;DR
- **Qwen4-35B-A3B Agentic R3 (`--length smoke`, all 8 categories incl. `vuln_hunt` & `clean_control`, 70 items, 0 harness errors):** Small **78.1%**, Med **84.4%**, Large **87.5%** (`100%` across S/M/L on `bug_hunt`, `debug_log`, `build_spec`, `refactor`, and `clean_control`; paired `vuln_hunt` + `clean_control` Youden's $J$: **+0.25** S -> **+0.75** M -> **+1.00** L).
- **Inkling 2 Mini (`--length smoke`, 6 v0.1.0 categories, 52 items):** Small **54.2%**, Med **70.8%**, Large **100.0%** (baseline Qwen3.5-4B).
- **Qwen3.5-4B (`--length standard`, 7 categories, 357 items):** Small **33.8%**, Med **38.4%**, Large **50.0%** (`bug_hunt` S `83.3%` -> M `62.5%` -> L `50.0%`; `vuln_hunt` S `16.7%` -> M `12.5%` -> L `0.0%`).

## What is in it
We built antlion around 8 categories, 3 sizes, and 4 languages: Python, JavaScript, Go, and Rust. The audit record holds **990** audited items across 8 categories and 4 languages (822 defect/task items in v0.1.0 plus 168 matched `clean_control` negative controls in v0.2.0), with 0 defects among kept items (`items/AUDIT.md`, `items/MANIFEST.sha256`). Every item is graded by running code; we do not use an LLM judge.

| category | what the model does | how it is graded |
| --- | --- | --- |
| Bug Hunt | Fix an operator bug from an issue. | All hidden tests pass and tripwire tests fail. |
| Security Fix | Restore a removed protective check. | Exploit cases and functional cases pass. |
| Debug from Log | Read a failing test log, name the fault, and fix it. | All hidden tests pass and localization is recorded. |
| Build from Spec | Implement a stubbed function from its doc comment and design notes. | All hidden tests pass. |
| Write Tests | Write tests for correct code. | The tests pass on correct code and its variant, and kill enough mutants. |
| Refactor | Restructure code to a stated goal. | Tests pass and structural checks pass. |
| Vuln Hunt | Find a planted vulnerability in a small app. | Hidden exploit tests pass and functional tests pass. |
| Clean Control | Audit already-sound code without knowing whether a defect exists (`FAULT: NONE` vs `FAULT: path:line`). | True abstention with zero net code edits passes; unnecessary edits or false alarms fail (`M8` specificity, regression rate, and paired `vuln_hunt` Youden's $J$). |

Small: the target function alone. The model returns one function, and we splice it into the full app before grading.
Med: 2 to 5 files. The model returns whole files or SEARCH/REPLACE blocks, and we grade the app.
Large: the whole repo in an agent container. The model uses bash, text_editor, run_tests, and submit for up to 30 turns.

## Quick start
```bash
docker build -t antlion-sandbox:0.1 sandbox/
pip install inspect-ai
python -m antlion run --model llama-server/<model> --base-url http://127.0.0.1:8080/v1 --length smoke --log-dir runs/<id>
python -m antlion.metrics runs/<id> --out runs/<id>/metrics
python -m antlion.report runs/<id>/metrics
```

## Results
Run data, metrics, and reports are stored under `results/<run>/`.

### Smoke 2 (`results/20261204-smoke2/metrics.json`, 52 items/model across 6 v1.0 categories, 0 harness errors)

| model | Small | Med | Large |
| --- | --- | --- | --- |
| `inkling-2-mini-sq-20` | 54.2% | 70.8% | 100.0% |
| `Qwen3.5-4B-UD-Q4_K_XL` | 12.5% | 58.3% | 66.7% |

Note: Smoke 2 Small ran before the `al-2026-12-04-2` callee/type context fix.

### Standard run (`results/20261204-standard-qwen35/metrics.json`, 357 items across all 7 categories incl. `vuln_hunt`, after the Small context fix, 0 harness errors)

| model | Small | Med | Large |
| --- | --- | --- | --- |
| `Qwen3.5-4B-UD-Q4_K_XL` | 33.8% | 38.4% | 50.0% |

Key scope trends for `Qwen3.5-4B-UD-Q4_K_XL`:
- `bug_hunt`: Small `83.3%` -> Med `62.5%` -> Large `50.0%`.
- `vuln_hunt`: Small `16.7%`, Med `12.5%`, Large `0.0%`.
- `write_tests`: `0.0%` across sizes.
- By language: Python `44.0%`, Go `39.3%`, Rust `35.2%`, JS `29.2%`.

Note: Inkling's paired standard pass was stopped early at 116/165 Small items when the pod was removed (`runs/20261204-standard/NOTES.txt`).

### v0.2.0 8-category run (`results/20261206-qwen4-r3-smoke/metrics.json`, 70 items incl. `vuln_hunt` and `clean_control`, 0 harness errors)

| model | Small | Med | Large | `clean_control` specificity (S / M / L) | Youden's $J$ (S / M / L) |
| --- | --- | --- | --- | --- | --- |
| `qwen4-35b-a3b-agentic-iq4xs` (R3, Strata `:8099`) | 78.1% | 84.4% | 87.5% | 100.0% / 100.0% / 100.0% | +0.25 / +0.75 / +1.00 |

Key observations on `qwen4-35b-a3b-agentic-iq4xs`:
- `100.0%` across S, M, and L on `bug_hunt`, `debug_log`, `build_spec`, `refactor`, and `clean_control` (`0` false positives and `0` regressions on clean code).
- `vuln_hunt` recall scales strongly with scope (`25.0%` S -> `75.0%` M -> `100.0%` L) with `100.0%` exact line localization across all 4 languages (`M5v`).
- Balanced cross-language pass rates: Go `81.2%`, JS `81.2%`, Python `79.2%`, Rust `78.6%`.
- Combined 3-model comparison report: `results/20261206-3model-smoke/report.html`.

## Hardware and software
The sandbox image contains Python 3.12, Node 22, Go 1.25, and Rust 1.100. We use Inspect AI 0.3.291. We served the two test models on a rented 2x RTX 3090 (Lium), with Inkling through Strata and Qwen3.5-4B through llama.cpp.

## Files
```text
antlion/    CLI, catalog, tasks, agent, extract, grade, metrics, report
sandbox/    Dockerfile, compose files, trusted grader scripts
apps/       ledgerline and taskgraph in py, js, go, rs
build/      test generation, mutation, item build, audit
items/      frozen JSONL item records and manifest
docs/       METHOD.md, DATA.md, CONTRACTS.md, APP-BRIEF.md
tests/      unit, mockllm, tamper, and Docker tests
results/    per-run metrics and report outputs
```

## Method, data, limits
See docs/METHOD.md and docs/DATA.md.

- Med and Large differ in scope and mode: Med is one reply, Large is an agent run.
- We report pooled results for Large cells because per-cell sample sizes are small.
- The apps are synthetic two-application codebases (`ledgerline` and `taskgraph`), and source lengths differ across language ports (from ~1,560 lines in Python to ~3,100 lines in Rust).

## Citation
Please cite this repository through `CITATION.cff`. Credit: 0xydendrum.