# Review of plan-modules-and-tests-2026-12-09.md

Reviewed on 2026-12-09 against code main `9e0ed3ef1` (15 commits after `3e3b97c7c`, 40 files of
`internal/factoryd` changed). All scripts and their outputs are in `/tmp/claude-1000/plan-review/`.
Section 5 of this file lists them.

## 1. Verdict

The plan is not fit to carry out as written. Its direction holds: packages by contract, external
tests, the store on Postgres, and reads that show tests. Its numbers reproduce. Four parts fail as
written and must change before phase 0 starts:

1. The move recipe cannot move 245 of 289 test files "unchanged except for imports".
2. The mutation score cannot prove a test rewrite, and the audit rule built on it deletes tests
   that have worth.
3. The "tested by" read cannot be computed as described. It finds 27% to 45% of the tests in Go
   and none in the common TypeScript test style.
4. The layer table, the measured table and the proofs of the move disagree with each other.

The cut of the run engine into six packages is the costly part and has the weakest evidence. I
propose a stop point before it.

## 2. Findings

Ordered by how much each one changes the plan. "Measured" marks what I ran. "Inferred" marks what
I conclude from reading.

### 2.1 Fault: the test files cannot move with the package (sections 5 and 6)

**The plan says:** pull request 1, step 7: "Move the package's test files with it, unchanged except
for imports." Its proof: "The diff of a test file holds imports and qualifiers only."

**What is wrong:** a Go package cannot import a `_test.go` file of another package. The tests of
`internal/factoryd` share their helpers through such files.

**Measured** (`testcoupling.py`, output `testcoupling-main.txt`):

- 289 test files have a candidate package. 245 of them (193,523 of 204,004 test lines) cannot
  move with a diff of imports and qualifiers.
- 225 use a helper that a test file of another candidate package declares. The most used:
  `tasks` (100 files), `fakeStore` (83), `fakeObjectStore` (81), `newFakeStore` (66),
  `execActivity` (47), `newFakeKube` (39), `fakeWorkflows` (35), `fakeLiteLLM` (33).
- 143 use a private name of another candidate package. 116 touch `Runner`, which the same pull
  request cuts.
- If every fake of `kube`, `forge`, `objects` and `metrics` were importable, 243 files stay
  blocked. Phase 2 does not solve it.
- The first packages are hit too: `objects` 0 of 3 files movable as they are, `kube` 2 of 12,
  `forge` 0 of 12.

**Inferred:** `fakeStore` implements `Store` and lives until phase 5. Until then no moved package
can reach it. An internal test of a moved package also cannot import a helper package that
imports `factoryd`, because that is an import cycle. So each moved test either converts to an
external test and loses its private reach in pull request 1, or gets rewritten. Both break the
proof "no test was changed". The plan also does not say what happens to `Store`, `PGStore` and
`fakeStore` when a package's 10 to 161 `PGStore` methods leave: `PGStore` then no longer
implements `Store`, and the tests of packages still in `factoryd` that seed data through the
fake lose those methods.

**Proposed change:** choose one of these and write it into section 5.

- Rebuild a package's tests in place first, while they still compile in `factoryd`: off
  `fakeStore`, off `Runner`, on exported names. Then the move is a real `git mv`, and the proof
  "imports and qualifiers only" holds. This is closer to the order of 2026-12-07 that decision 2
  reverses.
- Or add an interim importable package after phase 1 that holds `fakeStore` and the shared
  helpers and imports only `factory`. Name it as interim and delete it in phase 5.

In both cases add one paragraph per phase: which methods leave `Store` and `fakeStore`, and which
tests of other packages change with them.

### 2.2 Fault: the mutation score is not a proof, and the audit rule deletes on it (decision 5, section 5, phase 6)

**The plan says:** "The mutation score of a package after its test rewrite is not lower than
before." Phase 6: "A test that detects no mutant that another test misses is a finding. The card
deletes the tests."

**Measured**, with `go-gremlins/gremlins` v0.8.0 on `internal/policy` (8,884 lines, suite of 2 s),
output `gremlins-policy.json`:

- 1,405 mutants. 1,184 killed, 3 lived, 112 not covered, 218 not viable, 1 timed out.
- The tool reports "test efficacy" 99.75%. That is 1,184 / (1,184 + 3). The 112 mutants that no
  test covers are left out. Delete the only test of a function and its mutants move from killed
  to not covered. The score stays or rises.
