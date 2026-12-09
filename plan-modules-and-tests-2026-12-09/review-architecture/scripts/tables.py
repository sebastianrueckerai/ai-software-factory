#!/usr/bin/env python3
"""Which production files and packages read or write each table. Reads out/sql.tsv."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, collections
rf = collections.defaultdict(set); wf = collections.defaultdict(set); pk = collections.defaultdict(set); wpk=collections.defaultdict(set)
for r in csv.DictReader(open('out/sql.tsv'), delimiter='\t'):
    if r['test'] == 'true': continue
    f = r['file'].split('/')[-1]
    (wf if r['mode'] == 'w' else rf)[r['table']].add(f)
    pk[r['table']].add(r['pkg'].replace('internal/', ''))
    if r['mode']=='w': wpk[r['table']].add(r['pkg'].replace('internal/', ''))
tables = sorted(set(rf) | set(wf), key=lambda t: -len(rf[t] | wf[t]))
print("table\tfiles_touching\tfiles_writing\tpkgs_touching\tpkgs_writing")
for t in tables:
    print(f"{t}\t{len(rf[t]|wf[t])}\t{len(wf[t])}\t{','.join(sorted(pk[t]))}\t{','.join(sorted(wpk[t]))}")
allt = set(l.strip() for l in open('out/tables_factoryd.txt')) | set(l.strip() for l in open('out/tables_gateway.txt'))
print("untouched:", sorted(allt - set(tables)))
