"""Compares the plan's "tested by" (Test functions that reach a symbol through test code) as the type checker
sees it (refs.tsv, same.tsv) with what internal/codemap can compute from its own references (codemap-refs.tsv).
Scope: functions and methods of internal/factoryd production code. usage: testedby.py <dir>"""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
decls = rows('decls.tsv')
prod = {(o + '.' + n if k == 'method' else n) for f, _, o, n, k in decls if infd(f) and not ist(f) and k in ('func', 'method')}
tests = {n for f, _, o, n, k in decls if infd(f) and ist(f) and k == 'func' and n.startswith('Test')}
exported = lambda s: s.split('.')[-1][:1].isupper()

def closure(edges_tt, edges_tp):
    out = collections.defaultdict(set)
    for t in tests:
        seen, todo = {t}, [t]
        while todo:
            x = todo.pop()
            for p in edges_tp.get(x, ()): out[p].add(t)
            for n in edges_tt.get(x, ()):
                if n not in seen: seen.add(n); todo.append(n)
    return out

tt, tp = collections.defaultdict(set), collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in rows('refs.tsv') + rows('same.tsv'):
    if infd(fr) and ist(fr) and infd(to) and kind in ('func', 'method'):
        q = owner + '.' + name if kind == 'method' else name
        (tt if ist(to) else tp)[encl].add(q)
truth = closure(tt, tp)

def cm(with_byname):
    tt, tp = collections.defaultdict(set), collections.defaultdict(set)
    for fp, fq, ftest, tp_, tq, ttest, kind, byname in rows('codemap-refs.tsv'):
        if infd(fp) and ftest == 'true' and infd(tp_) and kind in ('func', 'method') and (with_byname or byname == 'false'):
            (tt if ttest == 'true' else tp)[fq].add(tq)
    return closure(tt, tp)

def report(label, got):
    tp_pairs = sum(len(got[s] & truth[s]) for s in prod)
    got_pairs = sum(len(got[s]) for s in prod); true_pairs = sum(len(truth[s]) for s in prod)
    have = [s for s in prod if truth[s]]
    print('%s: symbols with an answer %d of %d that have one; pairs found %d of %d (recall %.0f%%), pairs wrong %d (precision %.0f%%)' % (
        label, sum(1 for s in have if got[s] & truth[s]), len(have), tp_pairs, true_pairs, 100 * tp_pairs / true_pairs, got_pairs - tp_pairs, 100 * tp_pairs / max(got_pairs, 1)))
    m = [s for s in have if not (got[s] & truth[s])]
    print('   missed entirely: %d, of them methods %d' % (len(m), sum('.' in s for s in m)))

print('production funcs and methods: %d; a test reaches (through test code) %d; exported among those %d; unexported %d' % (
    len(prod), sum(1 for s in prod if truth[s]), sum(1 for s in prod if truth[s] and exported(s)), sum(1 for s in prod if truth[s] and not exported(s))))
print('   reached by no test through test code: %d' % sum(1 for s in prod if not truth[s]))
sizes = sorted(len(truth[s]) for s in prod if truth[s])
print('   tests per reached symbol: median %d, p90 %d, max %d; symbols with over 50 tests: %d' % (sizes[len(sizes)//2], sizes[int(len(sizes)*.9)], sizes[-1], sum(x > 50 for x in sizes)))
report('codemap, exact references only', cm(False))
report('codemap, with by-name matches', cm(True))
acts = [s for s in prod if s.startswith('Runner.') and exported(s)]
g = cm(True)
print('exported Runner methods: %d; with tests by the type checker %d; with any test by codemap %d' % (len(acts), sum(1 for s in acts if truth[s]), sum(1 for s in acts if g[s] & truth[s])))
