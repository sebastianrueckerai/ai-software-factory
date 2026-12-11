"""Compares the statements two test suites run in a part's files.

    python3 suites.py OLD.cover NEW.cover FILE... [--production-changed]
    python3 suites.py OLD.cover NEW.cover --engine [--production-changed]

OLD.cover and NEW.cover are profiles of `go test -coverprofile`. FILE names the part's
files by path suffix, such as internal/factoryd/routines_store.go. Prints each statement
block of those files that the old suite ran and the new one did not, then the counts per
file. Exits 1 when such a block exists, 2 when a FILE is in neither profile.

Both profiles must show the same code. A block that is in one profile only means the
profiles were made at different commits, and the lines shifted: the tool exits 2 and names
them. A change that edits the files itself (dead code deleted in the same pull request)
passes --production-changed; the blocks it removes are then counted on their own.

--engine compares every file of internal/factoryd a profile holds. OLD is then the sum of
the two old suites at the base, and NEW one run of every test that stays after a deletion:
the kept old tests and each fresh suite. A block the tool lists is run by no test after
the merge.
"""
import collections
import sys


def profile(path):
    ran = {}
    for line in open(path):
        if line.startswith('mode:') or not line.strip():
            continue
        block, stmts, count = line.rsplit(' ', 2)
        key = (block, int(stmts))
        ran[key] = max(ran.get(key, 0), int(count))
    return ran


engine = '--engine' in sys.argv[1:]
args = [a for a in sys.argv[1:] if a not in ('--production-changed', '--engine')]
edited = '--production-changed' in sys.argv[1:]
old, new = profile(args[0]), profile(args[1])
if engine:
    rel = {path: path.split('/internal/factoryd/')[1] for path in
           {k[0].split(':')[0] for k in list(old) + list(new)} if '/internal/factoryd/' in path}
    rel = {path: name for path, name in rel.items() if not name.startswith('pg/')}
    mine = lambda block: rel.get(block.split(':')[0])
    files = sorted(rel.values())
else:
    files = args[2:]
    mine = lambda block: next((f for f in files if block.split(':')[0].endswith(f)), None)
if not files:
    sys.exit(__doc__)
of_part = lambda prof: {k for k in prof if mine(k[0])}
missing = [f for f in files if not any(mine(k[0]) == f for k in list(old) + list(new))]
if missing:
    print('a file is in neither profile: ' + ', '.join(missing), file=sys.stderr)
    sys.exit(2)
gone, added = of_part(old) - of_part(new), of_part(new) - of_part(old)
if (gone or added) and not edited:
    print('the two profiles do not show the same code: %d block(s) of these files are in %s only, %d in %s only. Make both at one commit, or pass --production-changed when this change edits the files.'
          % (len(gone), args[0], len(added), args[1]), file=sys.stderr)
    for key in sorted(gone)[:4]:
        print('  old only: %s' % key[0], file=sys.stderr)
    for key in sorted(added)[:4]:
        print('  new only: %s' % key[0], file=sys.stderr)
    sys.exit(2)
total = collections.defaultdict(lambda: [0, 0, 0, 0])
lost = []
for key in sorted(set(old) & set(new)):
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
if edited:
    print('the change removes %d blocks (%d statements, the old suite ran %d) and adds %d' % (len(gone), sum(k[1] for k in gone), sum(k[1] for k in gone if old[k]), len(added)))
sys.exit(1 if lost else 0)
