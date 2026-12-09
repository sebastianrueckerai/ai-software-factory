# Plan, 2026-12-09: packages by contract in the code repository, and the tests under them

For a fresh session. Read this file top to bottom before the first step.

**End state:** `internal/factoryd` and `internal/console` are no longer one package each.
Every contract of the factory has one package that owns its types, its logic, its SQL, its
fake and its tests. Every test compiles against exported names only. A coding session finds
the tests of a place with one read. A routine removes tests that prove nothing new, on
measured evidence.

**Why:** a card today works inside one package of 135,571 lines with 207,285 test lines. It
cannot see which test owns a behaviour, so it writes a new one. It cannot work beside another
card, because both touch the same package. Small packages with one owner each let the factory
divide the work: one card, one package, one set of tests.

All numbers are from code main `3e3b97c7c`. Section 9 holds the recipe that makes them again.

## 1. Decisions this plan takes

Each one is a choice with another possible answer. Say so if one is wrong, before phase 1
starts.

1. **Vertical packages, not layers by kind.** A package owns one contract with everything it
   needs: types, logic, SQL, fake and tests. There is no shared `store` package for every
   table and no shared `fakes` package.
2. **The split and the pruning are one pass.** The decision of 2026-12-07 was "pruning first,
   the split last", and the split waited for a week of reservation data. This plan changes
   both. The split now has a second reason, test ownership, so it no longer waits for that
   data. The memory limit stays as a proof per package: its test build compiles under
   1,500 MiB. The pruning happens per package, right after its move, with a measure.
3. **Every test is an external test.** A test file beside production code declares
   `package x_test`. The compiler then refuses a test that reaches a private name. There is
   no `export_test.go`. A test that needs a seam (a clock, a sleep) uses the same constructor
   argument that production wiring uses. `check` refuses an internal test file once the last
   one is gone (phase 6).
4. **The big `Store` interface and `fakeStore` go.** Each package declares the narrow store
   it needs and owns the SQL behind it. Section 4 holds the measured reason.
5. **A test rewrite is proven by mutation score, not by reading.** Mutation analysis changes
   the code in small ways and counts how many changes the tests detect. The score of a
   package after its test rewrite is not lower than before.
6. **No rule goes into a prompt.** The structure, the compiler, `check` and two read tools
   carry all of it. The test block of the coding guide stays as decided.

## 2. What the review measured

| Fact | Value |
|---|---|
| `internal/factoryd`, production code | 227 files, 135,571 lines |
| `internal/factoryd`, tests | 323 files, 207,285 lines |
| Methods of the type `Runner` | 743, in 80 files |
| Methods of the type `PGStore` | 567, in 51 files |
| Methods of the interface `Store` | 248 |
| Methods of `fakeStore`, the hand-written second store | 351 |
| Test functions in `internal/factoryd` | 4,848 |
| Of them reach the fake store, Postgres, both (through test code) | 2,340, 345, 6 |
| Types with methods defined in test files | 298, with 1,126 methods |
| Test helpers that another test file uses | 575 |
| `Pg*` names that production code exports only for moved tests | 92 |
| Exported names, and those another package's production code uses | 4,227 and 1,432 |
| Test files with an external test package, whole repository | 9 of 687 |
| `internal/console` | 34,729 lines, 64,890 test lines, type `Console` with 446 methods |

**The `Runner` is one object for the whole run engine, and it splits along natural lines.**
Its methods call each other 856 times. Other production code calls them 51 times. Of its 59
fields, 38 serve one file each: they are the private state of a part that never got its own
type. Only nine fields are shared: `store`, `cfg`, `forgejo`, `timeline`, `Scrub`, `objects`,
`kube`, `Routines` and `supervisor`. Eight helper methods are called from six files or more
(`task`, `record`, `Clock`, `untrusted`, `scrub`, `callModel`, `tripFacts`, `pinnedVersion`).
Without them, 444 calls run between `Runner` methods of two files, and 285 of those cross a
candidate package.

