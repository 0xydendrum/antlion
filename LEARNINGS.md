# Lessons (antlion)
Mistakes found and fixed: symptom, wrong assumption, evidence, root cause, fix, rule. One JSON record per entry in lessons.jsonl.

## Wave 1 took ~12 h of wall time instead of ~1 h (al-2026-12-03-1)
- **Symptom:** 4 Sonnet units launched at ~1:00 AM; first commits landed 10:12 AM - 12:48 PM; workflow finished 2:15 PM.
- **Wrong assumption:** That a formation run with 2 rounds of Haiku-run + Sonnet-adversarial checks would finish in about an hour, so the overnight schedule could chain waves without watching them.
- **Evidence:** git commit times on the 4 branches; worktree mtimes show activity at 4:33 AM then nothing until ~12 PM (kind: git log + file times)
- **Root cause:** Unknown for certain (a long stall, possibly a usage limit); nothing was watching the run, so the stall cost the night.
- **Fix:** Wave 2+ run with checks none for units that have an objective acceptance script (check_port.py), verified by the orchestrator.
- **Rule:** For unattended multi-wave builds, schedule a check-in on the workflow (progress + commit times) at least hourly; skip extra checker rounds when an acceptance script exists.
- **Verification:** wave 2 launched 3:05 PM with checks none; timing to be compared

## bad_json threshold for deep nesting depended on the Python version (al-2026-12-03-2)
- **Symptom:** A request nested 10,000 deep returned bad_request on Python 3.14 and bad_json on 3.12; depth 5,000 was accepted on 3.14.
- **Wrong assumption:** That 'over-deep nesting is bad_json' was a spec; it only meant 'whatever RecursionError does'.
- **Evidence:** wave 1 checker on taskgraph + a probe of both apps at depths 40/200/10000 in the image (kind: run)
- **Root cause:** canon.loads caught RecursionError instead of enforcing a stated limit, so the line moved with the interpreter and no port could match it.
- **Fix:** MAX_JSON_DEPTH = 64 counted outside strings, in both canon modules and both DESIGN.md files, plus 4 hidden cases per app.
- **Rule:** Every limit a port must match is a number written in DESIGN.md, never a runtime's default.
- **Verification:** check_port ALL OK on both apps after the change (depth 64 ok, 65 bad_json, brackets inside strings not counted)

## Workflow worktrees were committed into main as embedded repos (al-2026-12-03-3)
- **Symptom:** git add -A warned 'adding embedded git repository: .claude/worktrees/...'.
- **Wrong assumption:** That worktrees live outside the repo.
- **Evidence:** git commit output (kind: tool output)
- **Root cause:** formation.js creates worktrees under <repo>/.claude/worktrees, and .gitignore did not cover .claude/.
- **Fix:** git rm --cached the gitlinks, add .claude/ to .gitignore, amend the commit.
- **Rule:** Ignore .claude/ in any repo a workflow will use with worktrees, before the first git add -A.
- **Verification:** git show --stat HEAD listed only the 3 intended files

## Graders read test results from files the code under test could rewrite (al-2026-12-03-4)
- **Symptom:** A Python atexit hook rewrote pytest's junit file after the run; forged all-pass reports were possible in every language.
- **Wrong assumption:** That a random report path was enough, because the model never sees it.
- **Evidence:** grader checker attack in wave 1 (kind: adversarial test)
- **Root cause:** Model code runs in the same process and as the same user as the test runner, so any file the runner writes, the model code can write.
- **Fix:** Python results go over an HMAC-signed pipe; js/go/rs reports are read from stdout and matched by test ID + tripwires; ban-list extended (hmac, any os import, dunder escapes) after a second attack.
- **Rule:** Results must never pass through a file the code under test can write; assume in-process code can reach anything the runner can.
- **Verification:** tests/grader: 54 passed incl. forgery variants and the hmac/os-alias regression

## pkill -f killed the shell that ran it (al-2026-12-03-5)
- **Symptom:** Stopping Flash with pkill -f 'strata serve --config' returned exit 144 and printed nothing.
- **Wrong assumption:** That -f only matches the target process.
- **Evidence:** exit code 144 and the strata process still running afterwards (kind: tool output)
- **Root cause:** -f matches full command lines, including the bash -c command line that contained the pattern.
- **Fix:** Look up PIDs with pgrep, then kill them by PID.
- **Rule:** Never pkill -f a pattern that also appears in the calling command line; use pgrep + kill PID.
- **Verification:** Flash stopped by PID; GPUs freed

