"""Compares the statements two test suites run in a part's files.

    python3 suites.py OLD.cover NEW.cover FILE...

OLD.cover and NEW.cover are profiles of `go test -coverprofile`, each from
the same commit. FILE names the part's files by path suffix, such as
internal/factoryd/routines_store.go. Prints each statement block of those
files that the old suite ran and the new one did not, then the counts per
file. Exits 1 when such a block exists, 2 when a FILE is in neither profile.
"""
import collections
import sys


def profile(path):
    ran = collections.defaultdict(int)
    for line in open(path):
        if line.startswith('mode:') or not line.strip():
            continue
        block, stmts, count = line.rsplit(' ', 2)
        key = (block, int(stmts))
        ran[key] = max(ran[key], int(count))
    return ran


old, new, files = profile(sys.argv[1]), profile(sys.argv[2]), sys.argv[3:]
if not files:
    sys.exit(__doc__)
mine = lambda block: next((f for f in files if block.split(':')[0].endswith(f)), None)
missing = [f for f in files if not any(k[0].split(':')[0].endswith(f) for k in list(old) + list(new))]
if missing:
    print('in neither profile: ' + ', '.join(missing), file=sys.stderr)
    sys.exit(2)
total = collections.defaultdict(lambda: [0, 0, 0, 0])
lost = []
for key in sorted(set(old) | set(new), key=lambda k: (k[0].split(':')[0], int(k[0].split(':')[1].split('.')[0]))):
    f = mine(key[0])
    if not f:
        continue
    t = total[f]
    t[0] += key[1]
    t[1] += key[1] if old.get(key) else 0
    t[2] += key[1] if new.get(key) else 0
    if old.get(key) and not new.get(key):
        t[3] += key[1]
        lost.append('%s (%d statements)' % (key[0], key[1]))
for line in lost:
    print('only the old suite runs', line)
print('file\tstatements\told ran\tnew ran\tonly old')
for f in files:
    print('%s\t%d\t%d\t%d\t%d' % (f, *total[f]))
print('total\t%d\t%d\t%d\t%d' % tuple(sum(t[i] for t in total.values()) for i in range(4)))
sys.exit(1 if lost else 0)