**Most references that point the wrong way are data.** With the 227 files assigned to 21
candidate packages, 7,774 references cross a package and 2,957 point from a lower package to a
higher one. 2,047 of those are types, constants and fields. They go away when the shared
types move to one base package. 910 are calls and variables. Those are the real work.

**The fake store is a second store with no proof.** 2,340 test functions reach `fakeStore`
and 345 reach Postgres. Six reach both. No test shows that the 351 methods of the fake behave
as the 567 methods of the real store do. Most of the 2,340 get the fake through a helper that
builds a whole `Runner`, whether the test reads stored data or not.

**The first split moved tests, not a boundary.** `internal/factoryd/pg` holds 433 lines of
aliases and 19,382 test lines. To let those tests compile, production code exports 92 `Pg*`
names that hand out private state, such as `PgSetObjects`. This plan removes all 92.

## 3. The target structure

The module keeps flat packages under `internal/`. Five layers, and a package imports only
packages of a lower layer.

| Layer | Packages | What they hold |
|---|---|---|
| 0 | `factory` | The shared words: `Task`, `Repo`, `Project`, `Event`, `Case`, `Plan` and their constants and pure functions. No I/O. Imports no package of this module except the small text helpers. |
| 1 | `forge`, `kube`, `objects`, `metrics`, `store` | One package per outside system: Forgejo and GitHub, Kubernetes, S3, telemetry. `store` holds the pool and the rows every package reads: tasks, sessions, events, the timeline. |
| 2 | `projects`, `routines`, `chain`, `freeze`, `roll`, `messenger`, `upkeep`, `intake`, `agentdoc` | One package per part of the factory that works beside the run engine. Each owns its tables. |
| 3 | `session`, `proofs`, `gates`, `planning`, `ladder` | The run engine, cut out of `Runner`. Each is a type with the dependencies it uses, and it owns its activities. |
| 4 | `workflow`, `digest` | The Temporal workflow, which calls activities by name, and the read models of the console. |
| top | `factoryd`, `console` | `factoryd` builds every part and registers the activities. Nothing else stays in it. |

The measured first cut, lowest layer first. "Up refs" are references from this package to a
package above it, which a Go package cannot have. [packages.tsv](plan-modules-and-tests-2026-12-09/packages.tsv)
names the candidate package of every file.

| Package | Files | Lines | Test files | Test lines | Up refs | Of them calls |
|---|---|---|---|---|---|---|
| `objects` | 3 | 510 | 3 | 568 | 7 | 4 |
| `kube` | 9 | 3,224 | 12 | 4,357 | 66 | 4 |
| `metrics` | 6 | 3,448 | 7 | 4,002 | 78 | 9 |
| `forge` | 6 | 4,331 | 12 | 4,832 | 81 | 26 |
| `projects` | 7 | 4,797 | 11 | 7,018 | 72 | 19 |
| `routines` | 5 | 1,628 | 5 | 2,658 | 106 | 36 |
| `chain` | 6 | 4,581 | 8 | 7,796 | 121 | 36 |
| `freeze` | 7 | 3,237 | 8 | 7,001 | 160 | 47 |
| `roll` | 12 | 6,348 | 13 | 11,308 | 197 | 78 |
| `messenger` | 10 | 5,146 | 13 | 6,954 | 197 | 52 |
| `upkeep` | 14 | 7,036 | 13 | 9,052 | 197 | 55 |
| `store` | 12 | 6,577 | 26 | 15,224 | 200 | 76 |
| `intake` | 7 | 4,987 | 10 | 8,539 | 141 | 58 |
| `proofs` | 5 | 3,161 | 5 | 3,065 | 192 | 62 |
| `session` | 21 | 12,314 | 25 | 23,701 | 212 | 74 |
| `agentdoc` | 10 | 4,307 | 11 | 3,565 | 254 | 40 |
| `gates` | 21 | 12,810 | 25 | 20,580 | 279 | 80 |
| `workflow` | 11 | 14,684 | 27 | 27,200 | 218 | 80 |
| `planning` | 10 | 9,046 | 17 | 17,398 | 72 | 30 |
| `ladder` | 25 | 13,990 | 26 | 13,686 | 107 | 44 |
| `digest` | 17 | 9,339 | 11 | 5,118 | 0 | 0 |

