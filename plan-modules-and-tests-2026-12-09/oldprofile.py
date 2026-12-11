"""oldprofile.py OUT_DIR OLD.cover [MORE.cover ...]: writes OUT_DIR/old-all.cover, the sum of
the old profiles (the most runs a block has in any of them). OLD.cover and MORE.cover are
paths from the working directory. Run it where you keep the profiles, or name them in full.

The old tests of a part are in two packages, and each needs its own profile with
`-coverpkg=./internal/factoryd`, made at one commit:

    go test -count=1 -coverpkg=./internal/factoryd -coverprofile=OUT_DIR/old-main.cover ./internal/factoryd/
    go test -count=1 -coverpkg=./internal/factoryd -coverprofile=OUT_DIR/old-pg.cover ./internal/factoryd/pg/

`internal/factoryd/pg` runs statements that no other old test runs (1,658 on code main
`ff8a6168`). A comparison against `old-main.cover` alone cannot see what only they run.
"""
import collections, sys

out, profiles = sys.argv[1], sys.argv[2:]
ran = collections.defaultdict(int)
first = None
for path in profiles:
    for line in open(path):
        if line.startswith('mode:') or not line.strip():
            continue
        block, stmts, count = line.rsplit(' ', 2)
        ran[(block, int(stmts))] = max(ran[(block, int(stmts))], int(count))
with open(out + '/old-all.cover', 'w') as f:
    f.write('mode: set\n')
    for (block, stmts), count in sorted(ran.items()):
        f.write('%s %d %d\n' % (block, stmts, count))
print('old-all.cover: %d blocks, %d statements run' % (len(ran), sum(n for (b, n), c in ran.items() if c > 0)))
