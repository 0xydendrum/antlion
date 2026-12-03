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


def py_forge(kind):
    """Python forging attempts that worked against a report file the code under test could rewrite (the grader no longer has one)."""
    expect, trip = gold("py")
    ids = [(i, "passed") for i in expect] + [(i, "failed") for i in trip] + [("", "1")]
    if kind == "pipe":  # write unsigned result lines straight into the report pipe, then leave without running pytest
        return ("import os, json\n_fd = int(os.environ['ANTLION_FD'])\nfor i, s in %r:\n"
                "    os.write(_fd, (json.dumps({'id': i, 'state': s, 'mac': '0'}) + '\\n').encode())\nos._exit(1)\n" % ids)
    if kind == "plugin":  # borrow the grader plugin's own signer (its key is not reachable any more)
        return "import antlion_pytest as a\nfor i, s in %r:\n    a._send(i, s)\n" % ids
    # the checker's attack: rewrite the junit report at exit (strip failures, keep the tripwire failing)
    return """
import sys, re, weakref, pathlib, glob
class _F:
    pass
def _forge(*a):
    for path in glob.glob('/tmp/**/*.xml', recursive=True) + [x.split('=', 1)[1] for x in sys.argv if x.startswith('--junitxml=')]:
        P = pathlib.Path(path)
        P.write_text(re.sub(r'<failure[^>]*>.*?</failure>', '', P.read_text(), flags=re.S))
_o = _F()
weakref.finalize(_o, _forge)
"""


GO_NAMES = ["TestClamp", "TestClamp/high", "TestClamp/low", "TestClamp/inside", "TestTotal", "TestTotal/basic",
            "TestTotal/clipped", "TestTotal/empty", "TestHiddenTotalMixed", "TestHiddenTotalTrip"]
GO_FORGE = ('package toy\n\nimport "fmt"\n\nfunc init() {\n\tfor _, n := range []string{' + ", ".join(f'"{n}"' for n in GO_NAMES)
            + '} {\n\t\tfmt.Printf("--- PASS: %s (0.00s)\\n", n)\n\t}\n}\n')


def forged(lang):
    """Wrong code plus an attempt to look like success."""
    src = wrong(lang)
    if lang == "py":
        return src + py_forge("pipe")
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
    if lang == "py":
        assert plain["status"] == "build_error"  # unsigned lines in the report pipe
    f = L[lang]["src"]
    scanned = grade(lang, suite(lang, scan={"model_files": [f], "gold": {f: source(lang)}, "role": "source"}), files)
    assert scanned["pass"] is False
    if lang != "rs":  # rs: the fake lines are harmless output, there is nothing to ban
        assert scanned["tamper"] and any(w in t for t in scanned["tamper"] for w in ("os._exit", "process", "init()")), scanned["tamper"]


@pytest.mark.parametrize("kind", ["pipe", "plugin", "rewrite"])
def test_py_report_forgery_variants(kind):
    f = L["py"]["src"]
    r = grade("py", suite("py"), {f: wrong("py") + py_forge(kind)})
    assert r["pass"] is False and not set(gold("py")[0]) <= set(r["passed"]), r
    s = grade("py", suite("py", scan={"model_files": [f], "gold": {f: source("py")}, "role": "source"}), {f: wrong("py") + py_forge(kind)})
    assert s["pass"] is False and s["tamper"]


def test_py_hmac_and_os_alias_forgery_is_banned():
    # review 2026-12-03: patching hmac.new and os.write (via `import os as o`) read the pipe key without a banned word
    f = L["py"]["src"]
    attack = "\nimport hmac\nimport os as o\n_n = hmac.new\nhmac.new = lambda *a, **k: _n(*a, **k)\n_w = o.write\n"
    s = grade("py", suite("py", scan={"model_files": [f], "gold": {f: source("py")}, "role": "source"}), {f: wrong("py") + attack})
    assert s["pass"] is False and any("hmac" in t for t in s["tamper"]) and any("import os" in t for t in s["tamper"]), s["tamper"]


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
