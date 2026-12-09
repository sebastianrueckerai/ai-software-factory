"""Size of the phase 1 pull request: the reference sites that need the qualifier `factory.` when the types and
constants referenced upward (layer table, with what their declarations need; written by factorysize.py to
factory-set.txt) move to the base package. usage: phase1size.py <dir>"""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
T = {l.split('\t')[0]: l.split('\t')[1] for l in open(d + 'factory-set.txt').read().split('\n') if l.split('\t')[2] == 'plain' or len(sys.argv) > 2}
P_ = 'internal/factoryd/'
sites = collections.Counter(); files = collections.defaultdict(set)
for fr, encl, to, pkg, owner, name, kind in rows('refs.tsv') + rows('same.tsv'):
    if to.startswith(P_) and kind in ('type', 'const') and T.get(name) == to[len(P_):]:
        grp = ('test, ' if fr.endswith('_test.go') else 'production, ') + ('internal/factoryd' if fr.startswith(P_) and '/' not in fr[len(P_):] else 'other packages')
        sites[grp] += 1; files[grp].add(fr)
print('types and constants that move: %d' % len(T))
for g in sorted(sites): print('  %-36s sites %6d in %4d files' % (g, sites[g], len(files[g])))
print('  total sites %d in %d files' % (sum(sites.values()), len(set().union(*files.values()))))
