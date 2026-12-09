"""Size of the layer-0 package `factory` that the plan's phase 1 creates, from the declaration graph (dg-*.tsv)
and packages.tsv, under the plan's layer table. usage: factorysize.py <dir>"""
import collections, csv, sys
d = sys.argv[1].rstrip('/') + '/'
rows = lambda f: [r for r in csv.reader(open(d + f), delimiter='\t', quoting=csv.QUOTE_NONE)]
pk = {r[0]: r[1] for r in rows('packages.tsv')}
LAYER = {}
for i, ps in enumerate(['misc', 'forge kube objects metrics store', 'projects routines chain freeze roll messenger upkeep intake agentdoc',
                        'session proofs gates planning ladder', 'workflow digest']):
    for p in ps.split(): LAYER[p] = i
D = {}
for i, f, kind, own, name, a, b, ext in rows('dg-decls.tsv'):
    D.setdefault(i, dict(file=f, kind=kind, own=own, lines=0, ext=set()))
    D[i]['lines'] += int(b) - int(a) + 1; D[i]['ext'] |= set(x for x in ext.split(',') if x)
E = collections.defaultdict(set); S = collections.defaultdict(set); R = collections.defaultdict(set)
for a, b, w in rows('dg-edges.tsv'):
    if a in D and b in D:
        E[a].add(b); R[b].add(a)
        if w == 'sig': S[a].add(b)
P = lambda i: pk[D[i]['file']]
IO = ('github.com/jackc', 'database/sql', 'net', 'net/http', 'os', 'os/exec', 'k8s.io', 'go.temporal.io', 'github.com/aws', 'github.com/minio', 'context', 'io', 'sync', 'time.Now')
io = lambda i: any(e == x or e.startswith(x + '/') for e in D[i]['ext'] for x in IO)
data = lambda i: D[i]['kind'] in ('type', 'const')

def run(label, crosses):
    T = {b for a in D for b in E[a] if data(b) and crosses(P(a), P(b))}
    seed = len(T)
    todo = list(T)
    while todo:
        for n in S[todo.pop()]:
            if data(n) and n not in T: T.add(n); todo.append(n)
    types = {t for t in T if D[t]['kind'] == 'type'}
    meths = {i for i in D if D[i]['kind'] == 'method' and D[i]['own'] in types}
    # movable: greatest fixpoint over funcs, methods, vars
    cand = {i for i in D if D[i]['kind'] in ('func', 'var') or i in meths}
    cand = {i for i in cand if not io(i)}
    while True:
        bad = {i for i in cand if any(n not in T and n not in cand for n in E[i]) or (D[i]['kind'] == 'method' and i not in meths)}
        if not bad: break
        cand -= bad
    stuck = meths - cand
    L = lambda s: sum(D[i]['lines'] for i in s)
    print('== %s' % label)
    print('   data seeds %d; with the types and constants their declarations need: %d types (%d lines), %d constants (%d lines)' % (
        seed, len(types), L(types), len(T) - len(types), L(T - types)))
    print('   methods on those types: %d (%d lines); movable as they are (no I/O, reach only moved code): %d (%d lines); must be rewritten or the type cannot move: %d (%d lines)' % (
        len(meths), L(meths), len(meths & cand), L(meths & cand), len(stuck), L(stuck)))
    c = collections.Counter(D[i]['own'] for i in stuck)
    print('   types with methods that cannot move with them: %d; largest: %s' % (len(c), c.most_common(14)))
    print('   candidate packages the moved types and constants come out of:', collections.Counter(P(t) for t in T).most_common(22))
    files = collections.Counter(D[t]['file'] for t in T)
    print('   files they come out of: %d of 227' % len(files))
    run.stuck = set(c)
    return T

up = run('upward by the layer table', lambda a, b: LAYER[b] > LAYER[a])
open(d + 'factory-set.txt', 'w').write('\n'.join('%s\t%s\t%s' % (t, D[t]['file'], 'service' if t in run.stuck else 'plain') for t in sorted(up)))
both = run('upward or sideways (the rule "imports only lower layers")', lambda a, b: a != b and LAYER[b] >= LAYER[a])
two = collections.defaultdict(set)
for a in D:
    for b in E[a]:
        if data(b) and P(a) != P(b): two[b].add(P(a))
run('phase 1 as worded: used by two or more candidate packages (owner counted)', None) if False else None
T2 = {b for b, s in two.items() if len(s | {P(b)}) >= 2}
print('== data used from another candidate package (phase 1 wording): %d types and constants' % len(T2))

# How many of the upward-referenced types and constants have one lowest user (they could move down to it, not to factory)?
users = collections.defaultdict(set)
for a in D:
    for b_ in E[a]:
        if data(b_): users[b_].add(P(a))
one = shared = 0; sl = ol = 0
for t in up:
    us = users[t] | {P(t)}
    low = min(LAYER[p] for p in us)
    lows = [p for p in us if LAYER[p] == low]
    if len(lows) == 1: one += 1; ol += D[t]['lines']
    else: shared += 1; sl += D[t]['lines']
print('== of the %d types and constants referenced upward: %d (%d lines) have one lowest user package and could move down to it; %d (%d lines) are used by two packages of the lowest layer and need a base package' % (len(up), one, ol, shared, sl))
