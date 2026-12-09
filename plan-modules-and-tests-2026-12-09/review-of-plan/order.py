"""Up refs per package under a given total order (the plan's phase order by default), distinct names as measure.py counts them, and sites.
usage: order.py <dir> [pkg ...]"""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk = {r[0][:-3]: r[1] for r in rows('packages.tsv')}
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
order = sys.argv[2:] or 'misc objects kube metrics forge store projects routines chain freeze roll messenger upkeep intake agentdoc proofs session gates planning ladder workflow digest'.split()
pos = {p: i for i, p in enumerate(order)}
BEH = ('func', 'method', 'var')
M = collections.defaultdict(set); S = collections.Counter()
for fr, encl, to, pkg, owner, name, kind in rows('refs.tsv'):
    if infd(fr) and infd(to) and not ist(fr) and not ist(to):
        a, c = pk[b(fr)], pk[b(to)]
        if pos[c] > pos[a]:
            M[a].add((owner, name, kind)) if False else M[a].add((c, owner, name, kind)); S[(a, kind in BEH)] += 1
tb = td = 0
for p in order:
    nb = len({x[1:] for x in M[p] if x[3] in BEH}); nd = len({x[1:] for x in M[p] if x[3] not in BEH})
    tb += nb; td += nd
    print('%-10s up names %4d  behaviour %4d data %4d | sites behaviour %4d data %4d' % (p, nb + nd, nb, nd, S[(p, True)], S[(p, False)]))
print('total up names %d, behaviour %d, data %d; sites behaviour %d, data %d' % (tb + td, tb, td, sum(v for (p, k), v in S.items() if k), sum(v for (p, k), v in S.items() if not k)))
