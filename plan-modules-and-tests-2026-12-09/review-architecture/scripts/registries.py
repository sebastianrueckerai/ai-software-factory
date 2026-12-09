#!/usr/bin/env python3
"""How many merged units (out/churn.tsv) changed one of the central registry declarations,
and how often two units both changed the same one. Uses git's hunk headers."""
import os; os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import csv, collections, itertools, re, subprocess
REG = {
 'internal/factoryd/store.go': ['type Store interface', 'type Task struct', 'const taskColumns'],
 'internal/factoryd/activities.go': ['func (r *Runner) RegisterActivities'],
 'internal/factoryd/workflow.go': ['const (', 'type taskRun struct'],
 'internal/factoryd/runner.go': ['type Runner struct', 'type RunnerConfig struct'],
 'cmd/factoryd/main.go': ['func main()'],
 'internal/console/console.go': ['type Config struct', 'func New(cfg Config)'],
 'internal/console/chat_tools.go': ['func init()', 'var tools = []chatTool'],
 'internal/factoryd/cases.go': ['const (', 'var caseKinds'],
 'internal/factoryd/kinds.go': ['func CardSources', 'func CaseKinds'],
}
hdr = re.compile(r'^@@ [^@]+ @@ ?(.*)$')
units = collections.defaultdict(set); allu = set()
for sha, f in csv.reader(open('out/churn.tsv'), delimiter='\t'):
    if f.endswith('.go'): allu.add(sha)
    if f in REG: units[sha].add(f)
hit = collections.defaultdict(set)
for sha, fs in units.items():
    for f in fs:
        out = subprocess.run(['git', '-C', 'code', 'diff', '-U0', sha + '^1', sha, '--', f], capture_output=True, text=True).stdout
        for line in out.splitlines():
            m = hdr.match(line)
            if not m: continue
            for d in REG[f]:
                if m.group(1).startswith(d): hit[sha].add(f.split('/')[-1] + ': ' + d)
n = len(allu)
c = collections.Counter(d for v in hit.values() for d in v)
print(f"units touching Go: {n}; units that changed at least one registry declaration: {len(hit)} ({100*len(hit)/n:.0f}%)")
for d, k in c.most_common(): print(f"  {k}\t{100*k/n:.0f}%\t{d}")
sets = [hit.get(s, set()) for s in allu]
pairs = coll = 0
for a, b in itertools.combinations(sets, 2):
    pairs += 1; coll += bool(a & b)
print(f"pairs of units that changed the same registry declaration: {100*coll/pairs:.1f}%")
