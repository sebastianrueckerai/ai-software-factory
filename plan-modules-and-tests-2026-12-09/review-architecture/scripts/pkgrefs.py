#!/usr/bin/env python3
"""Cross-package references. Usage: pkgrefs.py [from_pkg to_pkg]
Without arguments: matrix of distinct symbols used per package pair (production code).
With arguments: the symbols, most used first."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, sys, collections
pair = tuple(sys.argv[1:3]) if len(sys.argv) > 2 else None
syms = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_pkg'] == r['to_pkg'] or r['from_test'] == 'true': continue
    name = (r['to_recv'] + '.' if r['to_recv'] else '') + r['to_name']
    syms[(r['from_pkg'], r['to_pkg'])][(r['to_kind'], name)] += int(r['count'])
if pair:
    for (k, n), c in syms[pair].most_common(int(sys.argv[3]) if len(sys.argv) > 3 else 60):
        print(f"{c}\t{k}\t{n}")
    print("distinct:", len(syms[pair]), "refs:", sum(syms[pair].values()))
else:
    print("from\tto\tdistinct_symbols\treferences")
    for (a, b), c in sorted(syms.items(), key=lambda kv: -len(kv[1])):
        print(f"{a}\t{b}\t{len(c)}\t{sum(c.values())}")