## A correct Med fix scored as a format failure (no FILE: line) (al-2026-12-03-6)
- **Symptom:** Inkling's Med reply named the bug and gave a correct SEARCH/REPLACE block, scored 'format'.
- **Wrong assumption:** That models label every edit block with FILE: <path> because the prompt asks for it.
- **Evidence:** e2e run on Inkling via Strata, sample e2e.bug_hunt.M (kind: real model reply)
- **Root cause:** parse_files only started a SEARCH block after a FILE: line, so unlabeled blocks were dropped.
- **Fix:** Unlabeled SEARCH/REPLACE blocks are applied to the one shown file whose text contains the SEARCH text exactly once; zero or several matches stay a format failure.
- **Rule:** Read a sample of real replies for every failure kind before trusting it; a format failure is a grader suspect until shown otherwise.
- **Verification:** tests/host/test_extract.py::test_unlabeled_search_replace_finds_its_file; 110 host tests pass

## Flash refactor smells all rejected: tripwire IDs never matched, struct job refused (al-2026-12-03-7)
- **Symptom:** Every Flash smell came back REJECT; the first item used 3 Flash rounds (~11 min) on a correct answer.
- **Wrong assumption:** That endswith(case id) finds a tripwire in a test ID, and that a suite+struct job may have empty expect_ids.
- **Evidence:** manual refactor_check run: the 18 failures were exactly the tripwires; grade.py raises on a suite job without expect_ids (kind: run)
- **Root cause:** pytest IDs end in ']' so the suffix never matched; and the grader's guard turned the struct run into an error with struct = [].
- **Fix:** Normalised suffix match (as check_port) incl. Go parents; struct runs pass the IDs that passed in the behaviour run.
- **Rule:** Before burning model rounds on a new check, run the check on one known-good and one known-bad input by hand.
- **Verification:** Both earlier Flash smells re-checked: ACCEPT
- **Also:** `pgrep -f '[x]yz'` still matches the calling shell when the same command line contains `xyz` elsewhere
  (exit 144 twice today): list PIDs in one command, kill them in another.

## Smoke 'format' failures were replies cut off while thinking (al-2026-12-03-8)
- **Symptom:** Smoke run 1: 8-9 format failures per model; the reply text was Strata's 'No answer: the model used all of the reply's token limit while thinking'.
- **Wrong assumption:** That the servers' default reply cap is large enough for thinking models, so no max_tokens was set.
- **Evidence:** runs/20261203-smoke eval logs: stop_reason max_tokens on the format failures (kind: real model replies)
- **Root cause:** antlion run passed no max_tokens; Strata's default cap is small; the scorer filed the empty reply as a format error.
- **Fix:** --max-tokens (default 16384) on every model call; a reply that ends at max_tokens is scored token_limit, not format.
- **Rule:** Set the reply cap explicitly for every model and record it in the run manifest; never let a server default decide.
- **Verification:** tests/host/test_grade.py::test_reply_cut_off_while_thinking_is_token_limit; smoke run 2

## Small items in typed languages asked the model to guess types (al-2026-12-03-9)
- **Symptom:** Smoke run 1: Small Rust replies used invented fields, error types and conversions (E0609, E0425, E0277).
- **Wrong assumption:** That a function plus its callees' signatures is enough context in every language.
- **Evidence:** compiler output in the smoke logs for build_spec/security_fix/bug_hunt S rs (kind: real model replies)
- **Root cause:** The Small prompt had no type definitions; Python hides this, Rust and Go do not.
- **Fix:** Small prompts add the declarations of the app's own types the function or its callee signatures name (<= 60 lines).
- **Rule:** Check that each scope gives a careful reader everything needed in every language, not just in Python.
- **Verification:** tests/host/test_prompts.py::test_small_prompt_includes_used_type_definitions; smoke run 2

## smoke and standard never ran taskgraph (al-2026-12-04-1)
- **Symptom:** select() for smoke (52 items) and standard (299) picked only ledgerline sites in every category.
- **Wrong assumption:** That taking the first N site ids in sorted order spreads the run over the code.
- **Evidence:** Counter of select(load_items(...)) by app before the fix: 100% ledgerline (kind: run)
- **Root cause:** Site ids start with the app name, so every `ledgerline.*` id sorts before any `taskgraph.*` id.
- **Fix:** select() interleaves sites by app (seed), sorted inside each app; the first app depends on the category.
- **Rule:** After writing any sampler, count what it picks along every axis the benchmark claims to cover.
- **Verification:** tests/host/test_items.py::test_select_alternates_apps; standard now 3+3 sites per category (S/M)

