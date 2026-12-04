Review of the draft:

- The TL;DR was acceptable, but it could be clearer that all five bullets are model-run placeholders with baseline and setup.
- The audit count needed a small caveat because Refactor Python items were audited separately in the attached audit file.
- The draft should explicitly say that grading is by running code and that there is no LLM judge.
- The size names should use Small, Med, and Large exactly.
- The limits should mention that Med and Large differ in both scope and mode, because that is a main methodological limit.
- The Results line should point to `results/<run>/` as requested, even though the example commands use `runs/<id>`.
- The wording should stay first person plural, professional, and avoid hype or first-claim language.
- The file map should remain short and include only the requested top-level directories.

# antlion
We publish antlion, a coding evaluation kit that measures model coding across scopes. We use it to ask where coding breaks as the job gets bigger.

## TL;DR
- {{RESULT_1}}: Inkling 2 Mini smoke Small pass rate, baseline Qwen3.5-4B, setup `--length smoke`.
- {{RESULT_2}}: Inkling 2 Mini smoke Med pass rate, baseline Qwen3.5-4B, setup `--length smoke`.
- {{RESULT_3}}: Inkling 2 Mini smoke Large pass rate, baseline Qwen3.5-4B, setup `--length smoke`.
- {{RESULT_4}}: Qwen3.5-4B smoke Small pass rate, baseline Inkling 2 Mini, setup `--length smoke`.
- {{RESULT_5}}: Qwen3.5-4B smoke Large pass rate, baseline Inkling 2 Mini, setup `--length smoke`.

## What is in it
We built antlion around 6 categories, 3 sizes, and 4 languages: Python, JavaScript, Go, and Rust. The design target is 672 items. The audit record kept 499 of 560 audited items and found no defects among kept items; a separate Refactor Python audit kept 28 of 28. Every item is graded by running code; we do not use an LLM judge.

| category | what the model does | how it is graded |
| --- | --- | --- |
| Bug Hunt | Fix an operator bug from an issue. | All hidden tests pass and tripwire tests fail. |
| Security Fix | Restore a removed protective check. | Exploit cases and functional cases pass. |
| Debug from Log | Read a failing test log, name the fault, and fix it. | All hidden tests pass and localization is recorded. |
| Build from Spec | Implement a stubbed function from its doc comment and design notes. | All hidden tests pass. |
| Write Tests | Write tests for correct code. | The tests pass on correct code and its variant, and kill enough mutants. |
| Refactor | Restructure code to a stated goal. | Tests pass and structural checks pass. |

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
{{RESULTS_TABLE}}
Run data, metrics, and reports are stored under `results/<run>/`.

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
- The apps are synthetic, and audit coverage is uneven, including Python-only Refactor items and low Rust security_fix counts.

## Citation
Please cite this repository through `CITATION.cff`. Credit: 0xydendrum.