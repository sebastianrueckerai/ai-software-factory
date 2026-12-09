#!/usr/bin/env python3
"""Replay the merged units of out/churn.tsv against the proposed packages.
A file of internal/factoryd or internal/console maps to its proposed package by its stem
(a test file by the longest production stem its name starts with). A change to store.go,
activities.go, workflow.go or workflow_stages.go maps hunk by hunk: git's hunk header names
the enclosing declaration, and out/assign.json (written by partition.py) names its package.
Prints how many packages a unit touches and how often two units share a package, today and proposed."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, collections, itertools, json, re, statistics, subprocess
CODE = 'code'
def load(path):
    of = {}
    for line in open(path):
        line = line.split('#')[0].strip()
        if not line or line.startswith('@'): continue
        p, stems = line.split(':')
        for s in stems.split(): of[s] = p.strip()
    return of
fof = load('scripts/partition.txt'); cof = load('scripts/console_partition.txt')
assign = json.load(open('out/assign.json'))
HUBS = {'store': 'card', 'activities': 'taskflow', 'workflow': 'taskflow', 'workflow_stages': 'taskflow'}
def by_stem(of, stem):
    stem = re.sub(r'(_pg)?_test$', '', stem)
    while stem:
        if stem in of: return of[stem]
        if '_' not in stem: return None
        stem = stem.rsplit('_', 1)[0]
hdr = re.compile(r'^@@ [^@]+ @@ ?(.*)$')
fn = re.compile(r'^func (?:\((?:\w+ )?\*?(\w+)[^)]*\) )?(\w+)')
ty = re.compile(r'^(?:type|var|const) (\w+)')
def hub_pkgs(sha, path, home):
    out = subprocess.run(['git', '-C', CODE, 'diff', '-U0', sha + '^1', sha, '--', path], capture_output=True, text=True).stdout
    pk = set()
    for line in out.splitlines():
        m = hdr.match(line)
        if not m: 
            # a changed line that itself starts a declaration
            if line[:1] in '+-' and not line.startswith(('+++', '---')):
                m2 = fn.match(line[1:]) or ty.match(line[1:])
                if m2:
                    g = m2.groups(); name = (g[0] + '.' + g[1]) if len(g) == 2 and g[0] in ('Runner', 'PGStore', 'taskRun') else (g[0] if len(g) == 2 and g[0] else g[-1])
                    pk.add(assign.get(name, home))
            continue
        ctx = m.group(1); m2 = fn.match(ctx) or ty.match(ctx)
        if not m2: pk.add(home); continue
        g = m2.groups()
        name = (g[0] + '.' + g[1]) if len(g) == 2 and g[0] in ('Runner', 'PGStore', 'taskRun') else (g[0] if len(g) == 2 and g[0] else g[-1])
        pk.add(assign.get(name, home))
    return pk or {home}
units = collections.defaultdict(set)
for sha, f in csv.reader(open('out/churn.tsv'), delimiter='\t'):
    if f.endswith('.go'): units[sha].add(f)
today = {}; prop = {}; pfile_today = {}; pfile_prop = {}
unmapped = collections.Counter()
for sha, fs in units.items():
    t = set(); p = set(); ft = set(); fp = set()
    for f in fs:
        d, base = (f.rsplit('/', 1) + [''])[:2] if '/' in f else ('.', f)
        stem = base[:-3]; test = stem.endswith('_test')
        t.add(d)
        if not test: ft.add(f)
        if d in ('internal/factoryd', 'internal/factoryd/pg'):
            if stem in HUBS and d == 'internal/factoryd':
                pk = hub_pkgs(sha, f, HUBS[stem])
                for q in pk: p.add('f/' + q); fp.add('f/' + q + '/' + base)
                continue
            q = by_stem(fof, stem)
            if q is None: unmapped[f] += 1; continue
            p.add('f/' + q)
            if not test: fp.add('f/' + q + '/' + base)
        elif d == 'internal/console':
            q = by_stem(cof, stem)
            if q is None: unmapped[f] += 1; continue
            p.add('c/' + q)
            if not test: fp.add('c/' + q + '/' + base)
        else:
            p.add(d)
            if not test: fp.add(f)
    today[sha] = t; prop[sha] = p; pfile_today[sha] = ft; pfile_prop[sha] = fp
def stats(name, m):
    sizes = [len(v) for v in m.values()]
    pairs = coll = 0
    vals = [v for v in m.values() if v]
    for a, b in itertools.combinations(vals, 2):
        pairs += 1; coll += bool(a & b)
    c = collections.Counter()
    for v in m.values():
        for x in v: c[x] += 1
    top = ', '.join(f"{k} {100*n/len(m):.0f}%" for k, n in c.most_common(6))
    print(f"{name}: per unit median {statistics.median(sizes)}, mean {statistics.mean(sizes):.1f}, p90 {sorted(sizes)[int(.9*len(sizes))]}; pairs sharing one: {100*coll/pairs:.1f}%; most touched: {top}")
print("units touching Go:", len(units))
stats("packages today   ", today)
stats("packages proposed", prop)
stats("prod files today   ", pfile_today)
stats("prod files proposed", pfile_prop)
one_today = sum(1 for v in today.values() if len(v) == 1); one_prop = sum(1 for v in prop.values() if len(v) == 1)
print(f"units inside one package: today {one_today} ({100*one_today/len(units):.0f}%), proposed {one_prop} ({100*one_prop/len(units):.0f}%)")
print("files with no proposed package (a test file with its own name, or a file since removed), left out of the proposed rows:", sum(unmapped.values()), unmapped.most_common(8))

HUBP = {'f/card', 'f/taskflow', 'f/ladder', 'f/ask', 'f/runtime', 'f/fixtures', 'acceptance', 'cmd/factoryd', 'internal/policy', 'internal/facefixtures', 'internal/schema'}
dom = [len({x for x in v if x.startswith('f/') and x not in HUBP}) for v in prop.values() if any(x.startswith('f/') for x in v)]
c = collections.Counter(min(n, 4) for n in dom)
print("units touching factoryd:", len(dom), "| domain packages touched (kernel, ask, ladder, taskflow, runtime, fixtures not counted): " + ', '.join(f"{k if k < 4 else '4+'}: {c[k]} ({100*c[k]/len(dom):.0f}%)" for k in sorted(c)))
hubf = ['internal/factoryd/store.go', 'internal/factoryd/activities.go', 'internal/factoryd/runner.go', 'internal/console/actions.go', 'cmd/factoryd/main.go', 'internal/factoryd/workflow.go', 'internal/factoryd/plan.go', 'internal/console/board.go', 'internal/factoryd/actions.go', 'internal/console/chat_tools.go']
n = collections.Counter(sum(1 for h in hubf if h in fs) for fs in units.values())
print("units by number of the 10 most changed files they touch: " + ', '.join(f"{k}: {n[k]}" for k in sorted(n)))
