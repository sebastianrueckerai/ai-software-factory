"""What a test file of a candidate package needs that 'move unchanged except imports' cannot give.
usage: testcoupling.py <dir with refs.tsv same.tsv decls.tsv packages.tsv>"""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk = {r[0][:-3]: r[1] for r in rows('packages.tsv')}
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
refs = rows('refs.tsv')
tfiles = sorted(f for f in pk if f.endswith('_test'))
xhelp = collections.defaultdict(set)   # test file -> helpers from test files of another candidate package
anyhelp = collections.defaultdict(set)
priv_home = collections.defaultdict(set); priv_other = collections.defaultdict(set)
runner = collections.defaultdict(int); fake = set()
for fr, encl, to, pkg, owner, name, kind in refs:
    if not (infd(fr) and ist(fr) and infd(to)): continue
    a = b(fr)
    if ist(to):
        if a != b(to):
            anyhelp[a].add((b(to), owner, name))
            if pk.get(b(to)) != pk.get(a): xhelp[a].add((b(to), owner, name))
        if name in ('newFakeStore', 'fakeStore') or owner == 'fakeStore': fake.add(a)
    else:
        if kind in ('func', 'method', 'var', 'type', 'const') and not name[:1].isupper():
            (priv_home if pk[b(to)] == pk.get(a) else priv_other)[a].add((owner, name))
        if owner == 'Runner' and kind in ('method', 'field'): runner[a] += 1
        if name == 'Runner' and kind == 'type': runner[a] += 1
by = collections.defaultdict(list)
for t in tfiles: by[pk[t]].append(t)
print('package   testfiles | use helper of a test file in another package | use fakeStore | touch Runner | private names: home / other package')
T = collections.Counter()
for p in sorted(by):
    ts = by[p]
    v = (len(ts), sum(1 for t in ts if xhelp[t]), sum(1 for t in ts if t in fake), sum(1 for t in ts if runner[t]), sum(1 for t in ts if priv_home[t]), sum(1 for t in ts if priv_other[t]),
         sum(1 for t in ts if not xhelp[t] and t not in fake and not runner[t] and not priv_home[t] and not priv_other[t]))
    print('%-10s %4d | %4d | %4d | %4d | %4d / %4d | movable as is: %d' % ((p,) + v))
    for i, x in enumerate(v): T[i] += x
print('total      %4d | %4d | %4d | %4d | %4d / %4d | movable as is: %d' % tuple(T[i] for i in range(7)))
allh = set().union(*xhelp.values())
print('distinct helpers used across candidate packages:', len(allh))
c = collections.Counter()
for t, s in xhelp.items():
    for h in s: c[h] += 1
print('most used:', c.most_common(15))
allpriv = set().union(*priv_home.values(), *priv_other.values())
print('distinct private production names that test files use:', len(allpriv))
blocked = [t for t in tfiles if pk[t] != '-' and (xhelp[t] or t in fake or runner[t] or priv_other[t])]
homed = [t for t in tfiles if pk[t] != '-']
print('test files with a home package: %d; pull request 1 cannot move them with a diff of imports and qualifiers only: %d' % (len(homed), len(blocked)))
print('   reasons (a file can have several): helper from a test file of another package %d, private name of another package %d, Runner %d' % (
    sum(1 for t in homed if xhelp[t]), sum(1 for t in homed if priv_other[t]), sum(1 for t in homed if runner[t])))
loc = {r[0][:-3]: int(r[2]) for r in rows('packages.tsv')}
print('   test lines in those files: %d of %d' % (sum(loc[t] for t in blocked), sum(loc[t] for t in homed)))
L1 = {'kube', 'forge', 'objects', 'metrics'}
hard = [t for t in homed if t in fake or runner[t] or priv_other[t] or any(pk.get(h[0]) not in L1 for h in xhelp[t])]
print('   still blocked when every fake of kube, forge, objects and metrics is already importable: %d (%d test lines)' % (len(hard), sum(loc[t] for t in hard)))
