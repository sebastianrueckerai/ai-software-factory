"""Tests that reach one production symbol through test code: type checker vs codemap. usage: onesym.py <dir> <Owner.Name>..."""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
P = 'internal/factoryd/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
tests = {n for f, _, o, n, k in rows('decls.tsv') if infd(f) and ist(f) and k == 'func' and n.startswith('Test')}
def clo(tt, tp, sym):
    out = set()
    for t in tests:
        seen, todo = {t}, [t]
        while todo:
            x = todo.pop()
            if sym in tp.get(x, ()): out.add(t); break
            for n in tt.get(x, ()):
                if n not in seen: seen.add(n); todo.append(n)
    return out
tt, tp, direct = collections.defaultdict(set), collections.defaultdict(set), collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in rows('refs.tsv') + rows('same.tsv'):
    if infd(fr) and ist(fr) and infd(to) and kind in ('func', 'method'):
        q = owner + '.' + name if kind == 'method' else name
        (tt if ist(to) else tp)[encl].add(q)
ctt, ctp = collections.defaultdict(set), collections.defaultdict(set)
for fp, fq, ftest, tp_, tq, ttest, kind, byname in rows('codemap-refs.tsv'):
    if infd(fp) and ftest == 'true' and infd(tp_) and kind in ('func', 'method'):
        (ctt if ttest == 'true' else ctp)[fq].add(tq)
for s in sys.argv[2:]:
    a, c = clo(tt, tp, s), clo(ctt, ctp, s)
    dir_ = {t for t in tests if s in tp.get(t, ())}
    print('%-28s type checker: %4d tests (%d call it directly) | codemap: %4d, of them right %4d' % (s, len(a), len(dir_), len(c), len(a & c)))
