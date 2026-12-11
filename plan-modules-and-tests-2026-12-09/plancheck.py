"""plancheck.py REPO PART [BASE]: the list of a part and its test files name each other.

Reads REPO/docs/tests/PART.md and the test files of REPO/internal/PART. A rig file ends in
rig_test.go and needs no row. A row may name an old test that still stands in
REPO/internal/factoryd. A list that started after its suite was merged names the suite's earlier
files in one line that begins with "Before the list:"; such a file needs no row. With BASE (a
commit), a test file added since BASE must be named by a row.

Prints the counts and every mismatch. Exits 1 on a mismatch.
"""
import os
import re
import subprocess
import sys

repo, part = sys.argv[1], sys.argv[2]
base = sys.argv[3] if len(sys.argv) > 3 else None
lines = open(os.path.join(repo, 'docs', 'tests', part + '.md')).read().split('\n')
rows = [l for l in lines if l.startswith('|') and not re.match(r'^\|[-: |]+\|$', l)
        and 'entry point' not in l.split('|')[1].lower()]
named = set(re.findall(r'\b([\w-]+_test\.go)\b', '\n'.join(rows)))
before = set()
for l in lines:
    if l.lower().startswith('before the list:'):
        before |= set(re.findall(r'\b([\w-]+_test\.go)\b', l))
folder = os.path.join(repo, 'internal', part)
files = {f for f in os.listdir(folder) if f.endswith('_test.go')} if os.path.isdir(folder) else set()
rigs = {f for f in files if f.endswith('rig_test.go')}
kept = {f for f in named if os.path.exists(os.path.join(repo, 'internal', 'factoryd', f))}
unnamed = sorted(files - named - rigs - before)
absent = sorted(named - files - kept)
stray = sorted(before - files)
added = set()
if base:
    out = subprocess.run(['git', '-C', repo, 'diff', '--name-only', '--diff-filter=A', base, '--',
                          'internal/' + part], capture_output=True, text=True).stdout
    added = {os.path.basename(p) for p in out.split() if p.endswith('_test.go')}
unrowed = sorted(added - named - rigs)
print('rows: %d, test files: %d, named by a row: %d, before the list: %d, rigs: %d, added since base: %d'
      % (len(rows), len(files), len(files & named), len(files & before), len(rigs), len(added)))
for f in unnamed:
    print('a test file no row names:', f)
for f in absent:
    print('a row names a file that is not there:', f)
for f in stray:
    print('named before the list but not in the part:', f)
for f in unrowed:
    print('a file added since the base that no row names:', f)
for f in sorted(kept):
    print('held by an old test in internal/factoryd:', f)
sys.exit(1 if unnamed or absent or stray or unrowed else 0)
