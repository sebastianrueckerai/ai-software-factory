"""Upward references (distinct names per package, as measure.py counts) for the plan's cut in its phase order and for
a coarser cut. usage: altcut.py <dir>"""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk0 = {r[0][:-3]: r[1] for r in rows('packages.tsv')}
loc = {r[0][:-3]: int(r[2]) for r in rows('packages.tsv')}
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
refs = [r for r in rows('refs.tsv') if infd(r[0]) and infd(r[2]) and not ist(r[0]) and not ist(r[2])]
BEH = ('func', 'method', 'var')
def run(label, merge, order):
    pk = {f: merge.get(p, p) for f, p in pk0.items()}
    pos = {p: i for i, p in enumerate(order)}
    M = collections.defaultdict(set); X = collections.defaultdict(set)
    for fr, encl, to, pkg, owner, name, kind in refs:
        a, c = pk[b(fr)], pk[b(to)]
        if a != c:
            X[a].add((c, owner, name, kind))
            if pos[c] > pos[a]: M[a].add((c, owner, name, kind))
    up = sum(len(v) for v in M.values()); ub = sum(1 for v in M.values() for x in v if x[3] in BEH)
    cross = sum(len(v) for v in X.values())
    size = collections.Counter()
    for f, p in pk.items():
        if not f.endswith('_test'): size[p] += loc[f]
    print('%s: %d packages, largest %s; references between packages %d; upward %d, of them behaviour %d' % (label, len(order), size.most_common(2), cross, up, ub))
base = 'misc objects kube metrics forge store projects routines chain freeze roll messenger upkeep intake agentdoc proofs session gates planning ladder workflow digest'.split()
run("the plan's cut, phase order", {}, base)
eng = {p: 'engine' for p in 'proofs session gates planning ladder workflow'.split()}
run('run engine as one package', eng, 'misc objects kube metrics forge store projects routines chain freeze roll messenger upkeep intake agentdoc engine digest'.split())
eng2 = dict(eng); eng2['digest'] = 'engine'
run('run engine and digest as one', eng2, 'misc objects kube metrics forge store projects routines chain freeze roll messenger upkeep intake agentdoc engine'.split())
eng3 = {p: 'engine' for p in 'proofs gates planning ladder workflow digest'.split()}
run('session apart, the rest of the engine and digest as one', eng3, 'misc objects kube metrics forge store projects routines chain freeze roll messenger upkeep intake agentdoc session engine'.split())
