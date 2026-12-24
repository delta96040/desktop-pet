#!/bin/sh
# Runs all tests, in three groups side by side. Fails if any group fails.
cd "$(dirname "$0")/.." || exit 1
py=.venv/bin/python; out=$(mktemp -d)
$py -m pytest -q tests/test_importing.py -k "random_damage" >"$out/1" 2>&1 & a=$!
$py -m pytest -q tests/test_importing.py -k "not random_damage" >"$out/2" 2>&1 & b=$!
$py -m pytest -q --ignore tests/test_importing.py >"$out/3" 2>&1 & c=$!
bad=0; for p in $a $b $c; do wait $p || bad=1; done
if [ $bad = 1 ]; then tail -n 60 "$out"/1 "$out"/2 "$out"/3; else tail -qn 1 "$out"/1 "$out"/2 "$out"/3; fi
rm -r "$out"; exit $bad
