#!/usr/bin/env python3
"""How the test files of internal/factoryd fall on the proposed packages.
For each test file: the proposed packages of the production declarations it references
(out/assign.json, written by partition.py). The home is the package with the most distinct
declarations referenced. Reports how many test files reach only their home and lower layers,
and how many test helpers are shared between test files that land in different packages."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, collections, json, statistics
PKG = 'internal/factoryd'; GOD = {'Runner', 'PGStore', 'taskRun'}
assign = json.load(open('out/assign.json'))
layer = {}
for line in open('scripts/partition.txt'):
    if line.startswith('@order'):
        for i, grp in enumerate(line[6:].split('|')):
            for p in grp.split(): layer[p] = i
def key(r):
    k, n, recv = r['to_kind'], r['to_name'], r['to_recv']
    if k in ('field', 'imethod'): return None if recv in GOD else recv
    if k == 'method': return recv + '.' + n if recv in GOD else recv
    return n
uses = collections.defaultdict(lambda: collections.defaultdict(set)); unexp = collections.defaultdict(lambda: collections.defaultdict(set))
helper = collections.defaultdict(set)
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_pkg'] != PKG or r['from_test'] != 'true' or r['to_pkg'] != PKG: continue
    if r['to_file'].endswith('_test.go'):
        if r['to_file'] != r['from_file']: helper[(r['to_file'], r['to_recv'] or r['to_name'])].add(r['from_file'])
        continue
    k = key(r)
    if k is None or k not in assign: continue
    uses[r['from_file']][assign[k]].add(k)
    if r['to_exported'] != 'true': unexp[r['from_file']][assign[k]].add(k)
home = {}; confined = 0; up = collections.Counter(); upn = []
unexp_foreign = []
for f, pk in uses.items():
    cand = {p: len(d) for p, d in pk.items() if p not in ('card', 'forge', 'kube', 'objects', 'model', 'notify')}
    h = max(cand, key=cand.get) if cand else 'card'
    home[f] = h
    above = [p for p in pk if p != h and layer[p] >= layer[h]]
    upn.append(len(above))
    if not above: confined += 1
    for p in above: up[p] += 1
    unexp_foreign.append(sum(len(d) for p, d in unexp[f].items() if p != h))
n = len(uses)
print(f"test files: {n}")
print(f"reach only their home package and lower layers: {confined} ({100*confined/n:.0f}%)")
print(f"other packages of the same or a higher layer reached per test file: median {statistics.median(upn)}, p90 {sorted(upn)[int(.9*n)]}")
print("most reached across:", up.most_common(8))
z = sum(1 for x in unexp_foreign if x == 0)
print(f"test files that use no unexported declaration outside their home package: {z} ({100*z/n:.0f}%); median unexported foreign declarations: {statistics.median(unexp_foreign)}, p90 {sorted(unexp_foreign)[int(.9*n)]}")
print("test files by home:", collections.Counter(home.values()).most_common(40))
cross = {k: v for k, v in helper.items() if len({home.get(f, '?') for f in v} | {home.get(k[0], '?')}) > 1}
print(f"test helpers (types and funcs declared in a test file, used from another test file): {len(helper)}; used from a test file of another proposed package: {len(cross)}")
top = sorted(cross.items(), key=lambda kv: -len({home.get(f) for f in kv[1]}))[:14]
print("helpers used from the most packages:", [(k[0].split('/')[-1], k[1], len({home.get(f) for f in v})) for k, v in top])