The map is a first cut, not a decision on every file. The seeds are in
[seeds.txt](plan-modules-and-tests-2026-12-09/seeds.txt), and every other file joined the
package it shares most names with. A step that finds a file in the wrong package moves its
seed line and measures again. `workflow` holds `activities.go` today, which is the entry point
of every part: its 74 methods go to the packages they serve.

Rules of the structure. The compiler enforces the first two after the split.

- **Imports point down.** A package imports only lower layers. An import cycle does not compile.
- **Tests see exports.** A reach into private code does not compile.
- **One fake per contract,** in the owner's test package `<name>test`, as `internal/schema/schematest`
  is today: `kubetest`, `forgetest`, `objectstest`. A contract suite in that package runs
  against the fake and against the real thing, so the fake has a proof.

## 4. The store

The store goes vertical, as decision 4 says.

- `PGStore` has 123 methods in `store.go` and 444 in 50 files of the parts they serve
  (`chat.go` 54, `cases.go` 25, `chainpoll.go` 23). The SQL already sits beside its user.
  Each part's methods move onto that package's own store type over the shared pool.
- 27 narrow store interfaces exist today (`ChainStore`, `RollerStore`, `WakeStore`). The
  newer parts already declare what they need. The run engine does the same after its cut.
  No file calls more than 42 of the 248 methods of `Store`.
- With no `Store` interface, `fakeStore` has nothing to implement. Its 351 methods go.
- A package's store tests run on Postgres through `schematest`, which gives each test
  package its own database.
- A logic test gets only the dependencies its package's type takes. After the cut of
  `Runner`, a test of a gate that reads no stored data builds no store.
- A logic test that needs stored data uses the package's real store on Postgres. Measured on
  the workstation without `-race`: a test on Postgres takes 40 ms at the median (345 tests,
  32 s in sum), and a test on the fake takes under 10 ms. If all 2,340 tests moved to
  Postgres, the suite would get about 94 s of test time, spread over 21 packages that run in
  parallel. Pull request 2 records the package's test time before and after, so the real cost
  is known per package.

## 5. How one package leaves `internal/factoryd`

One package is two pull requests. The first moves it. The second rebuilds its tests.

### Pull request 1: the move

1. Run `measure.py <checkout> <package>`. It lists every reference that points up.
2. Remove each upward reference.
   - A type, constant or field moves to `factory`, with its pure methods.
   - A function that belongs lower moves to the lower package.
   - A real call upward becomes an interface that the lower package declares, or a function
     argument. `factoryd` passes the higher part in.
3. Cut the package out of `Runner`. Its methods become methods of the package's own type.
   That type takes only the dependencies its methods use. A field that one file used moves
   with it. Each shared helper goes to its owner once: `task` to `store`, `record` to the
   timeline, `Clock` to an injected clock, `scrub` to `redact`, `callModel` to the model
   client.
4. Cut the package out of `PGStore`, as section 4 says.
5. Move the files with `git mv`. Change every caller. Leave no alias and no forwarding
   function in `factoryd`.
6. Register the package's activities in `factoryd` under the same name constants. The
   workflow calls an activity by its name, so a workflow that runs during the roll continues.
7. Move the package's test files with it, unchanged except for imports. Delete the `Pg*`
   names of this package and move its tests out of `internal/factoryd/pg`.

Proof of pull request 1:

- `measure.py` prints 0 upward references for the package.
- `go build ./... && go vet ./...` pass, and `go test -race` passes for the package and for
  every package that imports it.
- No test was deleted or changed in what it asserts. The diff of a test file holds imports
  and qualifiers only.
- The test build compiles under the memory limit, with an empty build cache:
  `systemd-run --user --scope -q -p MemoryMax=1500M -p MemorySwapMax=0 go test -c -o /dev/null ./internal/<package>/`.

### Pull request 2: the tests

1. Measure the mutation score of the package with its tests as they are. Record the score,
   the test count, the test lines and the test time.
2. Make every test file external. A test that does not compile any more reached private
   code. Rewrite it through the exported entry point. If an entry point test already detects
   the same mutants, delete it.
