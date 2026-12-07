# antlion

[![Version](https://img.shields.io/badge/version-v0.2.0-blue)](CHANGELOG.md)
[![Items](https://img.shields.io/badge/items-990_audited_items-green)](items/AUDIT.md)
[![Languages](https://img.shields.io/badge/languages-Python_|_JS_|_Go_|_Rust-orange)](docs/CONTRACTS.md)
[![Sandbox](https://img.shields.io/badge/sandbox-Inspect_AI_+_Docker-lightgrey)](#quick-start-and-reproducibility)
[![License: MIT](https://img.shields.io/badge/license-MIT-8250df)](LICENSE)

**antlion** is a multi-scope coding evaluation benchmark that measures where language-model software engineering breaks down as task scope expands from an isolated function to a multi-file slice to a full multi-turn repository. It isolates scope and agentic mode from task variation by planting the *same* underlying defect or specification across two isomorphic, dependency-free target applications (`ledgerline` and `taskgraph`, each implemented identically in **Python 3.12, JavaScript ESM [Node 22], Go 1.25, and Rust**) and presenting it at three controlled scopes: **Small (`S` — single function)**, **Medium (`M` — 2 to 5 files, single-turn)**, and **Large (`L` — full repository, 30-turn tool-using agent episode)**.

The benchmark covers **990 audited items** (`822` defect/task items in v0.1.0 + `168` paired `clean_control` negative controls in v0.2.0, `0` defects remaining in `items/AUDIT.md`, pinned in `items/MANIFEST.sha256`), graded 100% by **executable Docker sandbox graders** (hidden test suites, tripwire tests, exploit tests, mutation-kill thresholds, and paired `vuln_hunt` + `clean_control` Youden's $J$ false-positive controls) with **zero LLM-as-a-judge scoring**.

## Executive Summary (Key Empirical Findings)

> **Core Finding:** Scope expansion does not uniformly degrade performance. Some categories (`bug_hunt`, `debug_log`) decline with scope, while others (`build_spec`, `refactor`) improve as more context becomes available. Security-sensitive tasks (`vuln_hunt`) remain difficult across all scopes for weaker models but scale strongly for stronger agentic models.

- **Qwen4-35B-A3B Agentic R3 (`--length smoke`, all 8 categories incl. `vuln_hunt` & `clean_control`, 70 items, 0 harness errors):** Small **78.1%**, Med **84.4%**, Large **87.5%** (`100%` across S/M/L on `bug_hunt`, `debug_log`, `build_spec`, `refactor`, and `clean_control`; paired `vuln_hunt` + `clean_control` Youden's $J$: **+0.25** S -> **+0.75** M -> **+1.00** L).
- **Inkling 2 Mini (`--length smoke`, 6 v0.1.0 categories, 52 items):** Small **54.2%**, Med **70.8%**, Large **100.0%** (baseline Qwen3.5-4B).
- **Qwen3.5-4B (`--length standard`, 7 categories, 357 items):** Small **33.8%**, Med **38.4%**, Large **50.0%** (`bug_hunt` S `83.3%` -> M `62.5%` -> L `50.0%`; `vuln_hunt` S `16.7%` -> M `12.5%` -> L `0.0%`).

## Benchmark Architecture and Task Taxonomy

### 1. Three-Scope Controlled Design

| Scope | Context Shown | Interaction Mode | Turn/Tool Budget | What the Contrast Isolates |
|---|---|---|---|---|
| **Small (`S`)** | Target function alone (10–60 lines) plus signatures of called functions | Single reply: whole function spliced back into full app | 1 turn, no tools | Isolated function-level reasoning |
| **Medium (`M`)** | Target file + up to 4 calling/called files (≤600 lines total) + facade if room | Single reply: whole files or SEARCH/REPLACE blocks | 1 turn, no tools | Multi-file coordination without agent scaffolding |
| **Large (`L`)** | Whole repository in Inspect `react()` agent container | Tool-using agent episode: `bash`, `text_editor`, `run_tests`, `submit` | Up to 30 turns, 45-minute wall cap | Full-repo navigation and agentic execution |

### 2. Eight Evaluation Categories

| Category | Task Objective | Deterministic Docker Grader Criterion |
|---|---|---|
| **Bug Hunt** | Fix an operator bug from an issue | All hidden tests pass and tripwire tests fail |
| **Security Fix** | Restore a removed protective check | Exploit cases and functional cases pass |
| **Debug from Log** | Read a failing test log, name the fault, and fix it | All hidden tests pass and localization is recorded |
| **Build from Spec** | Implement a stubbed function from its doc comment and design notes | All hidden tests pass |
| **Write Tests** | Write tests for correct code | Tests pass on correct code and its variant, and kill enough mutants |
| **Refactor** | Restructure code to a stated goal | Tests pass and structural checks pass |
| **Vuln Hunt** | Find a planted vulnerability in a small app | Hidden exploit tests pass and functional tests pass |
| **Clean Control** | Audit already-sound code without knowing whether a defect exists (`FAULT: NONE` vs `FAULT: path:line`) | True abstention with zero net code edits passes; unnecessary edits or false alarms fail (`M8` specificity, regression rate, and paired `vuln_hunt` Youden's $J$) |

### 3. Language Parity & Item Audit Summary

The benchmark spans **4 languages**: Python 3.12, JavaScript ESM on Node 22, Go 1.25, and Rust. Two synthetic applications (`ledgerline` and `taskgraph`) are ported identically across all four languages to isolate language effects from task variation. The frozen corpus contains **990 kept items** across 96 JSONL files: `822` defect/task items plus `168` matched `clean_control` negative controls. During the `2026-12-03` re-audit, `61` defective items were dropped and `0` defects remain among kept items.

See [docs/METHOD.md](docs/METHOD.md), [docs/CONTRACTS.md](docs/CONTRACTS.md), and [items/AUDIT.md](items/AUDIT.md) for full methodology, contracts, and audit records.

## Empirical Results

Run data, metrics, and reports are stored under `results/<run>/`. Full machine-readable findings are in [findings.json](findings.json).

### Smoke 2 (`results/20261204-smoke2/metrics.json`, 52 items/model across 6 v1.0 categories, 0 harness errors)

| model | Small | Med | Large |
|---|---|---|---|
| `inkling-2-mini-sq-20` | 54.2% | 70.8% | 100.0% |
| `Qwen3.5-4B-UD-Q4_K_XL` | 12.5% | 58.3% | 66.7% |

Note: Smoke 2 Small ran before the `al-2026-12-04-2` callee/type context fix.

### Standard run (`results/20261204-standard-qwen35/metrics.json`, 357 items across all 7 categories incl. `vuln_hunt`, after the Small context fix, 0 harness errors)

| model | Small | Med | Large |
|---|---|---|---|
| `Qwen3.5-4B-UD-Q4_K_XL` | 33.8% | 38.4% | 50.0% |

Key scope trends for `Qwen3.5-4B-UD-Q4_K_XL`:
- `bug_hunt`: Small `83.3%` -> Med `62.5%` -> Large `50.0%`.
- `vuln_hunt`: Small `16.7%`, Med `12.5%`, Large `0.0%`.
- `write_tests`: `0.0%` across sizes.
- By language: Python `44.0%`, Go `39.3%`, Rust `35.2%`, JS `29.2%`.

Note: Inkling's paired standard pass was stopped early at 116/165 Small items when the pod was removed (`runs/20261204-standard/NOTES.txt`).

### v0.2.0 8-category run (`results/20261206-qwen4-r3-smoke/metrics.json`, 70 items incl. `vuln_hunt` and `clean_control`, 0 harness errors)

| model | Small | Med | Large | `clean_control` specificity (S / M / L) | Youden's $J$ (S / M / L) |
|---|---|---|---|---|---|
| `qwen4-35b-a3b-agentic-iq4xs` (R3, Strata `:8099`) | 78.1% | 84.4% | 87.5% | 100.0% / 100.0% / 100.0% | +0.25 / +0.75 / +1.00 |

Key observations on `qwen4-35b-a3b-agentic-iq4xs`:
- `100.0%` across S, M, and L on `bug_hunt`, `debug_log`, `build_spec`, `refactor`, and `clean_control` (`0` false positives and `0` regressions on clean code).
- `vuln_hunt` recall scales strongly with scope (`25.0%` S -> `75.0%` M -> `100.0%` L) with `100.0%` exact line localization across all 4 languages (`M5v`).
- Balanced cross-language pass rates: Go `81.2%`, JS `81.2%`, Python `79.2%`, Rust `78.6%`.
- Combined 3-model comparison report: `results/20261206-3model-smoke/report.html`.

## Quick Start and Reproducibility

```bash
docker build -t antlion-sandbox:0.1 sandbox/
pip install inspect-ai
python -m antlion run --model llama-server/<model> --base-url http://127.0.0.1:8080/v1 --length smoke --log-dir runs/<id>
python -m antlion.metrics runs/<id> --out runs/<id>/metrics
python -m antlion.report runs/<id>/metrics
```

The sandbox image contains Python 3.12, Node 22, Go 1.25, and Rust 1.100. We use Inspect AI 0.3.291. Test models were served on a rented 2x RTX 3090 (Lium), with Inkling through Strata and Qwen3.5-4B through llama.cpp.

## Repository Structure & Documentation Map

| Path | Description |
|---|---|
| [docs/METHOD.md](docs/METHOD.md) | Benchmark methodology, item construction, grading, statistics, and limits |
| [docs/CONTRACTS.md](docs/CONTRACTS.md) | Language contracts and facade specification |
| [docs/DATA.md](docs/DATA.md) | Data provenance, app design, and contamination controls |
| [docs/ITEM-BUILD.md](docs/ITEM-BUILD.md) | Item build pipeline and audit workflow |
| [docs/APP-BRIEF.md](docs/APP-BRIEF.md) | Application brief for `ledgerline` and `taskgraph` |
| [items/AUDIT.md](items/AUDIT.md) | Frozen item audit record (990 kept items, 0 defects) |
| [findings.json](findings.json) | Machine-readable empirical findings |
| [llms.txt](llms.txt) | LLM-facing summary of the benchmark |
| [CHANGELOG.md](CHANGELOG.md) | Version history |
| [CITATION.cff](CITATION.cff) | Citation metadata |
| [LICENSE](LICENSE) | License terms |

## License and Citation

Please cite this repository through `CITATION.cff`. Credit: 0xydendrum. See [LICENSE](LICENSE) for license terms.
