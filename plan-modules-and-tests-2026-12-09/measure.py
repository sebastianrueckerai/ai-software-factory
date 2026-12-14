"""Measures the module structure of the code repository from refs.tsv, same.tsv and decls.tsv.

usage: measure.py <code checkout> [package]   (run in the directory that holds the three files)
With a package name it also prints that package's references that point upward.
Writes packages.tsv: every file of internal/factoryd with its candidate package.
Writes teststores.tsv: every test function with the store it reaches.
"""
import collections, csv, os, statistics, sys

ROOT, P, C = sys.argv[1].rstrip('/') + '/', 'internal/factoryd/', 'internal/console/'
rows = lambda f: [r for r in csv.reader(open(f), delimiter='\t', quoting=csv.QUOTE_NONE)]
refs, decls = rows('refs.tsv'), rows('decls.tsv')
infd = lambda f: f.startswith(P) and '/' not in f[len(P):]
ist = lambda f: f.endswith('_test.go')
b = lambda f: f[len(P):-3]
loc = {f[:-3]: sum(1 for _ in open(ROOT + P + f)) for f in os.listdir(ROOT + P) if f.endswith('.go')}

# The parts. A file belongs to a part by its directory once the part moved
# (internal/<part>/), and by its prefix inside internal/factoryd (<part>.go,
# <part>_*.go). Other files keep their candidate package below.
PARTS = ['kernel', 'card', 'ask', 'objects', 'kube', 'forge', 'worker', 'upkeep', 'roll', 'messenger', 'intake', 'projects', 'chain',
         'agentdoc', 'metrics', 'freeze', 'routines', 'workflow', 'ladder', 'gates', 'session', 'digest', 'planning', 'proofs']


def part_of(f):
    for q in PARTS:
        if f.startswith('internal/%s/' % q) or infd(f) and (b(f) == q or b(f).startswith(q + '_')):
            return q



if len(sys.argv) > 3 and sys.argv[2] == '--move':
    # The proof of a move: every name a part's code reaches in the rest of
    # internal/factoryd. It must be 0 before the part moves.
    q = sys.argv[3]
    mine = sorted({f for f in {r[0] for r in refs} | {d[0] for d in decls} if part_of(f) == q})
    up = collections.defaultdict(set)
    for fr, encl, to, pkg, owner, name, kind in refs:
        if fr in mine and infd(to) and part_of(to) != q:
            up['test' if ist(fr) else 'production'].add((kind, (owner + '.' if owner else '') + name, to, fr))
    if not mine:
        sys.exit('no file belongs to part %s: name its files %s.go or %s_*.go in internal/factoryd, or move them to internal/%s/' % (q, q, q, q))
    print('== move %s: %d files (%s)' % (q, len(mine), ', '.join(sorted({os.path.dirname(f) for f in mine}))))
    for side in ('production', 'test'):
        s = up[side]
        print('== upward names from %s code: %d; of them behaviour: %d, data: %d' % (
            side, len({x[1] for x in s}), len({x[1] for x in s if x[0] in ('func', 'method', 'var')}),
            len({x[1] for x in s if x[0] not in ('func', 'method', 'var')})))
        for kind, name, to, fr in sorted(s, key=lambda x: (x[0] not in ('func', 'method', 'var'), x[1], x[2], x[3])):
            print('  %s %s  %s  <- %s' % (kind, name, to, fr))
    sys.exit(1 if up['production'] else 0)

prod = sorted(f for f in loc if not f.endswith('_test'))
BEHAVIOUR = ('func', 'method', 'var')

print('== internal/factoryd: %d files, %d lines; tests: %d files, %d lines' % (
    len(prod), sum(loc[f] for f in prod), len(loc) - len(prod), sum(loc[f] for f in loc if f.endswith('_test'))))

methods = collections.Counter()
for f, pkg, owner, name, kind in decls:
    if infd(f) and not ist(f) and kind == 'method':
        methods[owner] += 1
print('== types by method count:', methods.most_common(8))
for t in ('Runner', 'PGStore'):
    print('   %s methods sit in %d files' % (t, len({f for f, _, o, _, k in decls if infd(f) and not ist(f) and k == 'method' and o == t})))

