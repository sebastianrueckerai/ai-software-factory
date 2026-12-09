#!/usr/bin/env python3
"""The Store: who calls each method, and which tables each PGStore method names in SQL.
Reads out/refs.tsv, out/sql.tsv, out/funcs.tsv."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, collections, statistics
pkg = 'internal/factoryd'
callers = collections.defaultdict(set); callpk = collections.defaultdict(set)
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_test'] == 'true' or r['to_pkg'] != pkg: continue
    if r['to_kind'] in ('method', 'imethod') and r['to_recv'] in ('Store', 'PGStore'):
        if r['from_decl'].startswith('PGStore.'): continue
        callers[r['to_name']].add(r['from_file'].split('/')[-1]); callpk[r['to_name']].add(r['from_pkg'])
pg = {}
for r in csv.DictReader(open('out/funcs.tsv'), delimiter='\t'):
    if r['pkg'] == pkg and r['recv'] == 'PGStore' and not r['file'].endswith('_test.go'): pg[r['name']] = r['file'].split('/')[-1]
tabs = collections.defaultdict(set)
for r in csv.DictReader(open('out/sql.tsv'), delimiter='\t'):
    if r['pkg'] == pkg and r['recv'] == 'PGStore' and r['test'] == 'false': tabs[r['func']].add(r['table'])
print("PGStore methods:", len(pg), "in", len(set(pg.values())), "files")
exported = [m for m in pg if m[0].isupper()]
print("exported:", len(exported))
nc = [len(callers[m]) for m in exported]
print("exported methods by number of calling production files (outside PGStore itself): 0:", nc.count(0), "1:", nc.count(1), "2:", nc.count(2), "3+:", sum(1 for x in nc if x >= 3))
print("methods called from another package:", sum(1 for m in exported if callpk[m] - {pkg}))
withsql = [m for m in pg if tabs[m]]
print("methods naming a table in SQL:", len(withsql), "| one table:", sum(1 for m in withsql if len(tabs[m]) == 1), "| 2:", sum(1 for m in withsql if len(tabs[m]) == 2), "| 3+:", sum(1 for m in withsql if len(tabs[m]) >= 3))
tm = collections.Counter()
for m in withsql:
    for t in tabs[m]: tm[t] += 1
print("tables by number of PGStore methods naming them:", tm.most_common(15))
# file of declaration -> tables
ft = collections.defaultdict(set)
for m in withsql: ft[pg[m]] |= tabs[m]
print("PGStore methods per declaring file:", collections.Counter(pg.values()).most_common(52))
