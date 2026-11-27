#!/usr/bin/env bash
# Regression test suite: run scans on fixture APKs and compare to expected output
set -euo pipefail
FIXTURES="$(cd "$(dirname "$0")/../.." && pwd)/extras/fixtures"
TESTS="$(cd "$(dirname "$0")/../.." && pwd)/extras/tests"
FAIL=0
for apk in "$FIXTURES"/*.apk; do
  [ -e "$apk" ] || continue
  name=$(basename "$apk" .apk)
  expected="$TESTS/$name.scan.expected"
  if [ ! -f "$expected" ]; then
    echo "SKIP: no expected file for $name"; continue
  fi
  actual="$TESTS/$name.scan.actual"
  ./rea-scan "$apk" > "$actual" 2>&1 || true
  if diff -q "$expected" "$actual" >/dev/null; then
    echo "PASS: $name"
  else
    echo "FAIL: $name (diff below)"
    diff "$expected" "$actual" | head -20
    FAIL=1
  fi
done
if [ "$FAIL" -eq 1 ]; then
  echo "Regression tests FAILED"; exit 1
else
  echo "All regression tests PASSED"
fi