runner = open(ROOT + P + 'runner.go').read().split('type Runner struct {')[1].split('\n}')[0]
fields = {l.split()[0].rstrip(',') for l in runner.split('\n') if l.strip() and not l.strip().startswith('//')}
use = collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and infd(to) and not ist(fr) and kind == 'field' and b(to) == 'runner' and name in fields and encl.startswith('Runner.'):
        use[name].add(b(fr))
print('== Runner fields: %d used; by one file only: %d; by 7 files or more: %s' % (
    len(use), sum(len(v) == 1 for v in use.values()), sorted(((len(v), k) for k, v in use.items() if len(v) >= 7), reverse=True)))
who = collections.Counter()
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and not ist(fr) and kind == 'method' and owner == 'Runner':
        who['Runner' if encl.startswith('Runner.') else 'other'] += 1
print('== calls of Runner methods from production code:', dict(who))
store = collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and not ist(fr) and kind == 'method' and owner == 'Store':
        store[b(fr)].add(name)
print('== Store interface: %d methods; %d files call it; most methods called by one file: %d' % (
    methods['Store'], len(store), max(len(v) for v in store.values())))

test_types = collections.Counter()
for f, pkg, owner, name, kind in decls:
    if infd(f) and ist(f) and kind == 'method':
        test_types[owner] += 1
print('== types with methods defined in test files: %d, with %d methods; largest: %s' % (
    len(test_types), sum(test_types.values()), test_types.most_common(3)))
helper = collections.defaultdict(set)
calls = collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in refs + rows('same.tsv'):
    if infd(fr) and ist(fr) and infd(to) and ist(to):
        if kind in ('func', 'type') and fr != to:
            helper[(name, b(to))].add(b(fr))
        if kind in ('func', 'method'):
            calls[encl].add(owner + '.' + name if kind == 'method' else name)


def reached(start):
    seen, todo = {start}, [start]
    while todo:
        for n in calls.get(todo.pop(), ()):
            if n not in seen:
                seen.add(n)
                todo.append(n)
    return seen


tests = sorted({n for f, _, _, n, k in decls if infd(f) and ist(f) and k == 'func' and n.startswith('Test')})
stores = {t: reached(t) & {'newFakeStore', 'pgStore'} for t in tests}
with open('teststores.tsv', 'w') as out:
    for t in tests:
        out.write('%s\t%s\n' % (t, 'postgres' if 'pgStore' in stores[t] else 'fake' if stores[t] else 'none'))
print('== test helpers used from another test file: %d; most used: %s' % (
    len(helper), sorted(((len(v), k) for k, v in helper.items()), reverse=True)[:4]))
print('== test functions: %d; reach the fake store through test code: %d, Postgres: %d, both: %d' % (
    len(tests), sum('newFakeStore' in v for v in stores.values()), sum('pgStore' in v for v in stores.values()), sum(len(v) == 2 for v in stores.values())))
pgx = [n for f, _, _, n, k in decls if infd(f) and not ist(f) and n.startswith('Pg') and n[2:3].isupper() and k != 'field']
print('== Pg* names exported for the moved tests:', len(pgx))
exported = {(o, n) for f, _, o, n, k in decls if infd(f) and not ist(f) and n[:1].isupper() and k != 'field'}
outside = {(o, n) for fr, _, to, _, o, n, k in refs if infd(to) and not infd(fr) and not ist(fr) and k != 'field'}
print('== exported names: %d; used by production code of another package: %d' % (len(exported), len(exported & outside)))

# Candidate packages: the parts by directory and prefix, the seeds, then
# every other file joins the package it shares most names with.
pk = {f: part_of(P + f + '.go') for f in loc if not f.endswith('_test') and part_of(P + f + '.go')}
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'seeds.txt')):
    p, fs = line.split(':')
    for f in fs.split():
        pk.setdefault(f, p)
users, E = collections.defaultdict(set), collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and infd(to) and not ist(fr) and not ist(to):
        users[(owner, name)].add(b(fr))
        E[(b(fr), b(to))].add((owner, name, kind))
for _ in range(6):
    for f in prod:
        if f in pk:
            continue
        score = collections.Counter()
        for (a, c), s in E.items():
            o = c if a == f else a if c == f else None
            if o in pk:
                score[pk[o]] += sum(1 for x in s if len(users[x[:2]]) <= 20)
        if score:
            pk[f] = score.most_common(1)[0][0]
