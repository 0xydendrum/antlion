# Changelog

## 0.2.0 (2026-12-06)
- Added `clean_control` (168 matched clean-code negative controls across S/M/L and py/js/go/rs, expanding corpus to 990 items across 96 JSONL files).
- Added `M8` false-positive calibration metrics (`specificity`, `fpr`, `regression_rate`, and paired `vuln_hunt` Youden's $J$) in `antlion/metrics.py` and `antlion/report.py`.
- Fixed `is_agent_submitted` in `antlion/workspace.py` and `antlion/grade.py` to recognize Inspect AI 0.3.291 `AgentSubmit(answer_only=True)` final assistant completions (`LEARNINGS.md` `al-2026-12-06-1`).
- Evaluated `qwen4-35b-a3b-agentic-iq4xs` (Round 3) across all 8 categories (`results/20261206-qwen4-r3-smoke/`, `results/20261206-3model-smoke/`).

## 0.1.0 (2026-12-06)
- Added 2 reference apps x 4 languages (Python, JavaScript, Go, Rust).
- Hardened Docker grader with trusted scripts and isolated sandbox.
- Built 7 categories / 822 audited items across Small, Med, and Large scopes.
- Ran Smoke 2 and Standard evaluations with 0 harness errors.
- Fixed R3 marathon issues in agent context and grading.