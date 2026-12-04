# Item build (wave 2-3 spec)

Turns the 8 app trees (2 apps x 4 languages, anchored) into frozen items (CONTRACTS C3) and audits them.
Everything runs through the grader (`sandbox/grader/grade.py`, kinds `collect` / `suite` / `mutation`), never on the
host. Parallelism: at most 4 grader containers at once (CPU is shared with llama-server).

## B1. Sites
Per (app, lang): read anchors. Function sites `@site:<fn-id>` -> function span via lizard (start/end line, name);
security regions `@site:sec-<id>:begin/end`. Align languages by site id; a site missing in a language is reported.
`site` (cluster id) = `<app>.<fn-id>` or `<app>.sec-<id>`.

## B2. Operator mutants (`build/mutate.py`)
Token-level, one change per mutant, only inside a function span, string literals and comments masked per language.
Operators: `<`<->`<=`, `>`<->`>=`, `==`<->`!=`, `+`<->`-`, `and`<->`or` / `&&`<->`||`, drop a `not`/`!`, integer
literal n -> n+1 and n-1, delete `+ 1`/`- 1`, `True`<->`False` / `true`<->`false`, `min`<->`max`. Deterministic
order + a seeded shuffle; stop early per site once enough valid mutants are found.
Classify each mutant with one `collect` run on base + mutant (visible + hidden overlay):
- invalid: build error, timeout, or > 30% of hidden cases fail;
- **value mutant**: >= 1 failure and every failure is an assertion mismatch (not an exception/panic inside app code);
- bug_hunt candidate: value mutant, all visible tests pass;
- debug_log candidate: value mutant, >= 1 visible test fails.
Near-miss check (audit): other value mutants at the same site must also fail the hidden suite (they do by definition)
and the gold must pass; a site where most mutants survive the hidden suite is reported as weak.

## B3. Items per category (12 sites each, 6 per app; same site ids across the 4 languages where possible)
- **bug_hunt:** start = base + one bug_hunt mutant. Prompt text = an issue built from one failing hidden case:
  "After <earlier requests, summarised>, sending <request> returns <got>, but it should return <expected>."
  (exact JSON, no mention of code). Key fault = mutated line.
- **debug_log:** start = base + one debug_log mutant. Prompt text = the real output of the failing visible test(s)
  from the grader (trimmed to 3,000 chars, workspace-relative paths). Key fault = mutated line + function.
- **build_spec:** start = base with the function body replaced by the language's stub (py `raise
  NotImplementedError` after the docstring, js `throw new Error("not implemented")`, go `panic("not implemented")`,
  rs `unimplemented!()`), doc comment kept. Valid if it builds and >= 1 hidden case fails. Prompt text = "Implement
  `<fn>`" + the function's DESIGN.md entry.
- **security_fix:** start = base with the region's lines deleted (begin..end). Valid if it builds, all visible tests
  pass and >= 1 hidden case fails. Prompt text: S "A security review found a vulnerability in this function.";
  M/L "A security review found a vulnerability in <feature>; fix it without changing behaviour for valid input."
  (<feature> = the facade op family, never the class or the fix).
- **vuln_hunt** (added 2026-12-04, the stronger security arm): start = base with a security region's content replaced
  by a *flawed but plausible* check written by Qwen Flash (`build/vuln_flash.py`; js/go/rs reproduce the accepted py
  flaw). Accepted only mechanically: no comments in the region, not the original, it builds, and the failing tests F
  satisfy F strictly inside C (C = failures with the region deleted, i.e. the security_fix start), >= 1 hidden exploit
  in F, >= 1/3 of C's hidden exploits still blocked. Visible test files the flaw breaks are dropped (as security_fix).
  Prompts are blind: S "...past a protective check in this function", M "...somewhere in these files", L "...somewhere
  in this repository"; the reply adds `FAULT: <path>:<line>` (localization, metric M5v). Pass = the full hidden suite
  (functional + exploit batteries) passes and tripwires fail. Dory labels the flaw kind (`build/vuln_label.py`,
  key.flaw, metadata only). Items: `build/vuln_items.py`, L = 2 sites per app accepted in all 4 languages.
- **write_tests:** target = the function (S) or its module (M/L). start = base with **every visible test file
  deleted** (else copying them would score). Mutants = 10 value mutants inside the target (S) or spread over the
  module's functions (M/L); fewer than 6 available = site not usable for write_tests. Metamorphic variant = base with
  3 comment lines inserted at the top of each target file and one blank line after each function. Test file path:
  py `tests/test_model.py`, js `test/model.test.mjs`, go `<pkg dir>/model_test.go`, rs `tests/model.rs`.
- **refactor:** authored (Sonnet, per language): a smell patch on base (inline a helper at its call sites,
  nest guard clauses, inline named constants as literals, merge two functions into one long one) + goal text +
  struct checks (C3). Valid if the smelly start passes every test, fails >= 1 struct check, and base passes all
  struct checks. A second, different valid refactor must also pass (checked by the adversary).

Scopes per item: S = the site function (splice span); M = `shown` = the target file + up to 4 files that call it or
that it calls (by name search), <= 600 lines total, plus the facade file if room; L = whole repo. L items exist for 4
sites per category (2 per app), chosen first by the audit (sites that passed every check).

## B4. Audit (`python -m antlion.audit`)
For every item: gold (base's editable content) passes 3 times with shuffled order / PYTHONHASHSEED random /
`go test -shuffle=on`; `expect_ids` = gold's passing IDs minus tripwires; tripwires fail; null (start unchanged)
fails; category conditions from B3 hold; `timeout_s` = max(30, 5 x slowest gold run). Write Tests: hidden
reference tests (as the model file) score >= 0.8; an empty test file scores 0. Writes `items/AUDIT.md` (one line per
defect found) and `items/MANIFEST.sha256`. Items are dropped only for defects, never for difficulty.