- One mutant timed out. A score at the margin moves with machine load.
- Cost: 5 min 27 s wall with 8 workers, 88 CPU minutes. That is 3.8 CPU seconds per mutant for a
  suite of 2 s.
- The JSON output names no test per mutant. The audit needs its own driver, as section 8 expects.
- The tool does not build with the repository's Go 1.26.12 ("requires go >= 1.27.0"). An image
  that runs it needs the binary baked in.

**Measured**, the places the five default mutators change, counted per function of
`internal/factoryd` (`mutpoints/main.go`, `mutpoints.py`, output `mutpoints-main.txt`. The count
for `policy` is 1,464 against 1,405 by the tool, so the counter is close):

- About 22,900 mutation points in `internal/factoryd`.
- 1,190 of 5,045 functions (23%) have no mutation point. No test of these can kill a mutant.
- 195 of 567 `PGStore` methods (34%) have none. 54% of the points in `PGStore` methods compare
  with `nil`: any test that calls the method once kills them.
- No mutator changes SQL text. 426 functions hold SQL. 576 call sites run it.

**What follows:**

- A ratio lets a rewrite trade tests: lose ten kills, gain ten others, same score.
- A store test that proves a `WHERE` clause kills no mutant that a plain call does not kill. By
  the phase 6 rule it is a finding and the card deletes it. The same holds for the 10 migration
  tests, the replay tests, tests of prompt text and wiring, and the proof tests of plans
  (`proof_*_test.go`), which the criteria gate reads. This is a guard on a thing the measure
  cannot see.
- Two tests that kill the same mutants are both "a test that detects no mutant that another test
  misses". The rule as worded deletes both.
- "Each run takes one package in turn" needs a cursor. "The routine holds no list between runs"
  forbids it.

**Proposed change:**

- Replace the ratio by a set rule: every mutant that the old tests killed, the new tests kill.
  Count over all viable mutants, covered or not.
- In phase 0, measure per package what share of its functions the mutators see. Use mutation
  data as proof only where they see the code. For a store package, the proof of a rewrite is
  that the same queries run with the same assertions.
- In the audit, a mutation finding is a candidate, not a deletion. State which tests the audit
  never proposes: proof tests of plans, migration tests, replay tests.
- Say where the audit runs and what it costs. A package of 1,900 mutants with a suite of 30 s
  needs about 17 CPU hours (inferred from 3.8 s plus the suite time per mutant). The `check`
  job of the code project has 2 CPUs.
- Check in phase 0 that parallel mutant workers do not share one test database. `schematest`
  names the database by the caller's directory. I did not check how the tool places its workers.

### 2.3 Fault: "tested by" cannot be computed as section 7 describes

**The plan says:** `uses` ends with "one line per `Test` function that reaches the symbol through
test code". Its example: "`execActivity` serves 54 test files, so a direct caller list misses
them." End state: "A coding session finds the tests of a place with one read."

**Measured**, the plan's own definition computed twice for the functions and methods of
`internal/factoryd`: once from the type checker (`refs.tsv`, `same.tsv`) and once from the
references `internal/codemap` holds (`cmrefs/main.go` dumps them, `testedby.py` compares, output
`testedby-main.txt`):

| References used | Symbols with an answer, of 1,874 | Pairs found, of 17,049 | Wrong pairs |
|---|---|---|---|
| codemap, exact matches | 653 | 4,552 (27%) | 112 |
| codemap, with matches by name | 1,119 | 7,626 (45%) | 1,538 |

- 1,194 of the 1,221 symbols with no answer are methods. `codemap` resolves a method call only
  on the method's own receiver or when the name is unique in the tree
  (`internal/codemap/refs.go`, the function `link`). A test calls `r.Method()` on a variable.
- `PGStore.Task`: 42 tests by the type checker, 0 by `codemap` (`onesym.py`).
- The plan's own example fails with both engines. `execActivity` passes a name constant.
  `Runner.Merge` runs in 30 `execActivity` call sites of 8 test files. The static answer is 0
  tests. `codemap uses Runner.Merge` prints "used by 0". 38 of the 53 activities that tests run
  through `execActivity` have no test file that names the method (236 of 466 call sites).
