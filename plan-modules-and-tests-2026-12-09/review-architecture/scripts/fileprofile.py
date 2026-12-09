#!/usr/bin/env python3
"""Per production file of a package: lines, methods by receiver, free funcs, types declared.
Usage: fileprofile.py <pkg>"""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, sys, collections
pkg = sys.argv[1]
lines = {}
for r in csv.DictReader(open('out/files.tsv'), delimiter='\t'):
    if r['pkg'] == pkg and r['test'] == 'false': lines[r['file']] = int(r['lines'])
recv = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open('out/funcs.tsv'), delimiter='\t'):
    if r['file'] in lines: recv[r['file']][r['recv'] or '(func)'] += 1
types = collections.defaultdict(list)
for r in csv.DictReader(open('out/types.tsv'), delimiter='\t'):
    if r['decl_file'] in lines: types[r['decl_file']].append(r['type'])
for f in sorted(lines):
    rc = ' '.join(f"{k}:{v}" for k, v in recv[f].most_common(6))
    print(f"{f.split('/')[-1]}\t{lines[f]}\t{rc}\t{','.join(types[f][:8])}{'…' if len(types[f])>8 else ''}")
