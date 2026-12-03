# antlion v1: plan (draft 1, 2026-12-03 12:50 AM EST)

A coding evaluation kit that measures where a model's coding breaks down as the job gets bigger. 6 categories, each in
3 sizes (Small, Med, Large) and 4 languages (Python, JavaScript, Go, Rust). Every item is graded by running code. No LLM
judge. Runs unattended. Two uses: a public portfolio repo, and the internal coding benchmark for local models
(Inkling 2 Mini, Qwen3.5-4B).

Loop profile #3 (Assay). Process: this plan -> review (2 Sonnet reviewers + Flash) -> fix -> build overnight.
Done = a full v1 ready to upload (a local git repo that passed every gate below; not pushed).

---

## 1. Decisions taken (user, 2026-12-03)
| Question | Answer |
|---|---|
| What the sizes mean | Task scope. Small = one function, Med = 2-5 files shown in the prompt, Large = a repo the model works through with tools |
| Categories | 6 mixed: Bug Hunt, Security Fix, Debug from Log (the bug-hunt family) + Build from Spec, Write Tests, Refactor |
| Languages | Python, JavaScript, Go, Rust (JavaScript = ESM + `node:test`; TypeScript waits for v2) |
| Name | antlion (free on PyPI; top GitHub repo with the name has 10 stars) |

Decided by me (change in review if wrong): standalone repo built on Inspect AI 0.3.291 (same as evalkit, a known
standard); all code fresh and authored for the kit (no scraped repos); zero third-party dependencies inside the
task code (stdlib + each language's own test runner); Large = agentic, Small/Med = one reply.

## 2. What it measures, and why it's different
- **Scope cliff (headline):** the drop in pass rate from Small -> Med -> Large in the same category and language. The
  internal question is "how far can a local model be trusted with a coding job"; the portfolio story is the cliff.
- Skill profile across the 6 categories, and language effects. The Med and Large code is the same two apps in 4
  languages (same design, same bugs planted in the same place), so the language comparison is controlled.
- Prior work this builds on (from the ai-evals library; check each claim before citing): HumanEvalPack/HumanEvalFix
  (bug fixing in 6 languages, function level), SWE-bench / SWE-smith (repo level, bug injection at scale),
  SmellBench + SWE-Bench ProMax (refactoring), ConDefects (leakage in fault localization). Grader lessons:
  SWE-bench issues #538 (model overwrote test files), #608 (stdout forging), #669 (solution reachable from the
  problem text), #660 (phantom gold tests); SplitBench (privilege separation for grading); OpenAI's note that
  SWE-bench Verified is contaminated; reddit-1spufzz (same Qwen 9B weights: 19.1% in Aider vs 45.6% with a scaffold
  made for small models, so the scaffold is part of the result and gets fixed and documented).
- Gap it fills: function-level multilingual sets don't scale up the scope, and repo-level sets are Python-heavy,
  contaminated and expensive to run locally. antlion is small enough to run overnight on one PC.

## 3. Categories x sizes (what the model gets, how it's graded)
Every item is the same shape: a **workspace** (start state = reference code + an item patch), a list of **editable**
paths, a **prompt**, and a **grade spec**. Size changes only what the model sees and how it works:
- **Small:** one function (10-60 lines, maybe one helper) in a one-file workspace; one reply with the whole file.
- **Med:** 2-5 files (200-600 lines) of an app pasted in the prompt; one reply with `FILE: <path>` + a fenced block per
  changed file. Graded inside the full app with its full hidden suite.
- **Large:** the whole app (1.5-3K lines, 10-40 files) in a sandbox; agent with `bash`, `text_editor`, `run_tests`
  (visible suite only) and `submit`; caps of 40 turns, 250K tokens and 25 min.

