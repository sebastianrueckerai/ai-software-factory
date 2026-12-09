#!/usr/bin/env python3
"""File-level reference graph inside one package (production files only).
Usage: filegraph.py <pkg>   e.g. internal/factoryd
Reads out/refs.tsv. Prints edge counts, strongly connected components, fan-in/out."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, sys, collections
pkg = sys.argv[1]
edges = collections.Counter()
files = set()
for r in csv.DictReader(open('out/files.tsv'), delimiter='\t'):
    if r['pkg'] == pkg and r['test'] == 'false':
        files.add(r['file'])
for r in csv.DictReader(open('out/refs.tsv'), delimiter='\t', quoting=csv.QUOTE_NONE):
    if r['from_pkg'] != pkg or r['to_pkg'] != pkg: continue
    if r['from_test'] == 'true' or r['to_file'].endswith('_test.go'): continue
    if r['from_file'] == r['to_file']: continue
    edges[(r['from_file'], r['to_file'])] += int(r['count'])
adj = collections.defaultdict(set)
for (a, b) in edges: adj[a].add(b)
# Tarjan
sys.setrecursionlimit(100000)
idx = {}; low = {}; st = []; on = set(); sccs = []; n = [0]
def sc(v):
    idx[v] = low[v] = n[0]; n[0] += 1; st.append(v); on.add(v)
    for w in adj[v]:
        if w not in idx:
            sc(w); low[v] = min(low[v], low[w])
        elif w in on:
            low[v] = min(low[v], idx[w])
    if low[v] == idx[v]:
        c = []
        while True:
            w = st.pop(); on.discard(w); c.append(w)
            if w == v: break
        sccs.append(c)
for f in sorted(files):
    if f not in idx: sc(f)
sizes = sorted((len(c) for c in sccs), reverse=True)
print(f"package {pkg}: {len(files)} production files, {len(edges)} file-to-file edges, {sum(edges.values())} references")
print("largest SCC sizes:", sizes[:5], "| files in SCCs of size 1:", sizes.count(1))
fin = collections.Counter(); fout = collections.Counter()
for (a, b) in edges: fout[a] += 1; fin[b] += 1
short = lambda f: f.split('/')[-1]
print("top fan-in  (files that reference it):", [(short(f), c) for f, c in fin.most_common(12)])
print("top fan-out (files it references):   ", [(short(f), c) for f, c in fout.most_common(12)])
import statistics
print("median fan-out:", statistics.median([fout[f] for f in files]), "median fan-in:", statistics.median([fin[f] for f in files]))
big = max(sccs, key=len)
print("files outside the largest SCC:", sorted(short(f) for f in files if f not in big))