- TypeScript: a function called inside `it(...)` in a `.test.ts` file gets no test caller,
  because the callback is no declaration (`ts-sample/`, run with the built `codemap`). There is
  also no `Test` function to list. Python: `from price import total` in `test_price.py` gave no
  test caller either in my sample.
- Cost is no problem: `codemap uses` takes 1.2 s wall on the whole code repository.

**What follows:** a block that omits half of the tests tells the session that none exists. The
session then writes a new one. That works against the first aim.

**Proposed change:**

- Build change 2 first (`outline` of a directory lists its test files). It is exact in every
  language and it is what the package tree needs.
- Before building "tested by", set a recall it must reach on this repository and measure it with
  `testedby.py`. Below the bar, do not ship the block.
- Change the tests so the answer is static: in pull request 2 a test calls the exported method,
  not `execActivity` with a name. Then the direct caller list is right for activities.
- Scope the claim to Go in the plan text, or say what the block holds for TypeScript.
- Use the replay of card #2621 (master plan, phase 5) to measure whether a session finds the
  tests.

### 2.4 Fault: the layer table, the measured table and the move proofs disagree (section 3, section 5)

**The plan says:** "a package imports only packages of a lower layer", "The compiler enforces the
first two", and the table "lowest layer first" with "Up refs".

**Measured:**

- The measured table is not in the order of the layer table. `measure.py` orders by a greedy
  rule. It puts `store` above `projects`, `routines`, `chain`, `freeze`, `roll`, `messenger` and
  `upkeep`. It puts `agentdoc` above `proofs` and `session`, and `workflow` below `planning` and
  `ladder`. The layer table and the phases say the opposite.
- In the order of the phases (`order.py`, output `order-main.txt`) `planning` has 248 upward names
  (99 behaviour), not 72 (30). `workflow` has 30 (13), not 218 (80). The total of behaviour is 883,
  close to the plan's 910.
- By the layer table (`layers.py`, output `layers-main.txt`), 655 behaviour names point to a higher
  layer and 524 to a package of the same layer. The rule as written forbids both: 1,179, not 910.
  Package pairs of one layer use each other in both directions, for example `gates` and `session`
  (38 and 14 names), `gates` and `proofs` (16 and 36), `gates` and `planning` (20 and 23).
- After a move, `measure.py` no longer sees the package, because it reads only files directly in
  `internal/factoryd`. I moved the `kube` files in a copy of the data (`sim/`): it prints
  `kube 0 0 0 0 0 0`. The proof "prints 0 upward references" cannot fail.

**Inferred:** the Go compiler refuses an import cycle. It does not refuse a layer 2 package that
imports a layer 3 package without a cycle. So nothing enforces the layers.

**Proposed change:** drop the layer numbers as a rule and keep "no cycle", which `go build`
proves. Or keep the layers and name the check that measures them. Print the table in the order
of the phases. Remove the `measure.py` line from the proof of pull request 1, or make the tool
read the new package directories.

### 2.5 Risk: the base package `factory` is larger and less mechanical than phase 1 says

**The plan says:** "This is one large mechanical pull request: 2,047 upward references are data."
Decision 1: "Vertical packages, not layers by kind."

**Measured** (`declgraph/main.go`, `factorysize.py`, `phase1size.py`, `datakind.py`,
`exports.py`):

- The types and constants referenced upward, with what their declarations need: 378 types
  (6,678 lines) and 289 constants.
- 59 of the 378 types have methods that cannot move with them, because the methods do I/O or
  call code that stays: `Runner`, `taskRun`, `Forgejo`, `ChainPoller`, `Registrar`, `Imager`,
  `Supervisor`, `Timeline` and 51 more. A Go type and its methods live in one package. These
  need an interface or a rewrite. They are counted as "data" in the plan.
- The 608 plain types and constants are named at 29,125 places in 654 files (16,290 in the test
  files of `internal/factoryd`, 4,501 in other packages).
- 565 of the 667 names have one lowest package that uses them. They can live there. Only 102
  (2,150 lines) are used by two packages of the lowest layer and need a base package.
- The cut makes 1,240 private names public (399 functions, 293 methods, 78 types, 187 constants,
  61 variables, 222 fields) at 5,657 places.
- The declarations that move also use `internal/policy` (15), `internal/harness`,
  `internal/manual` and `internal/answers`. "Imports no package of this module except the small
  text helpers" does not hold.

