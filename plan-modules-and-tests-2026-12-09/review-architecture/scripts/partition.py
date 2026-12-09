#!/usr/bin/env python3
"""Test a proposed split of internal/factoryd against the measured references.

Usage: partition.py [partition.txt] [--pair A B] [--cycles] [--detail]

Unit of assignment: the top-level declaration (func, type, var, const; a method counts as its own
declaration when its receiver is one of the GOD types, else it goes with its type).
A declaration in a non-hub file takes its file's package.
store.go is split by caller: a declaration there takes the one package whose non-hub declarations
reference it, the kernel (card) when three or more packages do, else the package with the most
referencing declarations. activities.go is split in two: a registered activity goes to the package it
references most (callee), a helper is split by caller like store.go;, kernel and outside-system packages not counted. Unreferenced declarations stay.
Fields of a GOD type are wiring and are not counted as references."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, sys, collections, re, json, os
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
args = sys.argv[1:]
pfile = args[0] if args and not args[0].startswith('--') else 'scripts/partition.txt'
PKG = os.environ.get('PKG', 'internal/factoryd')
FACTORYD = PKG == 'internal/factoryd'
GOD = set(os.environ.get('GOD', 'Runner,PGStore,taskRun').split(','))
WFHUB = {'workflow', 'workflow_stages', 'temporal', 'bounded'} if FACTORYD else set()
HUB = {'store', 'activities'} if FACTORYD else set()
of = {}; layer = {}
for line in open(pfile):
    line = line.split('#')[0].strip()
    if not line: continue
    if line.startswith('@order'):
        for i, grp in enumerate(line[6:].split('|')):
            for p in grp.split(): layer[p] = i
        continue
    p, stems = line.split(':')
    for s in stems.split(): of[s] = p.strip()
stem = lambda f: f.split('/')[-1][:-3]
files = {}
for r in csv.DictReader(open('out/files.tsv'), delimiter='\t'):
    if r['pkg'] == PKG and r['test'] == 'false': files[stem(r['file'])] = int(r['lines'])
missing = sorted(s for s in files if s not in of)
if missing: print("UNASSIGNED:", missing)

# declarations
decl_file = {}; decl_lines = collections.Counter()
typekind = {}
for r in csv.DictReader(open('out/symbols.tsv'), delimiter='\t'):
    if r['pkg'] != PKG or r['file'].endswith('_test.go'): continue
    k, n, recv = r['kind'], r['name'], r['recv']
    if k in ('field', 'imethod'): continue
    if k == 'method':
        if recv in GOD: key = recv + '.' + n
        else: continue  # goes with its type
    else: key = n
    decl_file[key] = stem(r['file']); decl_lines[key] += int(r['lines'] or 0)
PGIF = set()
for r in csv.DictReader(open('out/ifaces.tsv'), delimiter='\t'):
    if FACTORYD and r['pkg'] == PKG and 'internal/factoryd.PGStore' in r['impl_names'].split(','): PGIF.add(r['interface'])
def to_key(r):
    k, n, recv = r['to_kind'], r['to_name'], r['to_recv']
    if k == 'imethod' and recv in PGIF and ('PGStore.' + n) in decl_file: return 'PGStore.' + n
    if k in ('field', 'imethod'): return None if recv in GOD else recv
    if k == 'method': return recv + '.' + n if recv in GOD else recv
    return n
def from_key(r):
    d = r['from_decl']
    if not d: return None  # package-level var/const/type decl: attribute to file
    if '.' in d:
        recv, m = d.split('.', 1)
        return d if recv in GOD else recv
    return d
edges = collections.defaultdict(lambda: collections.Counter())  # (fromdecl or file) -> todecl -> count
methods_elsewhere = collections.defaultdict(set)
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_pkg'] != PKG or r['to_pkg'] != PKG or r['from_test'] == 'true' or r['to_file'].endswith('_test.go'): continue
    t = to_key(r)
    if t is None or t not in decl_file: continue
    f = from_key(r)
    fs = stem(r['from_file'])
    # a method of a non-god type declared in a file other than its type's: record
    if f is not None and f in decl_file and '.' not in f and r['from_decl'] and '.' in r['from_decl'] and decl_file[f] != fs:
        methods_elsewhere[f].add((r['from_decl'], fs))
        funit = ('m', r['from_decl'], fs)   # lives in that file for now
    elif f is None or f not in decl_file:
        funit = ('f', fs, fs)
    else:
        funit = ('d', f, decl_file[f])
    edges[funit][t] += int(r['count'])

assign = {}
for d, s in decl_file.items():
    if s not in HUB: assign[d] = of.get(s, '?')
def unit_pkg(u):
    kind, name, s = u
    if kind == 'd': return assign.get(name) or (of.get(s) if s not in HUB else None)
    return of.get(s) if s not in HUB else None
hubdecl = [d for d, s in decl_file.items() if s in HUB]
LEAF = {'card', 'ask', 'forge', 'kube', 'objects', 'model', 'notify', 'runtime', 'taskflow', 'fixtures'}
votes = collections.defaultdict(collections.Counter)
registered = set()   # the activities: what RegisterActivities references
for u, ts in edges.items():
    if u[0] == 'd' and u[1] == 'Runner.RegisterActivities': registered = {t for t in ts if t.startswith('Runner.')}
callee = lambda d: decl_file[d] == 'activities' and d in registered
for u, ts in edges.items():
    p = unit_pkg(u)
    for t in ts:
        if decl_file.get(t) in HUB and not callee(t) and p is not None: votes[t][p] += 1
    if u[0] == 'd' and u[1] in decl_file and callee(u[1]):
        for t in ts:
            q = assign.get(t)
            if q and q not in LEAF: votes[u[1]][q] += ts[t]
for d in hubdecl:
    v = votes[d]
    if callee(d):
        assign[d] = v.most_common(1)[0][0] if v else 'card'
    else:
        users = [p for p in v if p != 'fixtures']
        if len(users) >= 3: assign[d] = 'card'
        elif users: assign[d] = max(users, key=lambda p: v[p])
        else: assign[d] = 'card' if decl_file[d] == 'store' else of[decl_file[d]]

# taskRun is the workflow: its methods go to taskflow wherever their file is.
for d in decl_file:
    if FACTORYD and d.startswith('taskRun.'): assign[d] = 'taskflow'
# Contract declarations in the workflow files (payload types, signal names, the Workflows
# interface) go to their users outside taskflow: one user package takes it, three or more
# send it to the kernel. An activity's name constant goes with the activity.
wv = collections.defaultdict(collections.Counter)
for u, ts in edges.items():
    kind, name, s_ = u
    p = assign.get(name) if kind == 'd' else of.get(s_)
    if p in (None, 'taskflow', 'fixtures'): continue
    for t in ts:
        if decl_file.get(t) in WFHUB and not t.startswith('taskRun'): wv[t][p] += 1
for d, s_ in decl_file.items():
    if s_ not in WFHUB or d.startswith('taskRun'): continue
    if d.startswith('Activity') and ('Runner.' + d[8:]) in assign: assign[d] = assign['Runner.' + d[8:]]; continue
    v = wv[d]
    if len(v) >= 3: assign[d] = 'card'
    elif v: assign[d] = max(v, key=lambda p: v[p])

def upkg(u):
    kind, name, s = u
    if kind == 'd': return assign[name]
    return of.get(s, '?') if s not in HUB else of[s]
M = collections.defaultdict(lambda: collections.defaultdict(int)); S = collections.defaultdict(set)
for u, ts in edges.items():
    a = upkg(u)
    for t, c in ts.items():
        b = assign[t]
        if a != b:
            M[a][b] += c; S[(a, b)].add(t)
pk = sorted(set(of.values()))
lines = collections.Counter()
for s, n in files.items():
    if s not in HUB: lines[of.get(s, '?')] += n
hublines = collections.Counter(); hubcount = collections.Counter()
for d in hubdecl: hublines[assign[d]] += decl_lines[d]; hubcount[(decl_file[d], assign[d])] += 1
if '--pair' in args:
    i = args.index('--pair'); a, b = args[i+1], args[i+2]
    c = collections.Counter()
    for u, ts in edges.items():
        if upkg(u) != a: continue
        for t, n in ts.items():
            if assign[t] == b: c[(t, decl_file[t])] += n
    for (t, f), n in c.most_common(int(args[i+3]) if len(args) > i+3 else 50): print(f"{n}\t{t}\t{f}.go")
    print(f"{a} -> {b}: {len(c)} declarations, {sum(c.values())} references")
    sys.exit()
print(f"{'package':10} {'lines':>7} {'+hub':>6}  uses(decls) | used by(decls)")
for p in pk:
    out = sum(len(S[(p, q)]) for q in pk); inn = sum(len(S[(q, p)]) for q in pk)
    print(f"{p:10} {lines[p]:7} {hublines[p]:6}  {out:5} | {inn:5}")
print("\nhub declarations by destination:")
for h in sorted(HUB):
    print(' ', h + '.go:', ', '.join(f"{p}={hubcount[(h,p)]}" for p in pk if hubcount[(h, p)]))
if layer:
    up = side = down = 0; worst = []
    for (x, y), ds in S.items():
        if not ds: continue
        if layer[x] < layer[y]: up += len(ds); worst.append((len(ds), x, y, 'up'))
        elif layer[x] == layer[y]: side += len(ds); worst.append((len(ds), x, y, 'side'))
        else: down += len(ds)
    print(f"\nlayer check: {down} package-to-declaration uses go down (allowed), {side} go sideways in a layer, {up} go up")
    print("largest uses that are not downward:")
    for n, x, y, k in sorted(worst, reverse=True)[:40]: print(f"  {x:9} -> {y:9} {n:4}  {k}")
    side_pairs = [(x, y) for (x, y), ds in S.items() if ds and layer[x] == layer[y]]
    mutual_side = sum(1 for (x, y) in side_pairs if (y, x) in side_pairs and x < y)
    print(f"sideways pairs: {len(side_pairs)}, of them mutual: {mutual_side}")
if '--matrix' not in args:
    json.dump(assign, open('out/assign.json' if FACTORYD else 'out/assign_console.json', 'w'), indent=0); sys.exit()
print("\ndistinct declarations referenced, row uses column:")
print(' ' * 10 + ' '.join(f"{p[:6]:>6}" for p in pk))
for a in pk:
    print(f"{a:10}" + ' '.join(f"{len(S[(a,b)]) or '.':>6}" for b in pk))
# cycles between packages
adj = {a: {b for b in pk if S[(a, b)]} for a in pk}
sys.setrecursionlimit(10000)
idx = {}; low = {}; st = []; on = set(); sccs = []; n = [0]
def sc(v):
    idx[v] = low[v] = n[0]; n[0] += 1; st.append(v); on.add(v)
    for w in adj[v]:
        if w not in idx: sc(w); low[v] = min(low[v], low[w])
        elif w in on: low[v] = min(low[v], idx[w])
    if low[v] == idx[v]:
        c = []
        while True:
            w = st.pop(); on.discard(w); c.append(w)
            if w == v: break
        sccs.append(c)
for p in pk:
    if p not in idx: sc(p)
print("\npackage-level SCCs with more than one member:", [sorted(c) for c in sccs if len(c) > 1])
print("mutual pairs (a->b decls / b->a decls), lighter direction is the cut:")
tot = 0
for i, a in enumerate(pk):
    for b in pk[i+1:]:
        x, y = len(S[(a, b)]), len(S[(b, a)])
        if x and y:
            tot += min(x, y); print(f"  {a:9} -> {b:9} {x:4}   back {y:4}")
print("sum of lighter directions over mutual pairs:", tot, "declarations")
me = {t: v for t, v in methods_elsewhere.items() if any(of.get(fs) != assign.get(t) for _, fs in v)}
print("non-god types with methods declared in another proposed package:", len(me), sorted(me)[:20])
import json
json.dump(assign, open('out/assign.json' if FACTORYD else 'out/assign_console.json', 'w'), indent=0)
