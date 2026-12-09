#!/usr/bin/env python3
"""Change statistics per merged unit (first-parent commit on main). Reads out/churn.tsv."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import collections, csv, statistics, itertools
by = collections.defaultdict(set)
for sha, f in csv.reader(open('out/churn.tsv'), delimiter='\t'):
    by[sha].add(f)
n = len(by)
def pkg(f):
    return f.rsplit('/', 1)[0] if '/' in f else '.'
go = {s: {f for f in fs if f.endswith('.go')} for s, fs in by.items()}
go = {s: fs for s, fs in go.items() if fs}
print("merged units:", n, "| touching Go:", len(go))
pc = collections.Counter()
for s, fs in go.items():
    for p in {pkg(f) for f in fs}: pc[p] += 1
print("share of Go-touching units that touch a package:")
for p, c in pc.most_common(12): print(f"  {p}\t{c}\t{100*c/len(go):.0f}%")
only = sum(1 for fs in go.values() if {pkg(f) for f in fs} <= {'internal/factoryd', 'internal/factoryd/pg'})
print("units whose Go change is inside internal/factoryd (+pg) only:", only, f"{100*only/len(go):.0f}%")
both = sum(1 for fs in go.values() if {'internal/factoryd','internal/console'} <= {pkg(f) for f in fs})
print("units touching both factoryd and console:", both, f"{100*both/len(go):.0f}%")
fc = collections.Counter()
for s, fs in go.items():
    for f in fs: fc[f] += 1
print("most changed production files (units, share of Go-touching units):")
for f, c in [x for x in fc.most_common(200) if not x[0].endswith('_test.go')][:25]:
    print(f"  {f}\t{c}\t{100*c/len(go):.0f}%")
hot = [f for f, c in fc.most_common(400) if not f.endswith('_test.go')][:10]
hit = sum(1 for fs in go.values() if fs & set(hot))
print(f"units touching at least one of the 10 most changed production files: {hit} ({100*hit/len(go):.0f}%)")
sizes = [len([f for f in fs if not f.endswith('_test.go')]) for fs in go.values()]
print("production Go files per unit: median", statistics.median(sizes), "mean %.1f" % statistics.mean(sizes), "p90", sorted(sizes)[int(.9*len(sizes))])
npk = [len({pkg(f) for f in fs}) for fs in go.values()]
print("packages per unit: median", statistics.median(npk), "mean %.1f" % statistics.mean(npk))
# pairwise collision: probability two random units share a production file
units = [frozenset(f for f in fs if not f.endswith('_test.go')) for fs in go.values()]
units = [u for u in units if u]
pairs = coll = collp = 0
for a, b in itertools.combinations(units, 2):
    pairs += 1
    if a & b: coll += 1
    if {pkg(f) for f in a} & {pkg(f) for f in b}: collp += 1
print(f"pairs of units sharing a production file: {100*coll/pairs:.1f}% | sharing a package: {100*collp/pairs:.1f}%")
