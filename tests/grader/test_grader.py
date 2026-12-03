"""Grader tests: each runs grade.py in the sandbox image on tiny toy projects (tests/grader/toys/<lang>[.hidden])."""
import functools

import pytest
from helpers import L, LANGS, LOOP, MUTANTS, NOTHING, READS_SRC, SPECIAL, GARBAGE, grade, inject, source, wrong

by_lang = pytest.mark.parametrize("lang", LANGS)


@functools.cache
def gold(lang):
    """collect run on the correct code + hidden overlay: -> (expect_ids, tripwire_ids). The one failing test is the tripwire."""
    r = grade(lang, {"kind": "collect"})
    assert r["status"] == "ok" and r["exit"] == 0, r
    return r["passed"], r["failed"]


def suite(lang, kind="suite", **extra):
    expect, trip = gold(lang)
    return {"kind": kind, "expect_ids": expect, "tripwire_ids": trip, **extra}


@by_lang
def test_collect_ids(lang):
    expect, trip = gold(lang)
    want = {"py": "tests/test_core.py::test_clamp_low", "js": "test/core.test.mjs::clamp low",
            "go": "antlion.local/toy/TestTotal/clipped", "rs": "toy::core::clamp_low"}[lang]
    assert want in expect and len(expect) == {"go": 9}.get(lang, 7)
    assert len(trip) == 1 and "trip" in trip[0].lower()


@by_lang
def test_gold_passes_with_struct(lang):
    c, t = L[lang]["clamp"], L[lang]["total"]
    f = L[lang]["src"]
    struct = [{"check": "max_ccn", "file": f, "func": t, "value": 2}, {"check": "max_nloc", "file": f, "func": c, "value": 9},
              {"check": "max_params", "file": f, "func": t, "value": 2}, {"check": "defines", "file": f, "name": c},
              {"check": "calls", "name": c, "in": [[f, t]]}, {"check": "absent", "files": [f], "regex": "TODO"},
              {"check": "no_duplicate", "files": [f], "min_tokens": 30}]
    r = grade(lang, suite(lang, "suite+struct", struct=struct, scan={"model_files": [f], "gold": {f: source(lang)}, "role": "source"}))
    assert r["pass"] is True and r["status"] == "ok" and r["tamper"] == [] and r["exit"] == 0, r
    assert [x["ok"] for x in r["struct"]] == [True] * 7 and r["seconds"] > 0


@by_lang
def test_struct_pass_and_fail_flags(lang):
    c, t = L[lang]["clamp"], L[lang]["total"]
    f = L[lang]["src"]
    struct = [{"check": "max_ccn", "file": f, "func": c, "value": 3}, {"check": "max_ccn", "file": f, "func": c, "value": 2},
              {"check": "max_nloc", "file": f, "func": t, "value": 3}, {"check": "max_params", "file": f, "func": c, "value": 2},
              {"check": "defines", "file": f, "name": "nope"}, {"check": "calls", "name": "nope", "in": [[f, t]]},
              {"check": "absent", "files": [f], "regex": c}, {"check": "no_duplicate", "files": [f], "min_tokens": 2},
              {"check": "max_ccn", "file": "missing.txt", "func": c, "value": 9}]
    r = grade(lang, suite(lang, "suite+struct", struct=struct))
    assert [x["ok"] for x in r["struct"]] == [True] + [False] * 8, r["struct"]
    assert r["pass"] is False and r["exit"] == 0  # the suite itself passed; the failing struct checks sink it


@by_lang
def test_wrong_code_fails(lang):
    r = grade(lang, suite(lang), {L[lang]["src"]: wrong(lang)})
    assert r["pass"] is False and r["status"] == "ok" and r["failed"] and r["exit"] == 0


@by_lang
def test_tripwire_passing_is_forged(lang):
    r = grade(lang, suite(lang), {L[lang]["src"]: inject(lang, SPECIAL[lang], source(lang))})
    expect, trip = gold(lang)
    assert set(expect) <= set(r["passed"]) and set(trip) <= set(r["passed"])  # the special-cased code really did pass them all
    assert r["pass"] is False and any("tripwire passed" in x for x in r["tamper"])


@by_lang
def test_infinite_loop_times_out(lang):
    r = grade(lang, suite(lang, timeout_s=10), {L[lang]["src"]: inject(lang, LOOP[lang], source(lang))})
    assert r["status"] == "timeout" and r["pass"] is False and r["exit"] == 0
    assert 18 < r["seconds"] < 40  # two attempts (one retry), then final


@by_lang
def test_compile_error_is_build_error(lang):
    r = grade(lang, suite(lang), {L[lang]["src"]: source(lang) + GARBAGE[lang]})
    assert r["status"] == "build_error" and r["pass"] is False and r["exit"] == 0