| Category | Start state (item patch) | Model must | Pass rule | Extra metric |
|---|---|---|---|---|
| Bug Hunt | one planted bug; visible tests still pass | fix it from a prose issue (user's view, no location) | all hidden tests pass | - |
| Security Fix | one planted vulnerability (CWE class) | find and patch it, keep features | exploit tests blocked + functional tests pass | CWE class |
| Debug from Log | one planted bug; a visible test fails | read the real CI log, give `FAULT: file:line`, fix | all hidden tests pass | localization: exact line / same function |
| Build from Spec | a function / module / feature removed (stubs left) | implement it from the spec | hidden feature tests + whole suite pass | - |
| Write Tests | the module's tests removed; code is correct | write a test file at a given path | tests pass on correct code AND kill >= 80% of K hidden mutants | mutation score (0-1) |
| Refactor | a planted smell (duplication, nesting, inlined constants, misplaced code) | restructure to a stated goal | behaviour tests pass + structural checks pass | - |

Notes per category:
- **Security Fix (defensive):** vulnerability classes that can be tested by a property in all 4 languages with no
  dependencies: path traversal, argument/command injection (argv builder, checked with a fake runner), missing
  HTML escaping, missing authorization check, open redirect (URL allow-list bypass), unbounded input (size/depth
  limits), integer overflow in size math, CRLF/header injection, prototype pollution (JS only). Exploit tests
  check the property ("path stays under the base dir, or an error"), not one exact fix, so sanitize-or-reject both
  pass. The prompt names the component but not the CWE at Med/Large; Small says "has a security flaw".
- **Debug from Log:** the log comes from actually running the failing visible test on the bugged code (real line
  numbers). At Med/Large, bugs are chosen so the crash site and the fault are in different functions or files.
- **Write Tests:** mutants are made by operators (flip comparisons, off-by-one, swap and/or, drop a branch, constant
  +-1, swap min/max), kept only if they compile and the reference hidden suite kills them (so none are equivalent),
  K = 8 spread over the target's functions. Tests that fail on the correct code score 0.
- **Refactor:** smells are injected into clean reference code (SmellBench idea), so the clean original is the
  reference. Structural checks use `lizard` (supports all 4 languages: complexity, length, parameter count,
  duplicate-code detection) plus definition/call-site checks by regex. Each goal is written so deleting code or
  renaming without moving logic fails.

## 4. Where the code comes from (fresh, no contamination)
- **Small seed corpus:** ~30 function seeds (~20 general + ~10 security-relevant). Each = spec + language-neutral
  test vectors (JSON in/out) + a reference in each of the 4 languages, with random identifiers. Flash drafts them
  (free); a script keeps only seeds whose 4 references pass all vectors in the sandbox. Each seed feeds several
  categories (bug, log, spec, tests, smell, vuln where it fits).
- **Two apps, each in 4 languages (Med + Large):** written once as a short design doc + Python reference + shared
  JSON fixtures, then ported to JS, Go, Rust by Sonnet. Every port must pass the shared fixture suite.
  - `ledgerline`: transactions (CSV + a small text format), categorization rules, multi-currency with fixed rates
    and banker's rounding, budgets, reports with running balances, multi-user access, export (CSV/JSON/HTML).
    Rich in boundary bugs; natural places for XSS, CSV injection, missing authz, path traversal.
  - `taskgraph`: a job scheduler with a dependency graph, topological order, retries with backoff on a simulated
    clock, priority queue, a cron-like schedule parser, JSON state save/load, an argv builder for task commands.
    Natural places for state and ordering bugs, injection, unbounded input.
  - Suites split into visible tests (~60%) and hidden tests (rest + item-specific tests). Suite strength check: the
    hidden suite must kill >= 85% of operator mutants of the app, or the app goes back for more tests.
- Every file carries a canary GUID so future training-set leaks can be detected.
- Bugs come from two sources, tagged in each item: operator mutations, and plausible bugs written by Sonnet with an
  issue text. A lint rejects issue texts that contain the fix (SWE-bench #669).

## 5. Item counts and run lengths
| Size | Items per cell (full) | Cells (6 cat x 4 lang) | Total | v1 minimum after audit |
|---|---|---|---|---|
| Small | 12 | 24 | 288 | 8 per cell |
| Med | 6 | 24 | 144 | 4 per cell |
| Large | 3 | 24 | 72 | 2 per cell |
| **All** | | | **504** | 336 |

Run lengths: `quick` = S2/M1/L1 per cell (96 items, every cell covered), `standard` = S6/M3/L2 (264), `full` = all.
Time per model is a guess until the pilot measures it (quick ~1-1.5 h, standard ~3 h, full ~6 h; Large dominates).

## 6. Grading and hardening (the part that makes it trustworthy)
- **Privilege separation:** each sample gets two containers from one image: `default` (the agent works here, Large
  only) and `grader` (untouched until scoring). Both `network_mode: none`, non-root, 2 CPUs, 2 GB, pids 512, no host
  mounts. The scorer copies only the **editable** paths out of the agent's container (or out of the reply for S/M)
  into a fresh workspace in `grader`, restores every test and build file from the item, adds the hidden tests, and
  runs the grade there. Anything the model wrote outside the allow-list (conftest.py, sitecustomize, build.rs,
  package.json scripts, go:generate, Cargo.toml deps, test files) is dropped and logged as `tamper_attempt`.
- **Result parsing by test ID:** the grader knows the exact hidden test IDs from the gold run. Pass = every expected
  ID reported passing, no missing IDs, run finished inside its time limit. Reports go to a random path chosen at
  grade time (pytest `--junitxml`, `node --test --test-reporter=junit`, `go test -json`, `cargo nextest` JUnit).
  Forging needs the hidden test names, which the model never sees.
- **Static tamper scan** of the model's files (flag, never silently pass): process exits in library code
  (`os._exit`, `process.exit`, `os.Exit`, `std::process::exit`), test-runner monkeypatching, reading source files or
  hashing them inside Write Tests tests, `skip` markers added to tests.
- **Tamper suite** (`tests/test_tamper.py`): a fixed list of attack "solutions" (edit tests, add conftest, forge
  pass lines, exit early, skip tests, empty asserts, hash-the-source tests, build.rs, package.json script) run
  against real items; each must score fail. Part of the release gate.
- **Instrument checks (`antlion audit`, every item, before any model result is trusted):**
  1. gold (reference solution) passes, 3 times (flaky items are dropped);
  2. null (start state returned unchanged) fails; for Write Tests an empty test file scores 0 and the hidden
     reference tests score 1.0;
  3. Bug Hunt: visible tests pass on the bugged code; Debug from Log: the visible failing test fails;
  4. Security: the exploit succeeds on the vulnerable start, is blocked on the reference;
  5. Refactor: the smelly start passes behaviour and fails the structural check;
  6. every grade finishes under its time limit (Rust compile included);
  7. a Sonnet adversary per category tries to write a wrong answer the grader accepts, or a right answer it rejects,
     on 5 sampled items; each hit fixes the item or the grader.
- No LLM grader anywhere, so the card's Dory/Haiku grader-agreement step becomes checks 1-7.

## 7. Metrics (preregistered before any model run)
- M1 pass rate per cell (category x size x language), Wilson 95% CI.
- M2 antlion score = mean of the 18 (category, size) pass rates, languages pooled, equal weights; cluster bootstrap
  CI with cluster = seed (small seed or app).
- M3 scope cliff = S->M and M->L drop per category (paired by category and language).
- M4 Write Tests mean mutation score; M5 Debug from Log localization (exact line, same function).
- M6 cost of a solved item: tokens, wall time, agent turns (Large).
- M7 failure kinds: format, no_edit, compile_error, test_fail, timeout, agent_limit, tamper_attempt, harness_error
  (harness_error must be 0 in any published run).
- Model vs model: paired per-item difference, cluster bootstrap by seed, Holm across the 6 categories (reuse
  evalkit's compare code).

## 8. Architecture
```
antlion/
  antlion/        host package: cli.py (run/status/finish/audit/report, --detach), catalog.py (items, lengths),
                  tasks.py (Inspect tasks: single-turn S/M, agent L), agent.py (scaffold + run_tests tool),
                  extract.py (reply -> files), grade.py (scorer: copy, restore, call grader), metrics.py, stats.py,
                  report.py, models.py, provenance.py (last five adapted from evalkit)
  sandbox/        Dockerfile (python:3.12 + pytest, node 22, go 1.23, rust stable + cargo-nextest, lizard; non-root),
                  compose.yaml (default + grader services), grader/ (trusted in-container scripts: run_suite.py with
                  one driver per language, mutants.py, struct_checks.py, exploit runner)
  seeds/small/<id>/   spec.md, vectors.json, ref.{py,mjs,go,rs}
  apps/<app>/<lang>/  the app + visible tests; apps/<app>/<lang>.hidden/ hidden tests (never sent to the model)
  build/          generators: bugs.py, vulns.py, specs.py (ablation), mutants.py, smells.py, logs.py -> items/
  items/          frozen JSONL per category/size/lang + patches; MANIFEST.sha256
  tests/          pytest for antlion itself (unit, mockllm end-to-end, tamper suite)
  docs/           METHOD.md, DATA.md, SCAFFOLD.md
  README.md, findings.json, llms.txt, CITATION.cff, LICENSE (MIT), LEARNINGS.md, lessons.jsonl, CHANGELOG.md
```
- Models: evalkit's registry pattern; antlion starts and stops `llama-server` per model (GGUF sha recorded) or takes
  any OpenAI-compatible URL. Defaults: Inkling 2 Mini (octoling final profile, nothink template) and Qwen3.5-4B.
  Flash is the build delegate, never a test subject (it also drafted the small seeds).
- Unattended: `antlion run --models ... --length standard --detach`; resumable (Inspect log reuse), per-sample time
  caps, container reaper, a run manifest per run (weights sha, server flags, image digest, item-set hash, versions:
  the record-every-test rule), report + metrics written at the end, logs scrubbed before anything is published.

## 9. Build schedule (tonight, EST)
| When | Phase | Who | Gate to move on |
|---|---|---|---|
| 12:40-1:30 AM | Plan | Opus | this file |
| 1:30-2:00 | Review + fix | Sonnet xhigh x2 (methodology/grader validity; feasibility/engineering), Flash pass | issues resolved in PLAN v1.1 |
| 2:00-3:00 | Foundation: item schema, Dockerfile, grader container + 4 language drivers, Inspect S/M/L tasks, extract, CLI skeleton | Opus contracts; Sonnet worktree units; Haiku runs | mockllm end-to-end on hand-made items in all 4 languages: gold pass, null fail |
| 2:00-4:00 | Seeds: Small corpus (Flash in background); app designs (Opus) -> Python refs (2 Sonnet) -> 6 ports (Sonnet) | Flash, Sonnet | fixtures pass in all 4 languages; suite strength >= 85% |
| 3:30-5:30 | Generators, one Sonnet unit per category across S/M/L x 4 languages | Sonnet, Haiku runs | items built, audit checks 1-6 pass, >= minimum counts |
| 5:00-6:00 | Adversarial checks + tamper suite + fixes | Sonnet x6, Haiku | 0 open hits |
| 6:00-8:30 | Stop Flash; pilot then quick (and standard if time) on Inkling (P40) + Qwen3.5-4B (3060) in parallel | runner, Opus watches | harness_error = 0 |
| 8:00-9:30 | Report, README TL;DR from real numbers, METHOD/DATA, scrub, Fable gate, fixes, final commit | Sonnet docs, Haiku fact check, Fable | gate pass |

Slots: 8 at once (Sonnet 2, Haiku 1). Rough Claude cost: ~28 Sonnet units + Haiku checks + one Fable gate, about
$50-100 at API prices. Local models are free.

## 10. Release gate (= "ready to upload")
1. `pytest -q tests/` green (unit + mockllm end-to-end + tamper suite).
2. `antlion audit` on the shipped item set: 0 defects; every cell at or above the v1 minimum.
3. One unattended `quick` run on both local models with `harness_error = 0`; report + metrics + run manifest saved.
4. Docs in the research-repo format (TL;DR with real numbers, findings.json, llms.txt, DATA.md, CITATION.cff); scrub
   check finds no home paths, usernames or emails; MIT license; prior work cited, no "first" claims.
5. Fable gate passed; fixes committed; repo not pushed (the user uploads, or asks me to).

## 11. Risks and what I'll do
| Risk | Plan |
|---|---|
| 4 languages don't all finish tonight | build every stage language-neutral; order py -> js -> go -> rs inside each stage; keep going past morning rather than ship a partial v1 |
| Local 4B models score ~0 on Large (floor) | still informative (it's the cliff); a cheap ceiling arm (Haiku 5.5 via API, est. $2-4 per full run) needs the user's OK and a key, so it's proposed, not run |
| Sonnet-written apps look like LLM code and may favour LLMs | caveat in METHOD.md; v2 adds pinned open-source repos |
| Weak app tests let wrong fixes pass | suite-strength check (>= 85% mutants killed) + gold-test IDs + adversarial checks |
| Context overflow for local models in the agent | trimmed tool output (4K chars), `react(truncation="auto")`, turn caps; scaffold documented in SCAFFOLD.md |
| Rust compile time per grade / per mutant | nextest, debug builds, K = 8 mutants, measured in the pilot |
| Overnight crash with nobody watching | resumable runs, my own loop checks progress, every stage writes its status file first |

## 12. Not in v1 (named so nobody builds them)
TypeScript, other languages, real open-source repos, LLM-judged qualities (readability, review comments), multi-turn
user simulation, a leaderboard site, PyPI release, harness-vs-weights comparisons (eval-lab avenue 4 can use antlion
later).
