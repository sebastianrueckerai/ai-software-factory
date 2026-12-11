#!/bin/sh
# holecheck.sh OUT_DIR BASE_SHA: the proof that no block of the engine is run by no test
# after a deletion. Run it in the worktree of the branch, with FACTORYD_TEST_DATABASE_URL set.
# Writes into OUT_DIR: old-all.cover (both old suites at BASE_SHA, the branch's base) and
# after1.cover, after2.cover (the tests that stay on the branch, run twice, because the old
# tests do not reach every block in every run), and the comparisons after1.txt, after2.txt.
# It ends with one line per run. Each comparison must list no block.
set -e
out=$1; base=$2
plan=$(dirname "$(readlink -f "$0")")
mkdir -p "$out"
[ -d "$out/base" ] || git worktree add --detach "$out/base" "$base" >/dev/null 2>&1
( cd "$out/base"
  go test -count=1 -coverpkg=./internal/factoryd -coverprofile="$out/old-main.cover" ./internal/factoryd/
  go test -count=1 -coverpkg=./internal/factoryd -coverprofile="$out/old-pg.cover" ./internal/factoryd/pg/ )
python3 "$plan/oldprofile.py" "$out" "$out/old-main.cover" "$out/old-pg.cover"
for n in 1 2; do
  "$plan/afterprofile.sh" "$out/after$n.cover"
  python3 "$plan/suites.py" "$out/old-all.cover" "$out/after$n.cover" --engine > "$out/after$n.txt" || true
  echo "after$n: $(awk '/^total/ {print "the old suites ran " $3 " statements, the tests that stay run " $4 ", run by no test: " $5}' "$out/after$n.txt")"
done