3. A test that needs several packages wired together moves up to `factoryd`. A test stays in
   the lowest package that owns the behaviour it asserts.
4. Fold a family of example tests on one function into one table. Where the examples list
   states or operation orders of a state machine, replace the family with one fuzz target
   (`func Fuzz`, standard library) that checks the invariant, and keep the old examples that
   found a bug as its seed corpus. Candidates, to confirm at each package: the spend rails in
   `freeze`, the roller in `roll`, the rooms in `session`, dependency holds in `planning`,
   the card's states in `workflow`.
5. Move the package's fake to `<name>test` and write its contract suite, if another package
   uses the fake. Delete every other copy.
6. Measure again.

Proof of pull request 2:

- The mutation score is not lower than in step 1.
- No test file of the package declares the package's own name.
- The record of step 1 and step 6 goes into the pull request text: score, tests, test lines
  and the package's test time, before and after.

A fuzz target runs its seed corpus in every `go test` run, so the gate stays deterministic.
The search for new inputs runs in the audit routine of phase 6.

## 6. The phases

Start after batch C of the master plan landed, because batches B and C change the same
files. Close intake as the master plan's working rules say. Stack the pull requests of one
phase and wait for CI once per phase, not once per package.

### Phase 0. Tools and the trial

1. Add the two reads of section 7 to `uses` and `outline`.
2. Choose the mutation tool on a trial. Candidates: `go-gremlins/gremlins` and a maintained
   fork of `go-mutesting`. Both are open source. The trial package is `objects` (510 lines).
   The tool must run under the test database, give one result per mutant, and finish
   `objects` in under 10 minutes on the workstation.
3. Run both pull requests of section 5 for `objects`. This step tests the recipe itself.
   Correct section 5 in this file where it did not hold.

### Phase 1. The shared words

Create `factory`. Move the types, constants and pure functions that two or more candidate
packages use. This is one large mechanical pull request: 2,047 upward references are data.
Proof: `factory` imports no package of layer 1 or above, and `measure.py` counts only calls
among the upward references.

### Phase 2. The outside systems and the store

`kube`, `metrics`, `forge`, then `store` with the rows every package reads. Each gets its
fake in `<name>test` with a contract suite, because every higher package uses these four in
tests: `fakeKube` has 35 methods, and `fakeObjectStore` is used from 86 test files.

### Phase 3. The parts beside the run engine

`projects`, `routines`, `chain`, `freeze`, `roll`, `messenger`, `upkeep`, `intake`,
`agentdoc`, in this order. Few of their methods sit on `Runner` (`roll` 32, `upkeep` 65, the
others 13 or fewer), so these moves are mostly store cuts.

### Phase 4. The run engine

`proofs`, `session`, `gates`, `planning`, `ladder`. This is the cut of `Runner`: 504 of its
743 methods sit in these five. Do `activities.go` first: give each of its 74 methods to the
package it serves. After `ladder`, the type `Runner` is gone.

### Phase 5. The top

`workflow` and `digest` move. `factoryd` keeps only the wiring. `internal/factoryd/pg` is
gone, and so are `Store`, `fakeStore` and every `Pg*` name. Then `internal/console` gets the
same review: run the measure on it, cut `Console` (446 methods) and `turn` (234 methods) by
the same recipe, and write its package table into this file before its first move.

### Phase 6. The factory keeps it so

1. `check` in the code repository refuses a `_test.go` file that declares the name of a
   package with production code in the same directory. Convert the internal test files of
   the other packages first (`policy` 21, `gateway` 13, `agent-worker` 14 and the small ones).
2. The same rule goes into `check` of the `ts-go` template, for its Go side.
3. The test audit becomes a routine. Each run takes one package in turn.
   - It runs the mutants of the package and records which test detects which mutant.
   - A test that detects no mutant that another test misses is a finding.
   - It runs each fuzz target of the package for a fixed time. A failing input is a finding.
   - Findings go into one card. The card deletes the tests or adds the failing input to the
     seed corpus and fixes the bug. The normal gates judge it.
   - The routine holds no list between runs. The card is the record.