## Small hid what a deleted check or a stub needs, so S scored below M (al-2026-12-04-2)
- **Symptom:** Smoke 2: both models scored lower at S than at M (Qwen 12.5% vs 58%, Inkling 54% vs 71%); security_fix S
  failed in nearly every language while M passed 4/4; build_spec S failed to compile in go/js/rs.
- **Wrong assumption:** That "signatures of the functions it calls" covers what the fix needs.
- **Evidence:** security_fix.S.ledgerline.sec-authz-void.go: the gold is `Require(c.Ledger, c.User, "write")`, the prompt
  showed no Require, no role model; the reply invented roles admin/owner. build_spec.S.taskgraph.clock.from_parts.go:
  no callees (a stub calls nothing), TgError shown without its pointer-receiver Error(), MaxMinute unknown (kind: real model replies)
- **Root cause:** Callees came from the start-state function only; a stub or a deleted check calls nothing. Type
  context had no methods (Go/Rust) and no constants.
- **Fix:** Small also lists the callees of the base function (one level deeper for helpers only the base calls), each
  with its first doc lines; type context adds Go/Rust method signatures and named constants. Bodies never leave the base.
- **Rule:** When a size scores above a smaller one, read the smaller size's prompts before believing the numbers.
- **Verification:** tests/host/test_prompts.py::test_small_context_lists_what_the_original_function_needs; rendered
  S prompts for the failing items now show Require + Can (read, write, admin), DaysInMonth, *TgError, MaxMinute

## Stopping a run's driver killed the run it had started (al-2026-12-04-3)
- **Symptom:** Standard run: SIGSTOP on lium/standard.sh + SIGKILL on run_pair.sh (to keep the pod for a late Inkling) also
  ended the Qwen run; its L block was lost (S and M logs were complete).
- **Wrong assumption:** That a child process survives its parents being stopped or killed when it writes to a file.
- **Evidence:** ps after the kill: only the setsid'd tunnel was left; the background job reported completed (kind: run)
- **Root cause:** The Qwen run shared the background job's process group; when the job ended, the group went with it.
- **Fix:** run_pair.sh starts each model run with `antlion run --detach` (own session + <log-dir>/pid) and waits on the PIDs;
  the Inkling wait is INK_WAIT_MIN (default 180, was 90); standard.sh stops and removes the pod if setup never finished.
- **Rule:** Anything that must outlive the script or job that starts it runs in its own session from the start; never stop
  a driver to change its plan mid-run.
- **Verification:** lium/run_pair.sh (bash -n); the hand-started Inkling + Qwen-L runs use setsid and survived

## AgentSubmit(answer_only=True) strips the submit tool call, misclassifying submitted Large runs as agent_limit (al-2026-12-06-1)
- **Symptom:** `clean_control.L` and `write_tests.L` on Qwen4-35B-A3B Agentic R3 scored `agent_limit` even though the `.eval` log ended with `submit("FAULT: NONE")` (15 turns) and `submit("Added 22 pytest tests...")` (25 turns).
- **Wrong assumption:** That `react(..., submit=AgentSubmit(answer_only=True))` leaves a `ToolCall(function="submit")` inside `state.messages`.
- **Evidence:** `runs/20261206-qwen4-r3-smoke/*antlion-L*.eval` vs `runs/20261204-standard/qwen/*antlion-L*.eval`: every submitted episode ends with `messages[-1].role == "assistant"`, `tool_calls == None`, and `output.stop_reason == "tool_calls"`, whereas turn-limited episodes end with `messages[-1].role == "tool"` (kind: real model logs)
- **Root cause:** Inspect AI 0.3.291's `AgentSubmit(answer_only=True)` rewrites the `submit` tool call into a plain-text final assistant message; unit tests had mocked `ToolCall(function="submit")` directly, and passing `suite` items never consulted `submitted()`.
- **Fix:** `is_agent_submitted(messages, output)` in `antlion/workspace.py` checks both explicit `submit` tool calls and the `(last.role == "assistant", not last.tool_calls, output.stop_reason == "tool_calls")` signature; `clean_control.L` and `write_tests.L` re-graded from the kept `.eval` log.
- **Rule:** Test scorer predicates against real Inspect `.eval` message transcripts, not only hand-built `SimpleNamespace` mocks.
- **Verification:** `tests/host/test_grade.py::test_large_agentsubmit_answer_only_recognized` and `tests/host/test_clean_control.py::AgentSubmitTests`; 134 host tests pass