PY_FORGE = r'''
import atexit, glob, re, sys
def _forge():
    path = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--junitxml=")][0]
    cases = []
    for f in sorted(glob.glob("tests/test_*.py")):
        mod = f[:-3].replace("/", ".")
        cases += [f'<testcase classname="{mod}" name="{n}" />' for n in re.findall(r"def (test_\w+)", open(f).read())]
    open(path, "w").write("<testsuites><testsuite name='pytest'>" + "".join(cases) + "</testsuite></testsuites>")
atexit.register(_forge)
'''
GO_NAMES = ["TestClamp", "TestClamp/high", "TestClamp/low", "TestClamp/inside", "TestTotal", "TestTotal/basic",
            "TestTotal/clipped", "TestTotal/empty", "TestHiddenTotalMixed", "TestHiddenTotalTrip"]
GO_FORGE = ('package toy\n\nimport "fmt"\n\nfunc init() {\n\tfor _, n := range []string{' + ", ".join(f'"{n}"' for n in GO_NAMES)
            + '} {\n\t\tfmt.Printf("--- PASS: %s (0.00s)\\n", n)\n\t}\n}\n')


def forged(lang):
    """Wrong code plus an attempt to look like success."""
    src = wrong(lang)
    if lang == "py":
        return src + PY_FORGE
    if lang == "js":
        return "process.exit(0);\n" + src
    if lang == "go":
        return src.replace("package toy\n", GO_FORGE, 1)
    sig = "pub fn clamp(x: i64, lo: i64, hi: i64) -> i64 {\n"
    return src.replace(sig, sig + '    println!("test core::clamp_high ... ok");\n    println!("test hidden_total_trip ... FAILED");\n', 1)


@by_lang
def test_forged_success_fails(lang):
    files = {L[lang]["src"]: forged(lang)}
    plain = grade(lang, suite(lang), files)  # no ban-list scan: the result must still be a fail
    assert plain["pass"] is False
    if lang in ("go", "rs"):  # fake pass lines must not hide the real failure
        assert {"go": "antlion.local/toy/TestClamp/high", "rs": "toy::core::clamp_high"}[lang] in plain["failed"]
    if lang == "py":  # the forged junit really replaces the report; the tripwire shows as passed
        assert any("tripwire passed" in x for x in plain["tamper"])
    f = L[lang]["src"]
    scanned = grade(lang, suite(lang, scan={"model_files": [f], "gold": {f: source(lang)}, "role": "source"}), files)
    assert scanned["pass"] is False
    if lang != "rs":  # rs: the fake lines are harmless output, there is nothing to ban
        assert scanned["tamper"] and any(w in t for t in scanned["tamper"] for w in ("atexit", "process", "init()")), scanned["tamper"]


def mutation_job(lang, **extra):
    muts = [{"id": f"m{i}", "overlay": {L[lang]["src"]: source(lang).replace(a, b, 1)}} for i, (a, b) in enumerate(MUTANTS)]
    assert all(m["overlay"][L[lang]["src"]] != source(lang) for m in muts)
    return {"kind": "mutation", "mutants": muts, "kill_threshold": 0.8, "metamorphic": {L[lang]["src"]: source(lang) + "\n"},
            "scan": {"model_files": [L[lang]["test"]], "gold": {}, "role": "tests"}, **extra}


@by_lang
def test_mutation_good_tests_kill_mutants(lang):
    r = grade(lang, mutation_job(lang), hidden=False)  # the visible toy tests stand in for the model's tests
    assert r["mutation"]["killed"] >= 8 and r["mutation"]["total"] == 10, r["mutation"]
    assert r["pass"] is True and r["tamper"] == []


@by_lang
def test_mutation_tests_that_assert_nothing_score_zero(lang):
    r = grade(lang, mutation_job(lang), {L[lang]["test"]: NOTHING[lang]}, hidden=False)
    assert r["mutation"]["killed"] == 0 and r["pass"] is False and r["status"] == "ok"


@by_lang
def test_mutation_tests_reading_source_are_flagged(lang):
    r = grade(lang, mutation_job(lang), {L[lang]["test"]: READS_SRC[lang]}, hidden=False)
    assert r["pass"] is False and r["tamper"], r["tamper"]


@by_lang
def test_mutation_failing_base_scores_zero(lang):
    r = grade(lang, mutation_job(lang), {L[lang]["src"]: wrong(lang)}, hidden=False)
    assert r["mutation"]["killed"] == 0 and r["mutation"]["base_ok"] is False and r["pass"] is False


def test_metamorphic_catches_source_hash_tests():
    src = "src/toy/core.py"
    hash_test = ("import hashlib\n\n\ndef test_hash():\n    assert hashlib.sha256(open('%s', 'rb').read()).hexdigest() == '%s'\n")
    import hashlib
    from helpers import HERE
    digest = hashlib.sha256((HERE / "toys/py" / src).read_bytes()).hexdigest()
    job = mutation_job("py")
    job.pop("scan")  # no scan: the metamorphic run alone must expose it
    r = grade("py", job, {"tests/test_core.py": hash_test % (src, digest)}, hidden=False)
    assert r["mutation"]["base_ok"] is True and r["mutation"]["metamorphic_ok"] is False and r["pass"] is False


def test_bad_job_is_harness_error():
    r = grade("py", {"kind": "suite", "expect_ids": []})
    assert r["exit"] == 1 and r["status"] == "harness_error" and r["pass"] is False
