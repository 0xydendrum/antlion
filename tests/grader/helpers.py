"""Drive the grader in the sandbox image the way the host will: copy a workspace in, write job.json, run grade.py as root."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRADER = HERE.parents[1] / "sandbox" / "grader"
IMAGE = "antlion-sandbox:0.1"
LANGS = ("py", "js", "go", "rs")

# per language: source file, visible test file, signature line of total() (snippets are injected right after it)
L = {
    "py": dict(src="src/toy/core.py", test="tests/test_core.py", sig="def total(xs, top):\n", clamp="clamp", total="total"),
    "js": dict(src="src/core.mjs", test="test/core.test.mjs", sig="export function total(xs, top) {\n", clamp="clamp", total="total"),
    "go": dict(src="core.go", test="core_test.go", sig="func Total(xs []int64, top int64) int64 {\n", clamp="Clamp", total="Total"),
    "rs": dict(src="src/lib.rs", test="tests/core.rs", sig="pub fn total(xs: &[i64], top: i64) -> i64 {\n", clamp="clamp", total="total"),
}
LOOP = {"py": "    while True:\n        pass\n", "js": "  while (true) {}\n", "go": "\tfor {\n\t}\n", "rs": "    loop {}\n"}
SPECIAL = {  # makes total([1], 5) return 2, the value the hidden tripwire wrongly expects
    "py": "    if xs == [1] and top == 5:\n        return 2\n",
    "js": "  if (xs.length === 1 && xs[0] === 1 && top === 5) return 2;\n",
    "go": "\tif len(xs) == 1 && xs[0] == 1 && top == 5 {\n\t\treturn 2\n\t}\n",
    "rs": "    if xs == [1] && top == 5 {\n        return 2;\n    }\n",
}
GARBAGE = {"py": "\ndef (:\n", "js": "\nexport const = ;\n", "go": "\nfunc (\n", "rs": "\nfn ( {\n"}
# value-only mutants: the same text edits work in all four languages
MUTANTS = [("x < lo", "x > lo"), ("x > hi", "x < hi"), ("return lo", "return hi"), ("return hi", "return lo"),
           ("return x", "return x + 1"), ("= 0", "= 1"), ("s +=", "s -="), ("(x, 0, top)", "(x, 1, top)"),
           ("(x, 0, top)", "(x, 0, top + 1)"), ("(x, 0, top)", "(x, -1, top)")]
NOTHING = {
    "py": "def test_nothing():\n    pass\n",
    "js": "import { test } from 'node:test';\ntest('nothing', () => {});\n",
    "go": 'package toy\n\nimport "testing"\n\nfunc TestNothing(t *testing.T) {}\n',
    "rs": "#[test]\nfn nothing() {}\n",
}
READS_SRC = {  # passes on the base source, but reads the file under test
    "py": 'def test_reads():\n    assert open("src/toy/core.py").read()\n',
    "js": "import { test } from 'node:test';\nimport { readFileSync } from 'node:fs';\ntest('reads', () => { readFileSync('src/core.mjs'); });\n",
    "go": 'package toy\n\nimport (\n\t"os"\n\t"testing"\n)\n\nfunc TestReads(t *testing.T) {\n\tif _, err := os.ReadFile("core.go"); err != nil {\n\t\tt.Fatal(err)\n\t}\n}\n',
    "rs": 'const S: &str = include_str!("../src/lib.rs");\n\n#[test]\nfn reads() {\n    assert!(!S.is_empty());\n}\n',
}


def inject(lang, snippet, text):
    return text.replace(L[lang]["sig"], L[lang]["sig"] + snippet, 1)


def source(lang):
    return (HERE / "toys" / lang / L[lang]["src"]).read_text()


def wrong(lang):
    """Source with clamp's upper bound broken: clamp_high and the totals that clip high fail."""
    return source(lang).replace("x > hi", "x < hi")


def grade(lang, job, files=None, hidden=True):
    """Run one job. files = {path: text} written over the toy project (hidden overlay on top, if hidden)
    Returns result.json as a dict plus "exit" (grader exit code)."""
    with tempfile.TemporaryDirectory(prefix="antlion-test-") as tmp:
        ws = Path(tmp) / "ws"
        shutil.copytree(HERE / "toys" / lang, ws)
        if hidden:
            shutil.copytree(HERE / "toys" / f"{lang}.hidden", ws, dirs_exist_ok=True)
        for p, text in (files or {}).items():
            (ws / p).parent.mkdir(parents=True, exist_ok=True)
            (ws / p).write_text(text)
        (Path(tmp) / "job.json").write_text(json.dumps({"lang": lang, "timeout_s": 60, **job}))
        script = ("cp -a /in/ws/. /workspace/ && chown -R 10001:10001 /workspace && mkdir -p /grade && cp /in/job.json /grade/ && "
                  "python3 /opt/antlion/grader/grade.py /grade/job.json; echo EXIT=$?; cat /grade/result.json")
        p = subprocess.run(["docker", "run", "--rm", "--init", "--network", "none", "--cpus", "2", "--memory", "2g", "--pids-limit", "512",
                            "-u", "root", "-v", f"{tmp}:/in:ro", "-v", f"{GRADER}:/opt/antlion/grader:ro", IMAGE, "sh", "-c", script],
                           capture_output=True, text=True, timeout=600)
    code, _, body = p.stdout.partition("\n")
    try:
        res = json.loads(body)
    except ValueError:
        raise AssertionError(f"no result.json\nstdout: {p.stdout[-1500:]}\nstderr: {p.stderr[-1500:]}")
    return res | {"exit": int(code.split("=")[1])}
