#!/usr/bin/env python3
"""For a type: per production file holding its methods, the number of methods, their lines,
and which of the type's fields those methods read. Usage: runnerfiles.py <pkg> <Type>"""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, sys, collections
pkg, typ = sys.argv[1], sys.argv[2]
mfile = {}; mlines = collections.Counter(); mcount = collections.Counter()
for r in csv.DictReader(open('out/funcs.tsv'), delimiter='\t'):
    if r['pkg'] == pkg and r['recv'] == typ and not r['file'].endswith('_test.go'):
        mfile[r['name']] = r['file']; mlines[r['file']] += int(r['lines']); mcount[r['file']] += 1
fields = collections.defaultdict(set); mcalls = collections.defaultdict(set)
nofield = collections.defaultdict(set); used = collections.defaultdict(set)
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_test'] == 'true' or r['to_pkg'] != pkg or r['to_recv'] != typ: continue
    if not r['from_decl'].startswith(typ + '.'): continue
    m = r['from_decl'].split('.', 1)[1]
    if r['to_kind'] == 'field':
        fields[r['from_file']].add(r['to_name']); used[m].add(r['to_name'])
    elif r['to_kind'] == 'method' and mfile.get(r['to_name']) != r['from_file']:
        mcalls[r['from_file']].add(r['to_name'])
print("file\tmethods\tlines\tfields_read\tother_file_methods_called\tfields")
for f in sorted(mcount, key=lambda f: -mlines[f]):
    print(f"{f.split('/')[-1]}\t{mcount[f]}\t{mlines[f]}\t{len(fields[f])}\t{len(mcalls[f])}\t{','.join(sorted(fields[f]))}")
nf = [m for m in mfile if not used[m]]
print(f"# methods reading no field directly: {len(nf)} of {len(mfile)}")
one = [m for m in mfile if used[m] and used[m] <= {'store'}]
print(f"# methods reading only .store: {len(one)}")
two = [m for m in mfile if used[m] and used[m] <= {'store','forgejo'}]
print(f"# methods reading only .store/.forgejo: {len(two)}")
