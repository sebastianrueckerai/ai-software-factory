#!/usr/bin/env python3
"""Use of a struct's fields and methods. Usage: fields.py <pkg> <Type>
Per field: number of the type's own methods that read it, number of production files that read it."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, sys, collections
pkg, typ = sys.argv[1], sys.argv[2]
fm = collections.defaultdict(set); ff = collections.defaultdict(set)
mm = collections.defaultdict(set)
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_test'] == 'true' or r['to_pkg'] != pkg or r['to_recv'] != typ: continue
    if r['to_kind'] == 'field':
        ff[r['to_name']].add(r['from_file'])
        if r['from_decl'].startswith(typ + '.'): fm[r['to_name']].add(r['from_decl'])
    elif r['to_kind'] == 'method':
        mm[r['to_name']].add(r['from_file'])
print("field\tmethods_using\tfiles_using")
for f in sorted(ff, key=lambda f: -len(fm[f])):
    print(f"{f}\t{len(fm[f])}\t{len(ff[f])}")
