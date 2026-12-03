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