for f in prod:
    pk.setdefault(f, 'misc')
M = collections.defaultdict(set)
for (a, c), s in E.items():
    if pk[a] != pk[c]:
        M[(pk[a], pk[c])] |= s
pkgs, order = sorted(set(pk.values())), []
left = set(pkgs)
while left:
    low = min(left, key=lambda p: (sum(len(M[(p, q)]) for q in left if q != p), p))
    order.append(low)
    left.remove(low)
pos = {p: i for i, p in enumerate(order)}

reach, hidden = collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and ist(fr) and infd(to) and not ist(to) and kind in BEHAVIOUR:
        reach[b(fr)][pk[b(to)]] += 1
        if not name[:1].isupper():
            hidden[b(fr)][pk[b(to)]] += 1
home = {t: c.most_common(1)[0][0] for t, c in reach.items()}
share = [c[home[t]] / sum(c.values()) for t, c in reach.items()]
print('== test files that call production code: %d; median share of calls inside the home package: %d%%' % (len(reach), 100 * statistics.median(share)))
print('   90%% or more at home: %d; under 50%%: %d; reach 5 packages or more: %d' % (
    sum(s >= .9 for s in share), sum(s < .5 for s in share), sum(len(c) >= 5 for c in reach.values())))
print('   call unexported code of the home package: %d; of another package: %d' % (
    sum(hidden[t][home[t]] > 0 for t in reach), sum(any(v for p, v in hidden[t].items() if p != home[t]) for t in reach)))

print('== candidate packages, lowest layer first')
print('package     files  lines  tests  test lines  up refs  of them behaviour')
total = beh = 0
for p in order:
    up = [x for q in pkgs if pos[q] > pos[p] for x in M[(p, q)]]
    ub = sum(1 for x in up if x[2] in BEHAVIOUR)
    total, beh = total + len(up), beh + ub
    fs = [f for f in prod if pk[f] == p]
    ts = [t for t in home if home[t] == p]
    print('%-10s %6d %6d %6d %11d %8d %8d' % (p, len(fs), sum(loc[f] for f in fs), len(ts), sum(loc[t] for t in ts), len(up), ub))
print('== references between packages: %d; upward: %d; of them behaviour: %d, data: %d' % (
    sum(len(s) for s in M.values()), total, beh, total - beh))
rhome = {n: b(f) for f, _, o, n, k in decls if infd(f) and not ist(f) and k == 'method' and o == 'Runner'}
calls, callers = set(), collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in refs:
    if infd(fr) and not ist(fr) and kind == 'method' and owner == 'Runner' and encl.startswith('Runner.'):
        a = encl.split('.', 1)[1]
        if a in rhome and name in rhome and rhome[a] != rhome[name]:
            calls.add((a, name))
            callers[name].add(b(fr))
shared = {n for n, v in callers.items() if len(v) >= 6}
print('== Runner methods that 6 files or more call:', sorted(((len(callers[n]), n, rhome[n]) for n in shared), reverse=True))
rest = [(a, c) for a, c in calls if c not in shared]
print('== other calls between Runner methods of two files: %d; of them between two candidate packages: %d' % (
    len(rest), sum(pk[rhome[a]] != pk[rhome[c]] for a, c in rest)))
print('== Runner methods by candidate package:', collections.Counter(pk[f] for f in rhome.values()).most_common())
with open('packages.tsv', 'w') as out:
    for f in sorted(loc):
        out.write('%s.go\t%s\t%d\n' % (f, pk.get(f) or home.get(f, '-'), loc[f]))
if len(sys.argv) > 2:
    for q in pkgs:
        if pos[q] > pos[sys.argv[2]] and M[(sys.argv[2], q)]:
            print('UP', sys.argv[2], '->', q, sorted(M[(sys.argv[2], q)], key=lambda x: (x[2], x[0], x[1])))

cm = collections.Counter(o for f, _, o, _, k in decls if f.startswith(C) and not ist(f) and k == 'method')
cl = lambda test: sum(sum(1 for _ in open(ROOT + C + f)) for f in os.listdir(ROOT + C) if f.endswith('.go') and f.endswith('_test.go') == test)
print('== internal/console: %d lines, %d test lines; types by method count: %s' % (cl(False), cl(True), cm.most_common(3)))