4. Roadmap item 346 closes: the audit is this routine, the documented structure is the
   package tree, and the guide is the test block that exists.

## 7. How a session finds tests

The package tree answers "where does a test for this belong". The reads `uses` and `outline`
answer "which tests exist for this place". Both tools exist, and both hide tests today.

### Changes to the reads

1. **`uses` names the tests that reach a symbol.** Today it lists callers with test callers
   last, and paging cuts them off. Most tests reach production code through a helper
   (`execActivity` serves 54 test files), so a direct caller list misses them. The change:
   the result ends with a block "tested by", one line per `Test` function that reaches the
   symbol through test code, with `path:first-last`. File: `internal/codemap/uses.go`.
2. **`outline` of a directory lists its test files.** Today it prints "tests left out". The
   change: one line per test file with its count of tests, and the package's `<name>test`
   fake when one exists. File: `internal/codemap/outline.go`.
3. **The code memory carries the tests.** The exploration step of the sizing proposal files
   each place that matters. Its entry for a change site includes the "tested by" block, so
   the coding session starts with the tests it must extend.

### What the structure adds without a tool

- **One fake per contract in a known place.** A session that looks for a Kubernetes fake
  finds `kubetest`. Today 298 types in test files stand in for something, and the most used
  ones sit in unrelated files: `fakeObjectStore` is in `session_test.go`.
- **Test files named after behaviour.** With one package per contract, `roll/revert_test.go`
  is the natural name. 184 of 323 test files are named after a source file today. No rule
  enforces a name: it cannot be measured.
- **Fuzz inputs as files.** A failing input lives under `testdata/fuzz/`, named by its
  target. A session sees the known hard cases of a state machine as data.

### Not suggested

A catalogue document, tags or annotations on tests, and an index from coverage runs. Each is a second record that must follow the code, and the read tools compute
the same answer from the code at the moment of the question.

## 8. Not verified

- The cost of a Postgres test under `-race` on the CI runner. Section 4 holds the workstation
  number without `-race`.
- The run time of mutation analysis on a package of 5,000 lines or more, and whether a tool
  reports which test detected a mutant. If none does, the audit routine needs a small driver
  that runs `go test -json` per mutant. Phase 0 measures both on `objects` and `kube`.
- The candidate map of section 3 below the level of files. A file can hold declarations of
  two packages. Step 1 of each move shows it.
- The memory limit was tested with the command of section 5 on `internal/codemap` only.
- `internal/console` was measured in size only.

## 9. The recipe for the numbers

The tool reads the type-checked code and writes one line per reference: `refs.tsv` between
two files, `same.tsv` inside one file, `decls.tsv` for declarations.

1. `git -C ~/repos/ai-software-factory-code worktree add --detach /tmp/arch-code origin/main`
2. `cd plan-modules-and-tests-2026-12-09/refs && GOTOOLCHAIN=go1.26.12 go build -o /tmp/refs .`
3. `mkdir /tmp/arch-out && cd /tmp/arch-out && /tmp/refs /tmp/arch-code ./internal/... ./cmd/... ./acceptance/...`
4. `python3 <this repository>/plan-modules-and-tests-2026-12-09/measure.py /tmp/arch-code`

Step 3 takes about 45 seconds. Step 4 prints the numbers of sections 2 and 3 and writes
`packages.tsv` and `teststores.tsv`, which names the store each test function reaches. [measure-3e3b97c7c.txt](plan-modules-and-tests-2026-12-09/measure-3e3b97c7c.txt)
holds its output for this plan. With a package name as second argument, step 4 also prints
that package's upward references.

The test times of section 4 come from one run with a Postgres 17 beside it:
`FACTORYD_TEST_DATABASE_URL=<url> go test -json -count=1 -p 2 ./internal/factoryd/ ./internal/factoryd/pg/`.
It passed: 4,816 tests and 31 skips in `factoryd` in 283 s, and 410 tests in `pg` in 68 s.
The times per group are the `Elapsed` values of the top-level tests, joined with
`teststores.tsv`.
