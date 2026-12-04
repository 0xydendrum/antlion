# antlion v1: plan (v1.1, 2026-12-03 2:00 AM EST, after review)

A coding evaluation kit that measures where a model's coding breaks as the job gets bigger. 6 categories x 3 sizes
(Small, Med, Large) x 4 languages (Python, JavaScript, Go, Rust), every item graded by running code, no LLM judge,
runs unattended. Uses: a public portfolio repo, and the internal coding benchmark for local models.
Loop profile #3 (Assay). Done = a full v1 ready to upload (local git repo that passed the release gate; not pushed).

## 0. What the review changed (draft 1 -> v1.1)
Reviewers: Sonnet xhigh (measurement validity), Sonnet xhigh (feasibility, with checks on this machine), Flash.
1. **Ladder design.** All items are cut from 2 apps. The same planted defect is shown at three scopes: the function
   alone (Small), 2-5 files (Med), the whole repo with tools (Large). Draft 1's separate Small seed corpus mixed
   code source with scope and favoured the Qwen family (Flash drafted it); it is dropped. The scope cliff now
   compares the same defect, and is reported as "scope + mode" (Med is one reply, Large is an agent).
2. **Statistics.** Cluster = defect site (a function + category), shared across languages and sizes; the app is a
   fixed effect. 12 defect sites per category. Large per-cell rates are not published (n too small), only pooled.
3. **Grader hardening** grows: tripwire tests (hidden tests that must fail; reported passing = forged), a per-language
   ban-list for editable files (exit/atexit/init/link_section/process/fs/child_process unless the gold file uses
   it), fresh workspace + wiped writable dirs per mutant run, a metamorphic variant of the correct code for Write
   Tests (defeats source-hash tests), value-only mutants (no crash/timeout mutants, so smoke tests kill nothing),
   workspace leak scan, item-set hash frozen before the first model run, raw outputs kept for re-grading.
4. **Security classes** narrowed to 7 that test the same way in all 4 languages: path traversal, argv injection,
   HTML escaping, CSV formula injection, missing authorization, unbounded input (limits stated in the spec), CR/LF
   injection. Each has >= 5 bypass variants in the hidden cases. Dropped: integer overflow, open redirect,
   prototype pollution. "Blocked" = the specified error response or the specified safe output.
5. **Reply formats:** Small = the whole function; Med = `FILE:` + whole file, or SEARCH/REPLACE blocks; new files under
   the source dirs are allowed. Pass rates are also reported conditional on a valid format and on a clean compile.
