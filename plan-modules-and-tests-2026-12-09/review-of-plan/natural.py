"""Tests the claim that Runner 'splits along natural lines': the share of calls between Runner methods of two files
that cross the candidate packages, against the same share when the package labels are shuffled among the files.
Also the same for all cross-file references of production code. usage: natural.py <dir>"""
import collections, csv, random, statistics, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk = {r[0][:-3]: r[1] for r in rows('packages.tsv')}
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
decls, refs = rows('decls.tsv'), rows('refs.tsv')
rhome = {n: b(f) for f, _, o, n, k in decls if infd(f) and not ist(f) and k == 'method' and o == 'Runner'}
calls, callers = set(), collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and not ist(fr) and kind == 'method' and owner == 'Runner' and encl.startswith('Runner.'):
        a = encl.split('.', 1)[1]
        if a in rhome and name in rhome and rhome[a] != rhome[name]:
            calls.add((a, name)); callers[name].add(b(fr))
shared = {n for n, v in callers.items() if len(v) >= 6}
rest = [(rhome[a], rhome[c]) for a, c in calls if c not in shared]
def cross(pairs, lab): return sum(lab[x] != lab[y] for x, y in pairs) / len(pairs)
def shuffled(pairs, files, n=300):
    out = []
    labs = [pk[f] for f in files]
    for _ in range(n):
        random.shuffle(labs); lab = dict(zip(files, labs)); out.append(cross(pairs, lab))
    return statistics.mean(out), min(out)
random.seed(1)
files = sorted({f for p in rest for f in p})
m, lo = shuffled(rest, files)
print('calls between Runner methods of two files (shared helpers left out): %d; cross a candidate package: %d (%.0f%%); with shuffled labels: mean %.0f%%, lowest of 300 %.0f%%' % (
    len(rest), sum(pk[x] != pk[y] for x, y in rest), 100 * cross(rest, pk), 100 * m, 100 * lo))
E = collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and infd(to) and not ist(fr) and not ist(to) and kind in ('func', 'method', 'var'):
        E[(b(fr), b(to))].add((owner, name))
pairs = [(a, c) for (a, c), s in E.items() for _ in s]
files = sorted(f for f in pk if not f.endswith('_test'))
m, lo = shuffled(pairs, files, 100)
print('behaviour references between two production files (distinct names per file pair): %d; cross a candidate package: %.0f%%; with shuffled labels: mean %.0f%%, lowest of 100 %.0f%%' % (len(pairs), 100 * cross(pairs, pk), 100 * m, 100 * lo))
eng = {'session', 'proofs', 'gates', 'planning', 'ladder', 'workflow'}
ep = [(a, c) for a, c in pairs if pk[a] in eng and pk[c] in eng]
ef = sorted(f for f in files if pk[f] in eng)
m, lo = shuffled(ep, ef, 100)
print('the same inside the run engine (session, proofs, gates, planning, ladder, workflow): %d; cross: %.0f%%; shuffled: mean %.0f%%, lowest %.0f%%' % (len(ep), 100 * cross(ep, pk), 100 * m, 100 * lo))
