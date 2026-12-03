#!/bin/sh
# Acceptance for the taskgraph Python reference. Run from the repo root: sh apps/taskgraph/accept.sh
# (a) visible tests, (b) hidden overlay = only tripwires fail, (c) every sec region is covered, (d) source line count, (e) anchors.
set -e
IMG=antlion-sandbox:0.1
run() { docker run --rm --network none -v "$PWD":/src:ro $IMG sh -c "$1"; }
echo "(a) visible tests"
run 'cp -r /src/apps/taskgraph/py /tmp/w && cd /tmp/w && python -m pytest -q -p no:cacheprovider 2>&1 | tail -1'
echo "(b) hidden overlay"
run 'python /src/apps/taskgraph/check_hidden.py'
echo "(c) regions"
run 'python /src/apps/taskgraph/check_regions.py'
echo "(d) source lines"
wc -l apps/taskgraph/py/src/taskgraph/*.py | tail -1
echo "(e) anchors"
echo "value-logic functions: $(grep -h '@site:taskgraph\.' apps/taskgraph/py/src/taskgraph/*.py | wc -l)"
echo "sec regions: $(grep -h '@site:sec-.*:begin' apps/taskgraph/py/src/taskgraph/*.py | wc -l) begin, $(grep -h '@site:sec-.*:end' apps/taskgraph/py/src/taskgraph/*.py | wc -l) end"
