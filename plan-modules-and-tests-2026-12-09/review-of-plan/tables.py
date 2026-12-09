"""Which candidate packages name which database table in SQL text of production code (internal/factoryd).
A table counts for a file when a string literal of the file names it after FROM, JOIN, INTO, UPDATE or DELETE FROM.
usage: tables.py <checkout> <dir with packages.tsv>"""
import collections, csv, os, re, sys
root, d = sys.argv[1].rstrip('/') + '/internal/factoryd/', sys.argv[2].rstrip('/') + '/'
pk = {r[0]: r[1] for r in csv.reader(open(d + 'packages.tsv'), delimiter='\t')}
mig = ''
for dp, _, fs in os.walk(root + '../schema/migrations/factoryd'):
    for f in fs: mig += open(os.path.join(dp, f)).read()
tables = set(re.findall(r'(?i)create table (?:if not exists )?([a-z_]+)', mig)) - {'t'}
rd = collections.defaultdict(set); wr = collections.defaultdict(set); joins = collections.Counter(); multi = collections.Counter()
for f in sorted(os.listdir(root)):
    if not f.endswith('.go') or f.endswith('_test.go'): continue
    src = open(root + f).read()
    for lit in re.findall(r'`([^`]*)`', src):
        if not re.search(r'(?i)\b(select|insert|update|delete)\b', lit): continue
        r_ = {t for t in re.findall(r'(?i)\b(?:from|join)\s+([a-z_]+)', lit) if t in tables}
        w_ = {t for t in re.findall(r'(?i)\b(?:into|update|delete\s+from)\s+([a-z_]+)', lit) if t in tables}
        for t in r_: rd[t].add(pk[f])
        for t in w_: wr[t].add(pk[f])
        if len(r_ | w_) > 1: multi[pk[f]] += 1; joins[tuple(sorted(r_ | w_))] += 1
print('tables: %d; named in SQL of internal/factoryd: %d' % (len(tables), len(set(rd) | set(wr))))
w2 = {t: s for t, s in wr.items() if len(s) > 1}
print('tables written by two or more candidate packages: %d' % len(w2))
for t, s in sorted(w2.items(), key=lambda x: -len(x[1])): print('   %-20s %s' % (t, ' '.join(sorted(s))))
r2 = {t: rd[t] | wr[t] for t in set(rd) | set(wr) if len(rd[t] | wr[t]) > 1}
print('tables read or written by two or more candidate packages: %d' % len(r2))
for t, s in sorted(r2.items(), key=lambda x: -len(x[1]))[:14]: print('   %-20s %d: %s' % (t, len(s), ' '.join(sorted(s))))
own = {}
for t in set(rd) | set(wr):
    c = collections.Counter()
    for p in wr[t]: c[p] += 2
    for p in rd[t]: c[p] += 1
print('SQL statements that name two or more tables: %d; by package: %s' % (sum(multi.values()), multi.most_common(8)))
