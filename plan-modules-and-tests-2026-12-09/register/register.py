"""register.py <code repository> [--write]

Gives every part its Temporal activities. The map RegisterActivities holds today splits by
the part that defines each method: each part gets `activities()` in its own file, and
RegisterActivities ranges over the sum. The entries do not change.

Without --write it prints the map.
"""
import collections, os, re, sys

root = sys.argv[1]
write = '--write' in sys.argv
dir_ = os.path.join(root, 'internal/factoryd')
path = os.path.join(dir_, 'workflow_activities.go')
src = open(path).read()
start = src.index('func (r *Runner) RegisterActivities')
entries = re.findall(r'(Activity\w+):\s+r\.(\w+),', src[start:])

# The parts of the Runner are the types assemble builds on its base; a method's part is the
# one of them that declares it.
assemble_src = open(os.path.join(dir_, 'runner.go')).read()
parts = dict(re.findall(r'^\tb\.(\w+) = &(\w+)\{b\}$', assemble_src, re.M))
declared = set()
for f in sorted(os.listdir(dir_)):
    if f.endswith('.go') and not f.endswith('_test.go'):
        declared |= set(re.findall(r'^func \(\w+ \*(\w+)\) (\w+)\(', open(os.path.join(dir_, f)).read(), re.M))
by = collections.defaultdict(list)
for const, meth in entries:
    owners = [field for field, typ in parts.items() if (typ, meth) in declared]
    assert len(owners) == 1, (const, meth, owners)
    by[owners[0]].append((const, meth))
order = [p for p in ('flow', 'gates', 'upkeep', 'planning', 'ladder', 'session', 'roll', 'proofs', 'routines') if p in by]
assert set(by) == set(order), set(by) ^ set(order)
print('entries:', len(entries), 'by part:', {p: len(by[p]) for p in order})
if not write:
    sys.exit(0)

end = src.index('\n}\n', start) + 3
COPY = 'maps.Copy(all, b.%s.activities())'
new_head = (
    'func (r *Runner) RegisterActivities(w interface {\n'
    '\tRegisterActivityWithOptions(a any, options activity.RegisterOptions)\n'
    '}) {\n'
    '\tbase := r.runnerBase\n'
    '\tif base == nil {\n'
    '\t\tbase = assemble(&runnerBase{}).runnerBase\n'
    '\t}\n'
    '\tfor name, fn := range base.activities() {\n'
    '\t\tw.RegisterActivityWithOptions(fn, activity.RegisterOptions{Name: name})\n'
    '\t}\n'
    '}\n'
    '\n'
    "// activities are every part's activities by name: each part lists its own.\n"
    'func (b *runnerBase) activities() map[string]any {\n'
    '\tall := make(map[string]any, %d)\n' % len(entries) +
    ''.join('\t' + COPY % p + '\n' for p in order) +
    '\treturn all\n'
    '}\n')
src = src[:start] + new_head + src[end:]
if '\n\t"maps"\n' not in src[:start]:
    src = src.replace('import (\n', 'import (\n\t"maps"\n', 1)
open(path, 'w').write(src)

# Each part's activities sit in <part>_activities.go, the workflow part's in the file that
# already holds RegisterActivities.
for p in order:
    text = ['', '',
            "// activities are the %s part's Temporal activities by name: RegisterActivities sums them." % ('workflow' if p == 'flow' else p),
            'func (p *%s) activities() map[string]any {' % parts[p],
            '\treturn map[string]any{']
    width = max(len(c) for c, _ in by[p])
    text += ['\t\t%s: %sp.%s,' % (c, ' ' * (width - len(c)), m) for c, m in by[p]]
    text += ['\t}', '}']
    if p == 'flow':
        open(path, 'a').write('\n'.join(text) + '\n')
    else:
        home = os.path.join(dir_, p + '_activities.go')
        assert not os.path.exists(home), home
        open(home, 'w').write('package factoryd\n' + '\n'.join(text) + '\n')
