"""Stub grader for the end-to-end test: echoes a canned result and reports what it saw in log_tail."""
import json
import os
import sys

job = json.load(open(sys.argv[1]))
files = sorted(os.path.relpath(os.path.join(d, f), "/workspace") for d, _, fs in os.walk("/workspace") for f in fs)
text = open("/workspace/src/toy/mathx.py").read()
seen = {"files": files, "uid": os.stat("/workspace/src/toy/mathx.py").st_uid, "kind": job["kind"], "scan": job["scan"]}
ok = "UPPER_FIX" in text
json.dump({"status": "ok", "passed": ["tests/test_hidden.py::test_clamp_high"] if ok else [], "failed": [],
           "pass": ok, "tamper": [], "seconds": 0.1, "log_tail": json.dumps(seen)}, open("/grade/result.json", "w"))
