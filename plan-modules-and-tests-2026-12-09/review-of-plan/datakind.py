"""Splits the plan's 2,047 upward 'data' references (measure.py's own order and counting) by what the target is.
A 'service type' has methods that do I/O or reach code that cannot sit in a base package (Runner, taskRun, Forgejo, ...).
usage: datakind.py <dir>"""
import collections, csv, sys, re
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk = {r[0][:-3]: r[1] for r in rows('packages.tsv')}
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
order = 'misc objects kube metrics forge projects routines chain freeze roll messenger upkeep store intake proofs session agentdoc gates workflow planning ladder digest'.split()
pos = {p: i for i, p in enumerate(order)}
# service types: types with a method that uses an I/O import (from dg-decls)
IO = ('github.com/jackc', 'database/sql', 'net', 'net/http', 'os', 'os/exec', 'k8s.io', 'go.temporal.io', 'github.com/aws', 'github.com/minio', 'context')
svc = collections.Counter()
for i, f, kind, own, name, a, z, ext in rows('dg-decls.tsv'):
    if kind == 'method' and any(e == x or e.startswith(x + '/') for e in ext.split(',') for x in IO):
        svc[own] += 1
names = collections.defaultdict(set); sites = collections.Counter()
for fr, encl, to, pkg, owner, name, kind in rows('refs.tsv'):
    if infd(fr) and infd(to) and not ist(fr) and not ist(to) and kind in ('type', 'const', 'field'):
        a, c = pk[b(fr)], pk[b(to)]
        if pos[c] > pos[a]:
            t = owner if kind == 'field' else name
            cls = 'service type or its field' if (kind != 'const' and svc[t] >= 3) else 'plain ' + kind
            names[cls].add((a, c, owner, name)); sites[cls] += 1
            if cls.startswith('service'): names['svc:' + t].add((a, c, owner, name)); sites['svc:' + t] += 1
tot = sum(len(v) for k, v in names.items() if not k.startswith('svc:'))
print('upward data names (measure.py order): %d' % tot)
for k in sorted(k for k in names if not k.startswith('svc:')):
    print('  %-28s names %5d  sites %5d' % (k, len(names[k]), sites[k]))
print('  by service type:', sorted(((len(v), sites[k], k[4:]) for k, v in names.items() if k.startswith('svc:')), reverse=True)[:12])
