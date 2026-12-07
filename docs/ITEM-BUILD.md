# Item Build Specification (Wave 2–3)

> **Scope:** Converts the 8 anchored app trees (2 apps × 4 languages) into frozen benchmark items per [CONTRACTS.md](CONTRACTS.md) C3, then audits every item before release. All grading runs inside `sandbox/grader/grade.py` (kinds `collect`, `suite`, `mutation`)—never on the host. Maximum parallelism: **4 grader containers** at once (CPU is shared with llama-server).

## B1. Site Extraction

For each `(app, lang)` pair, read anchors and extract two kinds of sites:

| Anchor pattern | Resolution |
|---|---|
| `@site:<fn-id>` | Function span via **lizard** (start/end line, name) |
| `@site:sec-<id>:begin` / `@site:sec-<id>:end` | Security region lines |

Languages are aligned by site id. A site missing in a language is reported. The `site` cluster id is `<app>.<fn-id>` or `<app>.sec-<id>`.

## B2. Operator Mutants (`build/mutate.py`)

Token-level, **one change per mutant**, only inside a function span. String literals and comments are masked per language.

**Operator set:**

- `<` ↔ `<=`, `>` ↔ `>=`, `==` ↔ `!=`
- `+` ↔ `-`, `and` ↔ `or` / `&&` ↔ `||`
- Drop a `not` / `!`
- Integer literal `n` → `n+1` and `n-1`
- Delete `+ 1` / `- 1`
- `True` ↔ `False` / `true` ↔ `false`
- `min` ↔ `max`

Mutants are generated in deterministic order plus a seeded shuffle; generation stops early per site once enough valid mutants are found.

**Classification** (one `collect` run on base + mutant, visible + hidden overlay):

| Class | Condition |
|---|---|
| invalid | Build error, timeout, or > 30% of hidden cases fail |
| **value mutant** | ≥ 1 failure and every failure is an assertion mismatch (not an exception/panic inside app code) |
| bug_hunt candidate | Value mutant, all visible tests pass |
| debug_log candidate | Value mutant, ≥ 1 visible test fails |

**Near-miss check (audit):** Other value mutants at the same site must also fail the hidden suite (they do by definition) and the gold must pass. A site where most mutants survive the hidden suite is reported as weak.

## B3. Item Categories (12 sites each, 6 per app; same site ids across the 4 languages where possible)

### bug_hunt
- **Start:** base + one bug_hunt mutant.
- **Prompt text:** An issue built from one failing hidden case: *"After <earlier requests, summarised>, sending <request> returns <got>, but it should return <expected>."* (exact JSON, no mention of code).
- **Key fault:** Mutated line.

### debug_log
- **Start:** base + one debug_log mutant.
- **Prompt text:** The real output of the failing visible test(s) from the grader (trimmed to 3,000 chars, workspace-relative paths).
- **Key fault:** Mutated line + function.

### build_spec
- **Start:** Base with the function body replaced by the language's stub:
  - py: `raise NotImplementedError` after the docstring
  - js: `throw new Error("not implemented")`
  - go: `panic("not implemented")`
  - rs: `unimplemented!()`
  
  Doc comment is kept. Valid if it builds and ≥ 1 hidden case fails.
- **Prompt text:** *"Implement `<fn>`"* + the function's DESIGN.md entry.

### security_fix
- **Start:** Base with the region's lines deleted (`begin..end`). Valid if it builds, all visible tests pass, and ≥ 1 hidden case fails.
- **Prompt text:**
  - S: *"A security review found a vulnerability in this function."*
  - M/L: *"A security review found a vulnerability in <feature>; fix it without changing behaviour for valid input."* (`<feature>` = the facade op family, never the class or the fix).

### vuln_hunt *(added 2026-12-04, the stronger security arm)*
- **Start:** Base with a security region's content replaced by a *flawed but plausible* check written by Qwen Flash (`build/vuln_flash.py`; js/go/rs reproduce the accepted py flaw).
- **Acceptance (mechanical):** No comments in the region, not the original, it builds, and the failing tests `F` satisfy:
  - `F` strictly inside `C` (`C` = failures with the region deleted, i.e. the security_fix start),
  - ≥ 1 hidden exploit in `F`,
  - ≥ 1/3 of `C`'s hidden exploits still blocked.
  
  Visible test files the flaw breaks are dropped (as security_fix).
- **Prompts (blind):**
  - S: *"...past a protective check in this function"*
  - M: *"...somewhere in these files"*
  - L: *"...somewhere in this repository"*
  
  The reply adds `FAULT: <path>:<line>` (localization, metric M5v).
- **Pass:** The full hidden suite (functional + exploit batteries) passes and tripwires fail.
- **Labels:** Dory labels the flaw kind (`build/vuln_label.py`, `key.flaw`, metadata only).
- **Items:** `build/vuln_items.py`, L = 2 sites per app accepted in all 4 languages.

### write_tests
- **Target:** The function (S) or its module (M/L).
- **Start:** Base with **every visible test file deleted** (else copying them would score).
- **Mutants:** 10 value mutants inside the target (S) or spread over the module's functions (M/L); fewer than 6 available = site not usable for write_tests.
- **Metamorphic variant:** Base with 3 comment lines inserted at the top of each target file and one blank line after each function.
- **Test file path:** py `tests/test_model.py`, js `test/model.test.mjs`, go `<pkg dir>/model_test.go`, rs `tests/model.rs`.

### refactor
- **Authored (Sonnet, per language):** A smell patch on base (inline a helper at its call sites, nest guard clauses, inline named constants as literals, merge two functions into one long one) + goal text + struct checks (C3).
- **Valid if:** The smelly start passes every test, fails ≥ 1 struct check, and base passes all struct checks. A second, different valid refactor must also pass (checked by the adversary).

### Scopes per item

| Scope | Definition |
|---|---|
| S | The site function (splice span) |
| M | `shown` = the target file + up to 4 files that call it or that it calls (by name search), ≤ 600 lines total, plus the facade file if room |
| L | Whole repo |

L items exist for 4 sites per category (2 per app), chosen first by the audit (sites that passed every check).

## B4. Audit (`python -m antlion.audit`)

For every item:

1. Gold (base's editable content) passes **3 times** with shuffled order / `PYTHONHASHSEED` random / `go test -shuffle=on`.
2. `expect_ids` = gold's passing IDs minus tripwires.
3. Tripwires fail.
4. Null (start unchanged) fails.
5. Category conditions from B3 hold.
6. `timeout_s` = max(30, 5 × slowest gold run).

**Write Tests:** Hidden reference tests (as the model file) score ≥ 0.8; an empty test file scores 0.

Writes `items/AUDIT.md` (one line per defect found) and `items/MANIFEST.sha256`. Items are dropped only for defects, never for difficulty.
