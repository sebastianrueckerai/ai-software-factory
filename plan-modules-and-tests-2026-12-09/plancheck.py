"""plancheck.py REPO PART: the list of a part and its test files name each other.

Reads REPO/docs/tests/PART.md and the test files of REPO/internal/PART. Prints the test files
no row names, the file names a row names that are not there, and the rig files, which belong
to the rows that use them. A row may name an old test that stays in internal/factoryd. Exits 1
when a file and the list do not match.
"""
import os
import re
import sys

repo, part = sys.argv[1], sys.argv[2]
doc = open(os.path.join(repo, 'docs', 'tests', part + '.md')).read()
rows = [l for l in doc.split('\n') if l.startswith('|') and not re.match(r'^\|[-: |]+\|$', l)
        and 'entry point' not in l.split('|')[1].lower()]
named = set(re.findall(r'\b([\w-]+_test\.go)\b', doc))
folder = os.path.join(repo, 'internal', part)
files = {f for f in os.listdir(folder) if f.endswith('_test.go')} if os.path.isdir(folder) else set()
rigs = {f for f in files if f.endswith('rig_test.go')}
kept = {f for f in named if os.path.exists(os.path.join(repo, 'internal', 'factoryd', f))}
unnamed = sorted(files - named - rigs)
absent = sorted(named - files - kept)
print('rows: %d, test files: %d, named by a row: %d, rigs: %d' % (len(rows), len(files), len(files & named), len(rigs)))
for f in unnamed:
    print('a test file no row names:', f)
for f in absent:
    print('a row names a file that is not there:', f)
for f in sorted(kept):
    print('held by an old test in internal/factoryd:', f)
sys.exit(1 if unnamed or absent else 0)
