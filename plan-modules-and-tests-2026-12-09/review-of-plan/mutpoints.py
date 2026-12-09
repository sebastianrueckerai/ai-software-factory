"""Reads mutpoints.tsv: where the default mutators of gremlins find nothing to change.
usage: mutpoints.py <mutpoints.tsv> [packages.tsv]"""
import collections, csv, sys
rows = [r for r in csv.reader(open(sys.argv[1]), delimiter='\t', quoting=csv.QUOTE_NONE)]
R = [(f, o, n, int(l), int(p), int(c), int(s), int(q), int(z)) for f, o, n, l, p, c, s, q, z in rows]
def show(label, rs):
    if not rs: return
    z = [r for r in rs if r[4] == 0]
    cond_only = sum(r[4] for r in rs)
    print('%-44s funcs %5d lines %6d | no mutation point: %5d funcs (%2d%%), %6d lines (%2d%%), holding %5d calls of %5d (%2d%%) | points %5d, one per %.1f lines, %2d%% of them a comparison with nil' % (
        label, len(rs), sum(r[3] for r in rs), len(z), 100 * len(z) / len(rs), sum(r[3] for r in z), 100 * sum(r[3] for r in z) / sum(r[3] for r in rs),
        sum(r[5] for r in z), sum(r[5] for r in rs), 100 * sum(r[5] for r in z) / max(sum(r[5] for r in rs), 1), cond_only, sum(r[3] for r in rs) / max(cond_only, 1), 100 * sum(r[8] for r in rs) / max(cond_only, 1)))
show('all functions and methods', R)
show('methods of PGStore', [r for r in R if r[1] == 'PGStore'])
show('functions that hold SQL text', [r for r in R if r[7]])
show('methods of Runner', [r for r in R if r[1] == 'Runner'])
show('methods of taskRun (workflow code)', [r for r in R if r[1] == 'taskRun'])
show('methods of Forgejo', [r for r in R if r[1] == 'Forgejo'])
if len(sys.argv) > 2:
    pk = {r[0]: r[1] for r in csv.reader(open(sys.argv[2]), delimiter='\t')}
    for p in sorted(set(pk.values()) - {'-'}):
        show('package ' + p, [r for r in R if pk.get(r[0]) == p])
