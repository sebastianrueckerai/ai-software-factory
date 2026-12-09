#!/usr/bin/env bash
# For each first-parent commit on main since $1 (a merge = one card or one batch),
# list the files it changed against its first parent. Output: out/churn.tsv (sha<TAB>file).
set -euo pipefail
cd /tmp/claude-1000/arch-review/code
since=${1:-2026-11-09}
git log --first-parent --since="$since" --format='%H' | while read -r sha; do
  git diff --name-only "$sha^1" "$sha" 2>/dev/null | sed "s/^/$sha\t/"
done > /tmp/claude-1000/arch-review/out/churn.tsv