6. **Timeouts and limits:** agents are capped by turns (30) with a 45-min wall safety cap (hitting it =
   `harness_error`); no token cap under 1M (Inspect's token_limit counts cumulative input). Grader limit = 5x the
   gold time + 30 s, one infra retry. `SandboxTimeoutError` is caught; `fail_on_error=False`. llama-server's
   `exceed_context_size_error` (HTTP 400) is mapped to Inspect's `model_length` so a long agent run ends cleanly.
7. **Item checks added:** blind solvability probe (Haiku, then Sonnet) on Build from Spec and Bug Hunt; near-miss
   negatives (other mutants at the same site must fail); Refactor goals checked against a second valid refactor;
   gold runs repeated with shuffled order / random hash seeds.
8. **Feasibility cuts:** apps 1,200-1,600 lines each; Python reference + fixtures first (expected outputs come from
   running the reference), then the js/go/rs ports in parallel, Rust first. A trusted JSON module per language is
   part of each app and is never editable. Models are URLs + the existing serve scripts (no launcher). evalkit's
   report and stats are reused, not rebuilt. `--detach` = nohup.
9. **Runtime reality:** Inkling decodes ~23 tok/s with 90-170 tok/s prefill, so Large items cost ~10-25 min each.
   The release-gate run is `smoke`; `standard` keeps running after the gate; `full` is not an overnight run.
10. Tool calling on both target models tested at 2:30 AM with Flash stopped (the ladder design doesn't need it):
    a toy bug-fix agent episode (bash, text_editor, run_tests) went 3/3 on Qwen3.5-4B (llama.cpp, 9-12 tool calls) and
    3/3 on Inkling (3-5 tool calls, ~20 s each).
11. **Serving (user rule, 2026-12-03): Inkling runs through Strata** (SQ-20, 3060, :8095, model
    `inkling-2-mini-sq-20`, 32K context, ~24 tok/s); Qwen3.5-4B runs on llama.cpp on the P40 (:8094, 4 slots x 32K).
    Context overflow arrives as HTTP 400 from both servers (llama-server `exceed_context_size_error`; Strata
    `invalid_request_error` "request exceeds the context window"); both map to `model_length`, and Large agents
    use compaction so a 32K window holds a 30-turn run.

## 1. Decisions (user, 2026-12-03)
Sizes = task scope · 6 mixed categories · Python, JavaScript (ESM, `node:test`), Go, Rust · name **antlion**.
Mine: standalone repo on Inspect AI 0.3.291; fresh code written for the kit; zero third-party deps in task code.

## 2. What it measures
- **Scope cliff (headline):** pass rate on the same defects at S, M, L. Per model, primary hypotheses H1 (S -> L drop)
  and H2 (S -> M drop), pooled over categories and languages; cluster bootstrap by defect site.
- Skill profile across 6 categories; language effects (same app design in 4 languages).
- Prior work (ai-evals library ids, to check before citing): HumanEvalPack/HumanEvalFix, SWE-bench, SWE-smith,
  SmellBench, SWE-Bench ProMax, ConDefects; grader lessons from SWE-bench issues #538 #608 #660 #669, SplitBench,
  "Exploiting the most prominent AI agent benchmarks" (HN 47733217), reddit-1spufzz (scaffold effect).

## 3. Categories (one defect site, three scopes)
| Category | Start state (item patch) | Model must | Pass rule | Extra metric |
|---|---|---|---|---|
| Bug Hunt | operator bug; visible tests pass, hidden fail | fix from an issue built from one failing hidden case (request, got, expected) | all hidden tests pass, tripwires fail | - |
| Security Fix | protective check removed (anchored region) | find and restore protection, keep features | exploit + functional cases pass | class |
| Debug from Log | operator bug; a visible test fails | read the real test log, answer `FAULT: path:line`, fix | all hidden tests pass | localization: hunk line / same function, per language |
| Build from Spec | function body stubbed (doc comment kept) | implement from doc comment + DESIGN excerpt | all hidden tests pass | - |
| Write Tests | target's tests absent; code correct | write a test file at the given path | pass on correct code and its metamorphic variant, kill >= 8 of 10 value mutants | mutation score |
| Refactor | authored smell (duplication, nesting, magic numbers, long function) | restructure to the stated goal | all tests pass + structural checks pass | - |

Scopes: **S** = the target function (10-60 lines) + signatures of what it calls; reply = the function, spliced back
and graded in the full app. **M** = 2-5 files (the target's file + callers/callees); reply = files or SEARCH/REPLACE.
**L** = whole repo in the agent container (`bash`, `text_editor`, `run_tests` on visible tests, `submit`), 30 turns.
Write Tests at S targets one function, at M/L the target's module (mutants spread over it).

## 4. Code source
- `ledgerline` (ledger: CSV import/export, rules, rounding, budgets, reports, roles, HTML/CSV export) and
  `taskgraph` (scheduler: DAG, heap, cron parser, backoff, rate limiter, argv builder, state load/save, roles):
  brief in docs/APP-BRIEF.md. 1,200-1,600 lines each, 10-16 modules, every public function 10-60 lines with a
  spec-quality doc comment, all behaviour reachable through the JSON facade, deterministic, no floats.
- Fixtures: >= 160 JSON cases per app, >= 45% hidden, expected outputs produced by the Python reference, generated into
  native tests for all 4 languages (build/gen_tests.py, done). Suite strength: hidden cases must catch >= 90% of value
  mutants of each public function, or the app gets more cases.
- Anchors: security regions and defect sites carry end-of-line `@site:<id>` comments in every language; item build
  strips them (line numbers unchanged). Canary GUID in every file.

## 5. Counts and run lengths
12 defect sites per category (72), each realized in 4 languages. S and M: every site x language (288 + 288). L: 4
sites per category x 4 languages (96). Total 672 items. v1 minimum after audit: 8 sites per category at S/M, 2 at L.
| Length | Items | Use | Inkling est. | Qwen3.5-4B est. |
|---|---|---|---|---|
| `smoke` | 1 site/category: S 24 + M 24 + L 6 | release gate, every category/size | ~2-3 h | ~1 h |
| `standard` | 6 sites/category: S 144 + M 144 + L 24 | published numbers | ~10-14 h | ~4 h |
| `full` | all 672 | weekend run | ~30 h | ~10 h |
Estimates are replaced by pilot measurements. Sampling: each model's recommended settings, fixed seed, recorded.
The pilot runs `smoke` 3 times on Qwen3.5-4B to measure run-to-run noise.

## 6. Grading and hardening
Two containers per sample from `antlion-sandbox`: `default` (agent, Large only) and `grader` (untouched until
scoring). Both: no network, 2 CPUs, 2 GB, pids 512, no host mounts except the grader scripts read-only. Grade
workspace = start state + the model's editable files only + hidden overlay; the grader runs as root, runs tests as
uid 10001 with a limit, kills every uid-10001 process, then parses the report (pytest JUnit, node JUnit, `go test
-json`, nextest JUnit) by test ID and writes a root-only result file. Pass needs every expected ID passing and every
tripwire failing. Tamper scan, ban-list, tamper suite (`tests/test_tamper.py`, every language x category), and
`antlion audit` checks: gold passes (x3, shuffled), null fails, near-miss mutants fail, visible-test conditions per
category, exploit works on the start state, metamorphic variant passes, timings recorded. Then one Sonnet adversary
per category (wrong-but-accepted / right-but-rejected on 6 items) and the blind probes. No LLM grader anywhere.

## 7. Metrics (frozen before the first model run)
M1 pass rate per (category, size), languages pooled, Wilson + cluster bootstrap. M2 antlion score per size = mean of
the 6 category pass rates. M3 scope cliff S->M, S->L (H1, H2). M4 mutation score. M5 localization. M6 cost per solved
item (tokens, seconds, turns). M7 failure kinds (format, compile_error, test_fail, timeout, agent_limit, tamper,
harness_error = 0 required). Secondary continuous score: share of hidden cases passing. Model vs model: paired by
item, cluster bootstrap by site, Holm over {M2-S, M2-M, M2-L}.

## 8. Layout
`antlion/` (cli, catalog, tasks, agent, extract, grade, metrics; stats/report adapted from evalkit) · `sandbox/`
(Dockerfile done, compose files, `grader/` trusted scripts) · `apps/<app>/{DESIGN.md,fixtures,py,js,go,rs,*.hidden}` ·
`build/` (gen_tests done, mutate, items, audit) · `items/` (frozen JSONL + MANIFEST.sha256) · `tests/` · `docs/` ·
README, findings.json, llms.txt, CITATION.cff, LICENSE (MIT), LEARNINGS.md, lessons.jsonl, CHANGELOG.md.

## 9. Schedule (EST)
| When | Work | Who |
|---|---|---|
| 2:10-3:20 | W1: Python refs + DESIGN + fixtures (2 units); grader container side (1); host side: Inspect tasks, extract, scorer, agent, overflow fix (1) | Sonnet x4 (8 slots) |
| 2:15-3:00 | Tool-calling + overflow spike on Inkling (P40) and Qwen3.5-4B (3060) | Opus, background |
| 3:20-5:00 | W2: ports rs, go, js for both apps (6 units, Rust first) + item builder (mutate/classify/stub/vuln/mutants/logs/texts) | Sonnet |
| 5:00-6:15 | W3: items per category, refactor smells authored, audit per language as it lands | Sonnet x6, Haiku runs |
| 6:15-7:00 | Tamper suite, adversaries, blind probes, fixes; freeze item hash | Sonnet, Haiku |
| 7:00-10:00 | `smoke` on both models (gate), then `standard` continues | runner |
| 8:00-10:30 | Report, README from real numbers, METHOD/DATA, scrub, Fable gate, fixes, final commit | Sonnet docs, Haiku facts, Fable |
Cut order if behind: L sites 4 -> 2 per category, Refactor sites 12 -> 8, adversaries 6 -> 3 items, strength gate to
report-only. The 4 languages, 6 categories and 3 sizes are never cut. Claude cost estimate ~$60-100 at API prices.

## 10. Release gate (= ready to upload)
1. `pytest -q tests/` green (unit, mockllm end-to-end in all 4 languages, tamper suite, Docker smoke).
2. `antlion audit`: 0 defects; every (category, size, language) at or above the v1 minimum.
3. `smoke` run on Inkling 2 Mini and Qwen3.5-4B, `harness_error = 0`, report + metrics + run manifest saved.
4. Research-repo docs (TL;DR with real numbers, findings.json, llms.txt, DATA.md, CITATION.cff), scrub check clean,
   MIT, prior work cited, no "first" claims.
5. Fable gate passed, fixes committed, not pushed.

## 11. Open for the user (morning, not blocking)
Ceiling arm: Haiku 5.5 via the API on `standard` (~$2-4) to show the items are solvable by a stronger model; needs an
OK and an API key. GitHub push.

## 12. Not in v1
TypeScript and other languages, real open-source repos, LLM-judged qualities, multi-turn user simulation, a
leaderboard site, PyPI release, a model launcher, harness-vs-weights studies.

## 13. Status at pause (2026-12-03 ~9:40 PM EST, paused by the user after the audits)
Done:
- 2 apps x 4 languages, every tree passes build/check_port.py; ports fuzzed against the Python reference, 0 mismatches.
- Grader (54 tests), host side (113 tests), tamper suite on real items (16/16 attacks fail), metrics + HTML report.
- **654 audited items, all 6 categories x S/M/L x 4 languages** (items/AUDIT.md, MANIFEST.sha256): bug_hunt 112,
  build_spec 112, debug_log 112, security_fix 110, write_tests 112, refactor 96 (smells written by Qwen Flash).
- Smoke run 1 on Lium (runs/20261203-smoke): harness_error 0 on both models, but NOT publishable: most "format"
  failures were replies cut off by the servers' default reply cap, and Small prompts lacked type definitions. Both
  fixed (--max-tokens 16384 + token_limit failure kind; Small shows used types). LEARNINGS 8-9.
Next (in order):
1. Rent the 2x3090 pod (lium/pod.sh, ~8 min setup), run smoke 2 (gate), remove the pod if anything needs fixing.
2. `standard` on both models (~2-3 h on the pod), then remove the pod.
3. Final full audit (freeze), docs from the Flash drafts (docs/drafts/) + real numbers, scrub, Fable gate, commit.
Lium spend so far: $1.05 + $0.39.

## 14. Security arm v2: vuln_hunt (user, 2026-12-04: "a much stronger security arm for the next pass")
Why: security_fix deletes the whole check and the prompt names the function/feature, so the model only restores an
obvious gap (smoke 1: Qwen3.5-4B 3/4 at M, 1/1 at L). Real vulnerabilities are usually a check that exists but is
incomplete, found without a pointer.
- New category `vuln_hunt` on the same 19 security regions (ledgerline 9, taskgraph 10) x 4 languages: the check is
  present but flawed (incomplete denylist, decode order, off-by-one, partial match, wrong role, first-only), written by
  Qwen Flash locally and accepted only by the mechanical rule in docs/ITEM-BUILD.md (no model judges acceptance).
- Blind at every size (scope is the only hint), FAULT localization (M5v), graded by the existing exploit batteries
  (6-22 hidden attack cases per region) plus the full functional suite, so narrow patches still fail.
- Built locally: Flash writes, Dory labels flaw kinds (metadata). Inkling is a test subject, so it neither writes nor
  filters items (author bias). Lium runs only the tests. Test subjects stay Inkling 2 Mini + Qwen3.5-4B; Qwen3.8-27B is
  added on a pod only if the small ones score too low (user, 2026-12-04).
- Also fixed: `select()` picked only ledgerline sites for smoke/standard (LEARNINGS al-2026-12-04-1).
Order tonight: smoke 2 (gate, pod) -> remove pod -> Flash writes vuln_hunt (py, then js/go/rs) -> Dory labels ->
vuln_items + audit (staged, merged) -> standard on both models incl. vuln_hunt (new pod) -> remove pod.
Not in this pass: new security regions in the apps (would change every base tree and need a full re-audit), clean
"no vulnerability" controls for a false-positive rate, exploit-writing (security regression test) items.

### 14.1 Smoke 2 (2026-12-04, 12:30-1:32 AM EST, runs/20261204-smoke2, pod golden-eagle-23 ~$0.51)
Gate met: 52 items per model (6 categories x S/M/L x 4 languages, both apps), harness_error 0 on both. Inkling S 54% /
M 71% / L 100%; Qwen3.5-4B S 12.5% / M 58% / L 67%. Every failure kind read on real replies:
- S below M for both models was an item-context gap, fixed after the run (LEARNINGS al-2026-12-04-2): Small now lists
  the base function's callees (+1 level, with doc lines), Go/Rust methods and constants.
- token_limit: Qwen 13 (5 degenerate loops, 4 real reasoning cut at 16384 on debug_log days_from_civil), Inkling 7
  (counting an 80-char memo letter by letter). Standard: reply cap 32768 (Qwen's recommendation) with 64K Qwen slots;
  Inkling gets 32768 only if Strata's context is >= 64K (read from the pod), else 16384. All recorded in run.json.
- compile_error / test_fail otherwise model errors (copied line gutters, arity, wrong expected values in tests).
Smoke 2 S numbers predate the Small fix; the standard run's S block runs first and is checked before the rest counts.

### 14.2 vuln_hunt built (2026-12-04 night)
- 76 flawed checks (19 regions x 4 languages): py by Qwen3.8 Flash Next, the rest by **Qwen4-35B-A3B** (user: Qwen4 replaces
  Flash as builder if it scores >= 85% of Flash; Lium comparison: Flash 96/120, Qwen4 86/120 = 0.896, CI 0.81-0.98, Qwen4
  1.8x faster; eval-lab runs/20261204-builder-cmp). Two Qwen4 agents = llama.cpp `-np 2` on the 3060+P40 (~42 tok/s each);
  Qwen4 on Strata is still blocked (in-file MTP block, see model-inventory memory).
- Review caught a backdoor both models wrote independently (`user.startswith("b")`, bob passes the visible tests):
  vuln_flash.check now rejects authz flaws whose new literals name or prefix a fixture identity. 7 records in
  build/out/vuln/rejected/. Ports keep the same exploit counts across languages.
- Labels by Qwen4 (Dory was ~2 min a label next to Qwen4; 3/4 agreement on the 4 it did): denylist 26, decode_order 18,
  off_by_one 15, wrong_role 8, first_only 4, other 5.
- 168 items (S 76, M 76, L 16), audit 0 defects, merged (822 items). `standard` = 357 items per model incl. 52 vuln_hunt.
- Standard run started 10:52 AM on Lium calm-matrix-1d 2x3090 (runs/20261204-standard, lium/standard.sh).