**What follows:** `factory` is a layer by kind, which decision 1 rejects. Every card that adds a
field edits the one package that all others import, so the test selection of
`scripts/affected-packages.sh` picks every package for it.

**Proposed change:** move a type to the lowest package that uses it. Keep `factory` for the about
100 names that two low packages share. Count the 59 types with the calls, not with the data. Add
to the plan the number of names that become public, and decide whether a name that only tests use
from outside is allowed. The `refs` tool can list such names, as it lists the 92 `Pg*` names
today.

### 2.6 Risk: the cut of the run engine has the weakest evidence and the highest cost (section 2, phase 4)

**The plan says:** "it splits along natural lines".

**Measured** (`natural.py`, `altcut.py`, `cards.py`):

- 285 of the 444 calls between `Runner` methods of two files cross a candidate package (64%, the
  plan's own number). With package labels shuffled among the same files it is 90% on average.
  The cut is better than chance, and most calls still cross it.
- Inside the run engine 54% of the behaviour references between two files cross one of the six
  packages.
- With `session`, `proofs`, `gates`, `planning`, `ladder` and `workflow` as one package, 552
  upward behaviour names remain, not 883. The six-way cut costs 331 inversions.
- The last 600 merges on main: 315 change Go files of `internal/factoryd`. 217 change the run
  engine. 86 of those stay in one of its six packages, 50 change two, 81 change three or more.
  `gates` and `workflow` change together in 43% of the merges that change either.
- The factory's own cards are smaller: 97 merges, median 1 candidate package, 67% in one or
  none, 6% in four or more. This supports the cut for agent cards.
- The files that most merges change: `activities.go` 77, `runner.go` 75, `store.go` 69,
  `plan.go` 60, `workflow.go` 58. The plan dissolves the first three. `workflow.go` and
  `workflow_stages.go` stay: 7,490 lines, the type `taskRun` with 207 methods. The plan does not
  name `taskRun`. 21 of its methods sit in `plan.go` and `deps.go`, which the map gives to
  `planning`. They must move to `workflow`, or the type cannot compile.

**Inferred:** each upward call "becomes an interface that the lower package declares". The coding
guide says "No abstraction with one use". The source conversation asks for "fewer, deeper modules"
and warns against interfaces made for tests. Several hundred one-use interfaces go against both.
The plan's reason "It cannot work beside another card, because both touch the same package" has
no number: git merges by file, and the code project runs 4 cards at once today.

**Proposed change:** make the end of phase 3 a stop point. At that point 69,000 of 135,000 lines
are in packages and the run engine is one package. Then measure merge collisions, CI time and
session context on real cards, and decide the cut of the engine on that. Add a plan for `taskRun`
or say that it stays.

### 2.7 Risk: what the running system needs and the plan does not name

- **A CI job goes silent.** `.forgejo/workflows/ci.yml` line 255 runs seven tests by name in
  `./internal/factoryd/`. Four are in `agentdocloop_test.go` (`agentdoc`), three in
  `opencode_record_test.go` (`session`). After the move `go test -run` matches nothing, prints
  "no tests to run" and exits 0. This job guards the opencode pin. Batch A item 4 of the master
  plan edits the same step.
- **Open plans.** A plan stores a suite, which is a package path, with each proof
  (`criteria.go`, `prover.go`, `holdout.go`). The criteria gate reports "ran no test of its name"
  when the test moved. A move needs: no open plan with a proof in the moving package.
- **The public evidence page.** `docs/evidence.md` cites 63 files under `internal/factoryd/` and
  15 under `internal/console/`. `launch/site/evidence.js` fails on a missing path. Each phase
  needs the update the project rules ask for. `docs/manual/` in the code repository names
  `internal/factoryd` 17 times, and agents read it through the `manual` tool.
- **Temporal.** 124 `ExecuteActivity` calls pass a name constant directly, and the others I
  read (they wrap the context first) pass one too. `RegisterActivities` registers by name. The
  workflow registrations I read in `cmd/factoryd/main.go` carry a fixed name. So step 6 holds
  for names. It says nothing about arguments. A retried activity gets the
  arguments its history holds. Add: a move changes no activity signature. The replay tests read
  `testdata/devserver-*.json`, which are recorded under stub activities. The README there says no
  live history is kept. Before phases 4 and 5, export the histories of the open workflows and
  replay them. 52 `GetVersion` calls sit in the workflow code that phase 5 moves.
- **Shared tables.** By the SQL text (`tables.py`, a search by pattern), 9 tables are written by
  two or more candidate packages and 23 are read or written by two or more. `tasks` is written
  by 7 and touched by 16. 46 transaction starts sit in 20 files. "Each owns its tables" needs a
  rule for a transaction over the tables of two packages. The migrations stay in one directory
  in `internal/schema`.
- **Other importers.** `acceptance` has 5,852 references to `internal/factoryd` names (81 to
  `Runner`, 192 to the store types), `internal/facefixtures` 4,411, `internal/console` 27,291,
  `cmd/factoryd` 1,159. The plan names none of the first two. `cmd/agent-worker`, which runs in
  the sandbox, needs 21 names from `pushrules.go`, `opencode.go`, `runner.go` and `repomap.go`.
  A small package for that contract keeps the run engine out of the sandbox binary.
- **Time and intake.** The plan has no estimate. 21 packages are 42 pull requests, plus phase 1
  and the console. 181 test files call private code of their own package, so pull request 2
  rewrites tests in most files. Intake stays closed for that time, or agent cards meet the
  moves. Say which, and for how long.

### 2.8 Risk: the cost of Postgres tests, and the fakes of phase 2 (section 4, section 3)

**Measured**, the plan's command on main `9e0ed3ef1`, Postgres 17 in a container, no race detector
(`testtimes.py`, output `testtimes-main.txt`): `factoryd` 288 s, `pg` 70 s. The 345 Postgres tests
sum to 34 s, median 50 ms. The plan's numbers reproduce.

- The plan multiplies a median by a count: 2,340 x 40 ms = 94 s. A sum follows the mean. The mean
  of the 345 is 99 ms. The 410 tests in `internal/factoryd/pg` have a mean of 172 ms and are not
  in the plan's figure.
- The fastest Postgres test takes 30 ms. That is the fixed cost per test, so the floor is about
  70 s. The upper figure by the mean is about 230 s. The plan's 94 s is inside this range but
  near its low end.
- "A test on the fake takes under 10 ms" is the median. The fake tests take 222 s in sum. 5% of
  them hold 87% of that time.
- A new database with all 221 migrations costs 0.3 s. 21 packages are no problem.
- In CI the suite of `internal/factoryd` takes 683 s with the race detector on 2 CPUs
  (cicd-speed, cause 6). That is 2.4 times the workstation. The speed plan wins every conflict
  and says the test step is what remains after batch A. This plan adds to it and sets no limit.

**Proposed change:** state a budget for the test step in CI and what happens when a package
passes it. Measure the first converted package in CI with the race detector before the others
follow.

**The fakes of phase 2** get "a contract suite [that] runs against the fake and against the real
thing, so the fake has a proof". CI has no Forgejo, no Kubernetes and no S3. The two tests that
need a real Forgejo skip in CI (`seed_forgejo_test.go:36`, `register_forgejo_test.go:19`). So
the real side of each suite does not run in CI, and the fake has the same standing as
`fakeStore` today. Say where the real side runs, or drop the claim.

### 2.9 Improvement: the trial, and work the aims do not need

- **The trial package tests little of the recipe.** `objects` has 0 `Runner` methods, 2 `PGStore`
  methods, no `Pg*` name and no use of `fakeStore`. `kube` has 0 and 10. Add a small package that
  has all parts: `routines` (1,628 lines, 5 `Runner` methods, 20 `PGStore` methods, 0 of 5 test
  files movable as they are). The limit "finish `objects` in under 10 minutes" says nothing
  about a package of 12,000 lines.
- **Fuzz targets.** The repository has no `func Fuzz` today. Pull request 2 mixes three changes
  under one score: external tests, tables, fuzz. A fuzz target needs an invariant per state
  machine, and "the old examples that found a bug" is recorded nowhere. Take it out of pull
  request 2 and decide it alone.
- **The `ts-go` template rule** (phase 6 item 2). The template's own
  `internal/server/server_test.go` declares `package server`. The rule turns the checks of
  every template project red until its tests convert. Wait until the rule has run on the code
  repository for some weeks.
- **`internal/console`** is "measured in size only". Give it its own plan after phase 5.
- **A ban on every internal test** makes a pure private helper public or tests it through a
  wired entry point. The second is not the minimal test. The source conversation keeps "one file
  per source file" for parsers and algorithms. Consider the rule for packages with I/O only.

## 3. What I checked and found sound

- The recipe of section 9 runs as written (step 3 took 47 s). At main `9e0ed3ef1` its numbers
  move by a few: `Runner` 744 methods, 4,856 tests, 2,341 on the fake, 576 shared helpers,
  4,230 exported names. Every figure of section 2 that I compared reproduces.
- The test times of section 4 and section 9 reproduce (288 s and 70 s against 283 s and 68 s).
- The memory proof can fail and can pass. With an empty build cache under 1,500 MiB the test
  build of `internal/factoryd` is killed, the one of `internal/console` fails, the one of
  `internal/gateway` passes, with 32 and with 2 processes.
- Activities and workflows are registered and called by fixed names, so a move of an activity
  does not break a running workflow by its name.
- `schematest` gives each package directory its own database. The cost per database is 0.3 s.
- Decision 4 fits the code: about 30 narrow store interfaces exist, and 444 of 567 `PGStore`
  methods already sit beside their user.
- All 92 `Pg*` names sit in three candidate packages: `ladder` 48, `session` 23, `workflow` 21.
- The claims about `uses` and `outline` today are right: test callers sort last, and `outline`
  prints "tests left out".
- Decision 6 holds: I found no step that adds a prompt rule.
- The audit acts on new evidence, so it is no second fork by itself. The fault is in its
  measure, finding 2.2.

## 4. What I did not verify

- A mutation run on a package of `internal/factoryd`. The tool's dry run on it failed in my
  setup, because its coverage run had no database address. My count of mutation points is my own
  counter, checked against the tool on `policy` only.
- The cost of Postgres tests with the race detector, and any run on the CI runner.
- The share of tests that read stored data at all. The plan's 2,340 counts tests that build the
  fake, used or not.
- Transactions over the tables of two packages. `tables.py` matches table names in SQL text by
  pattern and can miss or add some.
- `factorysize.py` decides "does I/O" by the imports a method uses. It is a close estimate, not
  a proof per type.
- The recall of "tested by" after the split. My figure is for `internal/factoryd` as it is
  today. The Python and TypeScript result is from one small sample each.
- `go-mutesting`, the second candidate tool.
- `internal/console` beyond its size, and the design documents beyond the parts I cite.
- Whether a plan is open today with a proof in `internal/factoryd`.

## 5. Scripts and outputs

All under `/tmp/claude-1000/plan-review/`. `out-main/` holds `refs.tsv`, `same.tsv`, `decls.tsv`
from the plan's `refs` tool at `9e0ed3ef1`, and the data my tools wrote.

| Script | What it measures | Output |
|---|---|---|
| `layers.py`, `order.py` | upward references by the layer table and by the phase order | `layers-main.txt`, `order-main.txt` |
| `testcoupling.py` | what stops a test file from moving unchanged | `testcoupling-main.txt` |
| `cmrefs/main.go`, `testedby.py`, `onesym.py` | "tested by" from `codemap` against the type checker | `testedby-main.txt`, `onesym-main.txt` |
| `declgraph/main.go`, `factorysize.py`, `phase1size.py`, `datakind.py` | size and content of `factory` | `factorysize-main.txt`, `phase1size-main.txt`, `datakind-main.txt` |
| `exports.py` | private names the cut makes public | `exports-main.txt` |
| `natural.py`, `altcut.py`, `cards.py` | the cut against chance, a coarser cut, merges per package | `natural-main.txt`, `altcut-main.txt`, `cards-main.txt` |
| `mutpoints/main.go`, `mutpoints.py` | places the default mutators change | `mutpoints-main.txt` |
| `testtimes.py` | test times by store | `testtimes-main.txt`, from `gotest-factoryd-2.json` |
| `tables.py` | tables by candidate package | `tables-main.txt` |
| `gremlins-policy.json`, `gremlins-policy.log` | the mutation run on `internal/policy` | |
| `ts-sample/` | the TypeScript and Python sample for `uses` | |

`cmrefs/main.go` imports an internal package. Build it inside a copy of the code repository under
`cmd/`. `gotest-factoryd.json` is a first run under load. Use `gotest-factoryd-2.json`.
