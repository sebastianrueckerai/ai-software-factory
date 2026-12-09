#!/usr/bin/env python3
"""What one package uses of another, grouped by kind and by receiver.
Usage: crossuse.py <from_pkg> <to_pkg>"""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, sys, collections
a, b = sys.argv[1], sys.argv[2]
kinds = collections.defaultdict(set); recv = collections.defaultdict(set); files = collections.defaultdict(set)
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_pkg'] != a or r['to_pkg'] != b or r['from_test'] == 'true': continue
    n = (r['to_recv'] + '.' if r['to_recv'] else '') + r['to_name']
    kinds[r['to_kind']].add(n)
    if r['to_kind'] in ('method', 'imethod'): recv[r['to_recv']].add(r['to_name'])
    files[r['to_file'].split('/')[-1]].add(n)
print("distinct symbols by kind:", {k: len(v) for k, v in kinds.items()})
print("methods by receiver:", sorted(((k, len(v)) for k, v in recv.items()), key=lambda x: -x[1])[:25])
print("declaring files reached:", len(files), "| top:", sorted(((k, len(v)) for k, v in files.items()), key=lambda x: -x[1])[:30])
