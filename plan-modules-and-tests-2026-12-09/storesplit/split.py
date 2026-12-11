"""split.py <code repository> <packages.tsv> [--write]

Moves every method of PGStore in internal/factoryd to the store type of its part, text
unchanged. A file's part is its line in packages.tsv (the measure's candidate package), else
its file prefix; the console's files are the console's. The part `store` has the base,
`storeBase`, which holds the pool, the event bus and the seal key; every other part gets
`<part>Store` over `*storeBase`, declared above its first method. PGStore becomes the sum: the
base, TryLockCase, and one pointer per part's store; newPGStore builds it.

Three rules beyond the map:
- The cases' SQL (ladder_cases*.go) is the base's: every part reads the cases, and the event
  insert derives a case's rows in its own transaction.
- UnnamedOpenPlans is the gates' (its one caller names plans) and calls the gates' PlanClosed.
- A part whose SQL calls another part's exported SQL embeds that part's store: the console and
  the digest read the queue and the chain, the digest the plans, messenger the chain.

Without --write it prints the map.
"""
import collections, os, re, sys

root, tsv = sys.argv[1], sys.argv[2]
write = '--write' in sys.argv
pkg = {}
for line in open(tsv):
    f, p = line.split('\t')[:2]
    pkg[os.path.basename(f)] = p

base = 'storeBase'
decl = re.compile(r'^func \(s \*PGStore\) ', re.M)
part_of, files_of = {}, collections.defaultdict(list)
for f in sorted(os.listdir(os.path.join(root, 'internal/factoryd'))):
    if not f.endswith('.go') or f.endswith('_test.go'):
        continue
    src = open(os.path.join(root, 'internal/factoryd', f)).read()
    if not decl.search(src):
        continue
    part = 'console' if f.startswith('console_') else pkg.get(f) or f.split('_')[0][:-3]
    if f.startswith('ladder_cases'):
        part = 'store'
    part_of[f] = part
    files_of[part].append(f)

types = {p: (base if p == 'store' else p + 'Store') for p in files_of}
parts = sorted(p for p in files_of if p != 'store')
for f, p in sorted(part_of.items()):
    print('%-38s -> %s' % (f, types[p]))
print('methods by part:', {p: sum(open(os.path.join(root, 'internal/factoryd', f)).read().count('\nfunc (s *PGStore) ') for f in fs) for p, fs in sorted(files_of.items())})
if not write:
    sys.exit(0)

dir_ = os.path.join(root, 'internal/factoryd')
for f, p in part_of.items():
    path = os.path.join(dir_, f)
    src = open(path).read()
    open(path, 'w').write(decl.sub('func (s *%s) ' % types[p], src))

uses = {'console': ['chain', 'workflow'], 'digest': ['planning', 'workflow'], 'messenger': ['chain']}
# a part comes after every part its store embeds
order = []
while len(order) < len(parts):
    for p in parts:
        if p not in order and all(u in order for u in uses.get(p, [])):
            order.append(p)

# each part's store type sits above its first method
for p in parts:
    f = files_of[p][0]
    path = os.path.join(dir_, f)
    lines = open(path).read().split('\n')
    i = next(n for n, l in enumerate(lines) if l.startswith('func (s *%s) ' % types[p]))
    while i > 0 and lines[i - 1].startswith('//'):
        i -= 1
    embeds = ['*%s' % base] + ['*%s' % types[u] for u in uses.get(p, [])]
    lines[i:i] = ['// %s is the %s part\'s store: its SQL on the base\'s pool.' % (types[p], p),
                  'type %s struct{ %s }' % (types[p], '; '.join(embeds)), '']
    open(path, 'w').write('\n'.join(lines))

# UnnamedOpenPlans is the gates': its text moves to the gates' first file
src = open(os.path.join(dir_, 'store.go')).read()
m = re.search(r'(?m)^// UnnamedOpenPlans are the open plans.*?\nfunc \(s \*storeBase\) UnnamedOpenPlans\(.*?\n}\n', src, re.S)
assert m, 'UnnamedOpenPlans not found'
method = m.group(0).replace('func (s *storeBase) UnnamedOpenPlans(', 'func (s *%s) UnnamedOpenPlans(' % types['gates'], 1)
open(os.path.join(dir_, 'store.go'), 'w').write(src[:m.start()] + src[m.end():])
gp = os.path.join(dir_, files_of['gates'][0])
open(gp, 'a').write('\n' + method)

# the base and the sum
path = os.path.join(dir_, 'store.go')
src = open(path).read()
old = src[src.index('// PGStore is the Postgres task store, pgx/v5 in stdlib mode.\ntype PGStore struct {'):src.index('\tsealKey atomic.Pointer[[]byte]\n}\n') + len('\tsealKey atomic.Pointer[[]byte]\n}\n')]
new = '''// storeBase is what every part's store holds: the pool, the event bus and
// the seal key, with the SQL of the kernel's tables. PGStore is the sum of
// the parts' stores over one base.
type storeBase struct {
	db  *sql.DB
	bus *EventBus
	// TryLockCase takes the lock Act holds while it answers a case, which the heal
	// takes before it ends one, and answers false when Act holds it; main sets it
	// from the Runner. Nil takes none.
	TryLockCase func(id int64) (unlock func(), ok bool)
	// SelfRepository is the factory's own repository (owner/name), the
	// project whose deploys are its rolls; main sets it from the project
	// file that lists factoryd's namespace.
	SelfRepository string
	// sealKey is the key the mirror tokens are sealed under, the console
	// session key (CONSOLE_SESSION_KEY), set once by SetSealKey before
	// factoryd serves; nil: no mirror token may be written or read. It
	// sits behind an atomic pointer, so SetSealKey's write never races a
	// seal's or an open's read of it.
	sealKey atomic.Pointer[[]byte]
}

// PGStore is the Postgres task store, pgx/v5 in stdlib mode: the base's
// store and every part's store over it, so a caller that holds the sum
// reaches every method through the embedded stores. A part's own code holds
// its store alone.
type PGStore struct {
	*storeBase
%s}

// newPGStore sums every part's store over base.
func newPGStore(base *storeBase) *PGStore {
	s := &PGStore{storeBase: base}
%s	return s
}
''' % ('\n'.join('\t*%s' % types[p] for p in order) + '\n',
       '\n'.join('\ts.%s = &%s{storeBase: base%s}' % (types[p], types[p], ''.join(', %s: s.%s' % (types[u], types[u]) for u in uses.get(p, []))) for p in order) + '\n')
assert src.count(old) == 1
src = src.replace(old, new)
assert src.count('s := &PGStore{db: db}') == 1 and src.count('return &PGStore{db: db}, nil') == 1
src = src.replace('s := &PGStore{db: db}', 's := newPGStore(&storeBase{db: db})')
src = src.replace('return &PGStore{db: db}, nil', 'return newPGStore(&storeBase{db: db}), nil')
open(path, 'w').write(src)
