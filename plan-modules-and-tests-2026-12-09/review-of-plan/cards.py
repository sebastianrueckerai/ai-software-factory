"""How merged pull requests fall onto the candidate packages: for each of the last N merge commits on main (first
parent), the candidate packages of the internal/factoryd files it changed. usage: cards.py <checkout> <dir> [N]"""
import collections, csv, subprocess, sys, statistics
co, d = sys.argv[1], sys.argv[2].rstrip('/') + '/'
N = sys.argv[3] if len(sys.argv) > 3 else '400'
pk = {r[0]: r[1] for r in csv.reader(open(d + 'packages.tsv'), delimiter='\t')}
git = lambda *a: subprocess.run(('git', '-C', co) + a, capture_output=True, text=True, check=True).stdout
merges = git('log', '--first-parent', '--merges', '-n', N, '--format=%H %s', 'HEAD').strip().split('\n')
P = 'internal/factoryd/'
rowsn = []; filehits = collections.Counter(); pkghits = collections.Counter(); pairs = collections.Counter()
agent = 0
for line in merges:
    h, s = line.split(' ', 1)
    files = git('diff', '--name-only', h + '^1', h).split()
    fd = [f[len(P):] for f in files if f.startswith(P) and '/' not in f[len(P):] and f.endswith('.go')]
    if not fd: continue
    prod = {pk.get(f, '?') for f in fd if not f.endswith('_test.go')} - {'?', 'misc'}
    alls = {pk.get(f, '?') for f in fd} - {'?', '-', 'misc'}
    rowsn.append((len(prod), len(alls), len(files), 'factory/t-' in s))
    for f in fd: filehits[f] += 1
    for p in prod: pkghits[p] += 1
print('merges looked at: %d; of them change Go files of internal/factoryd: %d' % (len(merges), len(rowsn)))
for label, sel in (('all', lambda r: True), ("the factory's own cards", lambda r: r[3]), ('others', lambda r: not r[3])):
    rs = [r for r in rowsn if sel(r)]
    if not rs: continue
    c = collections.Counter(min(r[0], 6) for r in rs)
    print('%s: %d merges; candidate packages whose production code one merge changes: %s; median %s; one package or none: %d%%; four or more: %d%%' % (
        label, len(rs), ' '.join('%s:%d' % (('6+' if k == 6 else k), c[k]) for k in sorted(c)), statistics.median(r[0] for r in rs),
        100 * sum(r[0] <= 1 for r in rs) / len(rs), 100 * sum(r[0] >= 4 for r in rs) / len(rs)))
print('files changed by most merges:', [(n, f) for f, n in filehits.most_common(14)])
print('packages changed by most merges:', pkghits.most_common(22))
# co-change of package pairs over the merges that change two or more
sets = []
for line in merges:
    h, s = line.split(' ', 1)
    files = git('diff', '--name-only', h + '^1', h).split()
    prod = {pk.get(f[len(P):], '?') for f in files if f.startswith(P) and '/' not in f[len(P):] and f.endswith('.go') and not f.endswith('_test.go')} - {'?', 'misc'}
    if prod: sets.append(prod)
cnt = collections.Counter(); one = collections.Counter()
for s in sets:
    for p in s: one[p] += 1
    for a in s:
        for b_ in s:
            if a < b_: cnt[(a, b_)] += 1
jac = sorted(((n / (one[a] + one[b_] - n), n, a, b_) for (a, b_), n in cnt.items() if n >= 10), reverse=True)[:14]
print('package pairs that change together most (share of the merges that change either, count):', [('%s+%s' % (a, b_), '%d%%' % (100 * j), n) for j, n, a, b_ in jac])
eng = {'session', 'proofs', 'gates', 'planning', 'ladder', 'workflow'}
e = [s for s in sets if s & eng]
print('merges that change the run engine (session, proofs, gates, planning, ladder, workflow): %d; of them inside one of its six packages: %d; in two: %d; in three or more: %d' % (
    len(e), sum(len(s & eng) == 1 for s in e), sum(len(s & eng) == 2 for s in e), sum(len(s & eng) >= 3 for s in e)))
alone = collections.Counter()
for s in sets:
    if len(s) == 1: alone[next(iter(s))] += 1
print('share of its merges in which a package changes alone:', sorted(((round(100 * alone[p] / one[p]), p, one[p]) for p in one), reverse=True))
