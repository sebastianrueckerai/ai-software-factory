"""Names that must become exported when internal/factoryd is cut by packages.tsv: the unexported names that
production code of another candidate package references. usage: exports.py <dir>"""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk = {r[0][:-3]: r[1] for r in rows('packages.tsv')}
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
decls = rows('decls.tsv')
alln = collections.Counter(); 
for f, _, o, n, k in decls:
    if infd(f) and not ist(f): alln[(k, n[:1].isupper())] += 1
need = collections.defaultdict(set); sites = collections.Counter(); tneed = collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in rows('refs.tsv'):
    if infd(fr) and infd(to) and not ist(to) and not name[:1].isupper():
        if not ist(fr) and pk[b(fr)] != pk[b(to)]:
            need[kind].add((owner, name)); sites[kind] += 1
        if ist(fr):
            tneed[kind].add((owner, name))
print('declared in production code of internal/factoryd, by kind (exported / unexported):')
for k in ('func', 'method', 'type', 'const', 'var', 'field'):
    print('  %-7s %5d / %5d' % (k, alln[(k, True)], alln[(k, False)]))
print('unexported names that production code of another candidate package references (they must be exported):')
for k in ('func', 'method', 'type', 'const', 'var', 'field'):
    print('  %-7s %5d names, %6d sites' % (k, len(need[k]), sites[k]))
print('  total %d names, %d sites' % (sum(len(v) for v in need.values()), sum(sites.values())))
print('unexported names that test files reference (decision 3 makes each one exported, reached another way, or its test rewritten): %d; by kind: %s' % (
    sum(len(v) for v in tneed.values()), {k: len(v) for k, v in tneed.items()}))
both = sum(len(need[k] & tneed[k]) for k in need)
print('   of them exported anyway by the cut: %d' % both)
