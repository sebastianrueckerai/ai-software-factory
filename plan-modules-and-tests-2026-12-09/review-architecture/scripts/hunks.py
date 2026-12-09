#!/usr/bin/env python3
"""For one file: which enclosing declarations the merged units of out/churn.tsv changed.
Usage: hunks.py <path> [top]. Counts units per declaration named in git's hunk headers."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, collections, re, subprocess, sys
path = sys.argv[1]; top = int(sys.argv[2]) if len(sys.argv) > 2 else 15
hdr = re.compile(r'^@@ [^@]+ @@ ?(.*)$')
units = [sha for sha, f in csv.reader(open('out/churn.tsv'), delimiter='\t') if f == path]
c = collections.Counter()
for sha in units:
    out = subprocess.run(['git', '-C', 'code', 'diff', '-U0', sha + '^1', sha, '--', path], capture_output=True, text=True).stdout
    seen = set()
    for line in out.splitlines():
        m = hdr.match(line)
        if m: seen.add(re.sub(r'\(ctx.*|\{.*', '', m.group(1)).strip()[:70] or '(top of file)')
    for s in seen: c[s] += 1
print(path, "units:", len(units), "| distinct declarations changed:", len(c))
for k, n in c.most_common(top): print(f"  {n}\t{k}")
