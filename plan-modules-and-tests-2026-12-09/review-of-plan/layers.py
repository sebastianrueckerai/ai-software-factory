"""Recounts the plan's 'up refs' against the plan's own layer table (section 3), not the greedy order of measure.py.
usage: layers.py <dir with refs.tsv, packages.tsv>
Counts distinct names (as measure.py) and reference sites."""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk = {r[0][:-3]: r[1] for r in rows('packages.tsv')}
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
LAYER = {}
for i, ps in enumerate(['misc', 'forge kube objects metrics store', 'projects routines chain freeze roll messenger upkeep intake agentdoc',
                        'session proofs gates planning ladder', 'workflow digest']):
    for p in ps.split():
        LAYER[p] = i
BEH = ('func', 'method', 'var')
names = collections.defaultdict(set); sites = collections.Counter()
for fr, encl, to, pkg, owner, name, kind in rows('refs.tsv'):
    if infd(fr) and infd(to) and not ist(fr) and not ist(to):
        a, c = pk[b(fr)], pk[b(to)]
        if a == c: continue
        rel = 'up' if LAYER[c] > LAYER[a] else 'same' if LAYER[c] == LAYER[a] else 'down'
        k = 'beh' if kind in BEH else 'data'
        names[(a, rel, k)].add((c, owner, name, kind)); sites[(a, rel, k)] += 1
print('package    layer | up: names(beh/data) sites(beh/data) | same layer: names(beh/data) sites(beh/data)')
tot = collections.Counter()
for p in sorted(LAYER, key=lambda p: (LAYER[p], p)):
    v = [len(names[(p, r, k)]) for r in ('up', 'same') for k in ('beh', 'data')] + [sites[(p, r, k)] for r in ('up', 'same') for k in ('beh', 'data')]
    print('%-10s %d | %4d/%4d  %5d/%5d | %4d/%4d  %5d/%5d' % (p, LAYER[p], v[0], v[1], v[4], v[5], v[2], v[3], v[6], v[7]))
    for i, x in enumerate(v): tot[i] += x
print('total        | %4d/%4d  %5d/%5d | %4d/%4d  %5d/%5d' % (tot[0], tot[1], tot[4], tot[5], tot[2], tot[3], tot[6], tot[7]))
# cycles between packages of one layer (pairs with behaviour refs both ways)
pair = collections.Counter()
for (a, rel, k), s in names.items():
    if k == 'beh':
        for c, *_ in s: pair[(a, c)] += 1
print('pairs of packages with behaviour references in both directions:')
for (a, c), n in sorted(pair.items()):
    if a < c and pair.get((c, a)):
        print('  %s <-> %s : %d / %d names' % (a, c, n, pair[(c, a)]))
