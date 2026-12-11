#!/bin/sh
# afterprofile.sh OUT.cover: one cover profile of every test of the engine that stays on a
# branch: the old suites (internal/factoryd, internal/factoryd/pg) and each package whose tests
# import the engine from outside, which is where a fresh suite lives. Run it in the worktree.
# It leaves out internal/console: its tests stay as they are, so leaving them out can only
# name a block too many, never one too few.
set -e
pk=$(go list -f '{{.ImportPath}} {{join .XTestImports " "}} {{join .TestImports " "}}' ./internal/... |
    awk '/\/internal\/factoryd[" ]/ || /\/internal\/factoryd\/[^" ]*[ "]/ {print $1}' |
    grep -v -E '/(console|factoryd|factoryd/pg|kubetest|forgetest|objectstest|registrytest|schematest|facefixtures|hcloudtest|signoztest)$')
echo "$pk" | sed 's|.*/internal/||' | tr '\n' ' '
echo
go test -count=1 -p 4 -coverpkg=./internal/factoryd -coverprofile="$1" ./internal/factoryd/ ./internal/factoryd/pg/ $pk
