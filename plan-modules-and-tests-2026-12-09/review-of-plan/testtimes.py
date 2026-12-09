"""Test times by the store a test reaches. Joins go test -json (top-level tests of internal/factoryd) with
teststores.tsv from measure.py. usage: testtimes.py <go test json> <teststores.tsv>"""
import collections, json, statistics, sys
store = dict(l.rstrip('\n').split('\t') for l in open(sys.argv[2]))
el = {}; res = collections.Counter(); pkgel = {}
for line in open(sys.argv[1]):
    try: e = json.loads(line)
    except ValueError: continue
    if e.get('Action') in ('pass', 'fail', 'skip'):
        if 'Test' not in e: pkgel[e['Package'].split('/')[-1]] = (e['Action'], e.get('Elapsed')); continue
        if '/' in e['Test']: continue
        res[(e['Package'].split('/')[-1], e['Action'])] += 1
        if e['Package'].endswith('/factoryd') and e['Action'] == 'pass': el[e['Test']] = e.get('Elapsed', 0)
        if e['Package'].endswith('/pg') and e['Action'] == 'pass': el['pg:' + e['Test']] = e.get('Elapsed', 0)
print('packages:', pkgel); print('results:', dict(res))
def show(label, xs):
    xs = sorted(xs)
    if not xs: return
    print('%-34s n %5d  sum %7.1f s  mean %6.1f ms  median %5.0f ms  p90 %6.0f ms  max %6.1f s' % (label, len(xs), sum(xs), 1000 * sum(xs) / len(xs), 1000 * statistics.median(xs), 1000 * xs[int(len(xs) * .9)], xs[-1]))
for k in ('postgres', 'fake', 'none'):
    show('factoryd, reaches ' + k, [v for t, v in el.items() if store.get(t) == k])
show('factoryd/pg (all on Postgres)', [v for t, v in el.items() if t.startswith('pg:')])
pg = [v for t, v in el.items() if store.get(t) == 'postgres'] + [v for t, v in el.items() if t.startswith('pg:')]
show('every Postgres test, both packages', pg)
fk = [v for t, v in el.items() if store.get(t) == 'fake']
n = len(fk)
print('2,340-test move, by the plan (median x count): %.0f s; by the mean of the 345: %.0f s; by the mean of all Postgres tests: %.0f s; the fake tests take %.0f s today' % (
    n * statistics.median([v for t, v in el.items() if store.get(t) == 'postgres']), n * statistics.mean([v for t, v in el.items() if store.get(t) == 'postgres']), n * statistics.mean(pg), sum(fk)))
p = sorted(v for t, v in el.items() if store.get(t) == 'postgres')
print('factoryd Postgres tests: fastest %.0f ms, p10 %.0f ms, p25 %.0f ms' % (1000 * p[0], 1000 * p[len(p) // 10], 1000 * p[len(p) // 4]))
f = sorted(fk)
print('fake tests: share under 10 ms %.0f%%; the slowest 5%% hold %.0f%% of their time' % (100 * sum(v < .01 for v in f) / len(f), 100 * sum(f[int(len(f) * .95):]) / sum(f)))
