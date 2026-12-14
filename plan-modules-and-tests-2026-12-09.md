# Plan, 2026-12-09: packages by contract in the code repository, and the tests under them

**Status:** second version, confirmed by Sebastian on 2026-12-09. Phase 0 started on 2026-12-10.
Section 12 holds what the trial changed in this plan, and why. Two independent reviews changed the first version:
an [architecture review](plan-modules-and-tests-2026-12-09/review-architecture/review.md) that
did not know this plan, and a [review of the plan](plan-modules-and-tests-2026-12-09/review-of-plan/review.md).
Section 11 lists what changed.

**Goal:** `internal/factoryd` in `~/repos/ai-software-factory-code` becomes packages along
contracts. Each part owns its type, its SQL, its registration and its tests. The tests of
each part are written fresh against its exported entry points. A session finds the tests of
a place through the package tree and the file names.

**Why:** a card today works inside one package of 135,571 lines with 207,285 test lines.
Every test can reach every private name, so no test has a home and a session cannot see
which test to extend. 34% of the merged units of the last 30 days changed one of nine shared
declarations, so cards collide whatever their feature.

## 1. Decisions

Sebastian confirmed these decisions on 2026-12-09 and changed decision 5 on 2026-12-11.
Decisions 1, 5 and 6 replace an earlier decision of his or cost something. Decisions 7 and
10 are his.

1. **The split and the pruning are one pass.** This replaces "pruning first, the split last"
   of 2026-12-07. The split does not wait for the week of reservation data. The memory limit
   of 1,500 MiB stays as a proof per moved package.
2. **Split in place first, move afterwards.** 179 of the 226 files form one cycle of
   references, so no part can leave first. Each part is cut free inside the package, where
   Go allows calls in every direction. A part moves when nothing in it points up.
3. **No shared registry survives.** `Runner`, `Store`, `PGStore`, `RegisterActivities` and
   the 856 lines of `main()` have no successor. Each part registers its own activities,
   passes and routes.
4. **The run engine stays one package in this plan.** Its seven parts call each other in both
   directions. To separate them today needs an interface in front of each call in the wrong
   direction, and each such interface has one use. Section 3 holds the rule for a later cut.
5. **The tests of each part are written fresh, and a list of the behaviours that count is
   the measure.** Sebastian set this on 2026-12-11: the old tests had no plan behind them,
   so they are no longer the measure, as they were on 2026-12-09. Most tests change their
   setup in any case: 2,340 of 4,848 reach `fakeStore`, and 245 of 289 test files use a
   helper or a private name of another part. The fresh suite is an external test package.
   There is no `export_test.go` exception.
6. **`fakeStore` goes, and a test that needs stored data runs on Postgres.** Section 4 holds
   the cost.
7. **No "tested by" read.** The code map finds 27% to 45% of the tests of a symbol, and a
   read that misses half of them tells a session that no test exists. The structure and one
   change to `outline` carry the search. A session that changes code runs `check`, and the
   tests that fail are the tests of that code.
8. **No prompt rule and no limit on test count or test lines.** The test block of the coding
   guide stays as it is.
9. **The console is not cut in this plan.** Its store methods move with the store. The cut
   of `Console` (446 methods) gets its own plan when phase 2 has shown what the recipe costs.
10. **The whole work runs outside the factory, in sessions** (Sebastian, 2026-12-09, late:
    this replaces the exception that filed each fresh suite as a card). Intake stays closed
    and autonomy stays `manual` on every project until the plan is done. The factory is used
    again when it is refactored. Phase 6, the audit routine, is its first work.

## 2. What was measured

My numbers are from code main `3e3b97c7c`. Section 10 holds the recipe. Numbers of the two
reviews carry their commit.

| Fact | Value | Source |
|---|---|---|
| `internal/factoryd`, production code | 227 files, 135,571 lines | `3e3b97c7c` |
| `internal/factoryd`, tests | 323 files, 207,285 lines, 4,848 test functions | `3e3b97c7c` |
| `internal/factoryd/pg` | 433 production lines of aliases, 19,382 test lines, 92 `Pg*` names | `3e3b97c7c` |
| Files in one cycle of references | 179 of 226 | architecture review, `0aa63c1a1` |
| Type `Runner` | 743 methods in 80 files | `3e3b97c7c` |
| Fields of `Runner` | 59 used, 38 of them by one file | `3e3b97c7c` |
| Type `PGStore` | 567 methods in 51 files, 353 with one calling file | `3e3b97c7c`, `0aa63c1a1` |
| Interface `Store` | 248 methods, no file calls more than 42 | `3e3b97c7c` |
| `fakeStore` | 351 methods | `3e3b97c7c` |
| Tests that reach the fake store, Postgres, both | 2,340, 345, 6 | `3e3b97c7c` |
| Test helpers used from another test file | 575 | `3e3b97c7c` |
| Test files that cannot move unchanged | 245 of 289 | review of the plan, `9e0ed3ef1` |
| Merged units in 30 days that changed a shared declaration | 172 of 510 | architecture review, `0aa63c1a1` |
| Most changed declarations | `main()` 66 units, `type Store interface` 62, constants of `workflow.go` 48 | architecture review, `0aa63c1a1` |
| Upward behaviour names, 21 candidate packages | 883 | review of the plan, `9e0ed3ef1` |
| The same, with the engine and `digest` as one package | 484 | review of the plan, `9e0ed3ef1` |
| `cmd/agent-worker` uses names of `factoryd` | 38 from 7 files, without struct fields | `9e0ed3ef1` |
| `internal/console` uses `PGStore` methods | 116, of them 81 that nothing else calls | architecture review, `0aa63c1a1` |

A reference counts as upward when it points from a part to a part that must sit above it.
An upward behaviour name is a function, a method or a variable. An upward data name is a
type, a constant or a field, and it moves down without a design question.

## 3. The target structure

### Parts that become packages

Fifteen packages under `internal/`, plus one for the sandbox worker.

| Group | Packages | Lines today | `Runner` methods today |
|---|---|---|---|
| Kernel | `kernel`: task, project, event, the signal contract, and the tables `tasks`, `events`, `projects` | taken from the rows below | 0 |
| Case model | `ask`: the case, its kinds, and how a part opens one | taken from `ladder` | not measured |
| Clients of outside systems | `objects` (510), `kube` (3,224), `forge` (4,331) | 8,065 | 3 |
| Parts beside the engine | `upkeep` (7,036), `roll` (6,348), `messenger` (5,146), `intake` (4,987), `projects` (4,797), `chain` (4,581), `agentdoc` (4,307), `metrics` (3,448), `freeze` (3,237), `routines` (1,628) | 45,515 | 122 |
| Sandbox worker | `worker`: the push rules, the opencode adapter and the evidence checks that `cmd/agent-worker` needs | part of `session` | 0 |

- **The kernel stays small.** A name goes to `kernel` only when two or more parts use it. A
  name with one user goes to that user. The review of the plan measured that 565 of 667
  names fit in their lowest user.
- **`ask` exists because the parts beside the engine open cases.** `intake`, `roll` and
  `freeze` call the case code that sits in the ladder files today. That code must sit below
  them.
- **Today's store files (6,577 lines) get no package.** Each method of `PGStore` goes to the
  part that calls it.
- **`cmd/agent-worker` imports `worker` and no control plane code.** The sandbox binary then
  links neither Temporal nor pgx.

### The run engine: one package, seven parts

| Part | Lines today | `Runner` methods today |
|---|---|---|
| `workflow` | 14,684 | 101 |
| `ladder`, without the case model | 13,990 | 140 |
| `gates` | 12,810 | 139 |
| `session`, without the worker code | 12,314 | 102 |
| `digest` | 9,339 | 12 |
| `planning` | 9,046 | 88 |
| `proofs` | 3,161 | 35 |

The package `internal/factoryd` keeps these 75,344 lines. Inside it, each part is one type
with its own files, its own store type, its own registration and its own test files. Every
file of a part starts with the part's name: `gates_merge.go`, `gates_merge_test.go`. The
file names are the part map, so no list of parts exists that can go out of date.

`digest` stays here, against what the first version said. The engine calls it by 87 names,
and it reads the engine's types. `taskRun` (207 methods) stays one type. A change to its
shape is a change to workflow code that open histories replay, and that gets its own plan.

### The rule for a later cut of the engine

After phase 2, measure the seven parts again. A part becomes its own package only if both
hold:

- No name in it points to a part that would sit above it. To get there, code may move to
  the part where it belongs, or the caller above may hand a value down. No interface and no
  function parameter is added only to make the move possible.
- Merged cards of 30 days still collide inside the engine package often enough to pay for
  the move. The measure is the share of pairs of merged units that changed the same file.

### Three import rules, checked by `check`

The Go compiler refuses an import cycle. It does not refuse an import in the wrong
direction, so `check` gets three rules over the output of `go list`:

- `kernel` and `ask` import no client, no part and not the engine. `kernel` does not import
  `ask`.
- A client imports no part and not the engine.
- Nothing except `cmd/factoryd` and `internal/console` imports the engine.

Parts beside the engine may import each other. The compiler keeps that free of cycles.

### State

- A table has one owning part. The part holds a concrete store type over the connection
  pool with the SQL in it. No interface stands in front of it.
- Another part changes that table only through an exported function of the owner. When two
  owners must write in one transaction, the owner's function takes the transaction.
  Two or more candidate parts write 9 tables today, and 7 write `tasks`.
- `digest` and the console may read any table. They write none outside their own.
- The migrations stay one ordered set.

### Wiring

Each part has a constructor that takes the dependencies its code reads, and returns one
plain struct: its activities by name, its passes and its routes. `cmd/factoryd` holds one
small wiring file per part and registers every struct in one loop. A new activity is then a
line in its own part, not a line in a function that 66 units changed in 30 days.

## 4. The tests in the target

- **A test sees exported names only.** Every fresh test file declares `package x_test`. A
  pure helper that needs its own tests belongs in its own small package.
- **The fresh suite of a part lives in the part's own directory from the start:**
  `internal/<part>/` for a part that moves, `internal/factoryd/<part>/` for a part of the
  engine. Until the part moves, that directory holds test files only, and they import
  `internal/factoryd`. Section 12 holds the reason.
- **A test gets only what its part's type takes.** A test of a gate that reads no stored data
  builds no store.
- **Stored data means Postgres.** `schematest` gives each package its own database in 0.3 s.
- **One fake per outside system,** in `kubetest`, `forgetest` and `objectstest`. The fake of
  Forgejo and of the object store speaks HTTP, so the real client code runs in every test.
  No real Forgejo, Kubernetes or S3 runs in CI, so these fakes stay unproven there, as
  today. One fake per system keeps that unproven code in one place.
- **A family of examples becomes one table test, and a state machine gets one property
  test** with `testing/quick` or Go's fuzzing, where that replaces the family. The session
  that writes the suite decides. No rule counts them.

### The cost of Postgres

Measured on the workstation without the race detector: a test on Postgres takes 30 ms at
the least and 99 ms at the mean. If all 2,340 tests that reach `fakeStore` moved to
Postgres, the suite would get 70 s to 230 s of test time. CI ran this suite 2.4 times slower
with the race detector. Two facts lower the real number: a fresh suite holds fewer tests
than the old one, and the packages run in parallel. The test step of CI takes 13.5 minutes
today. The budget is that it does not get longer. Each pull request that brings a fresh
suite records the part's test time before and after.

## 5. The recipe for one part

One part is up to five pull requests. The first four change the part in place, inside
`internal/factoryd`. The code is consistent after each one, so the work can stop at any
point.

### Pull request 1: the type

1. Move the part's methods from `Runner` to the part's own type. The type holds the fields
   those methods read.
2. `Runner` embeds the type. Go then promotes the methods, so every caller and every old
   test compiles unchanged. The embedding is a step of this plan and goes with `Runner` at
   the end of phase 2.
3. Rename the part's files to the part's prefix.

Proof: no test changes except the function that builds a `Runner` and its parts.
`go test -race` passes. The replay tests pass. The set of registered activity names is
unchanged.

A part's pull request 1 lands after every part it calls has its type, and a part beside the
engine drops its calls into the engine first. The engine's seven parts get their types in
one pull request made by a tool. Section 12 holds the measure behind both rules.

### Pull request 2: the fresh suite

The old tests are not the measure (Sebastian, 2026-12-11). Nobody planned them: they test
some of what counts and a lot that does not. Each part gets a list of the behaviours that
count, its fresh suite tests those, and the other old tests go without a replacement.

1. Write the part's list, `docs/tests/<part>.md` in the code repository: a table with one row
   per behaviour that counts, and each row names its entry point, the behaviour in one
   sentence, the damage and the test file. A behaviour counts when its failure would do one
   of these and no other part's test shows it: it changes what the factory does outside (a merge, a deploy,
   money, a workload, a write to a repository or a chat, a model or an image in use); it
   loses or corrupts stored state; it leaves a task, a card, a case or a session with no
   wake, no card and no end; it crosses a boundary (a credential, a sandbox, a spend limit, a
   role, a scrub); it breaks the replay of an open history or an activity's name, arguments
   or result; it shows a human something wrong or hides what they must decide. A wording, a
   log line, an internal helper's edge, an error path that only returns the error and a guard
   against an input the store refuses do not count. Name who notices within a week when the
   behaviour breaks: a human on their screen, the factory in its own work, or an agent in
   what a later session reads. A failure that only a developer who reads the test would
   notice does not count. The names of the old tests are one input to the list: a behaviour
   goes on it for what it does, not because an old test tests it.
2. Write the part's tests for the rows, as `package <part>_test` in the part's directory of
   section 4, against the part's exported entry points. One file per behaviour. No setup code
   of the old tests is reused.
3. Delete the old tests whose home is this part, and the part's `Pg*` names. An old test
   file that spans parts goes when its last part is done. An old test that holds a row and
   needs an unexported name stays, in a file of its part, and the list names the row and the
   name.

Proof:

- Every row names its test file, and every test file of the part is named by a row.
  [plancheck.py](plan-modules-and-tests-2026-12-09/plancheck.py) reads the list and the
  directory and exits 1 when they do not match.
- Every row has a test that fails when the behaviour breaks: the pull request names, per
  group of rows, the line of the part whose change turns a test red, and does it for one
  group in five.
- The old tests by group: how many went, how many stayed, and the row each one that stays
  holds. The review gate reads the list and that count.
- The tests of the rows, and no more. A test that differs from another only in its setup is a
  case of a table or goes. No count of tests or lines is a target (Sebastian, 2026-12-11:
  keep the tests to a minimum and finish the refactoring). The pruning of the suites that
  exist is a later round, after this plan.
- The pull request records test count, test lines and test time, before and after.

The first thirteen suites were held to another proof, the statement comparison of the old
and the fresh suite ([suites.py](plan-modules-and-tests-2026-12-09/suites.py)). They stay as
they are. Their lists and their pruning belong to a later round.

A list cannot see an assertion that got weaker. For a part that moves, the mutation run of
pull request 5 finds that. For a part of the engine nothing measures it, and the review is
the only check.

### Pull request 3: the store

1. Move the part's SQL from `PGStore` to the part's store type, text unchanged.
2. Remove the part's methods from `Store` and from `fakeStore` when no caller is left.

Proof: the fresh suite passes unchanged. The diff of the SQL shows moved lines only.

### Pull request 4: the registration

The part's constructor returns its activities, passes and routes. Its lines leave
`RegisterActivities` and `main()`.

Proof: the process registers the same activity names, passes and routes as before.
`cmd/factoryd/wiring_test.go` passes.

### Pull request 5: the move, for a part that becomes a package

1. Run the measure of phase 0. It must print 0 upward names for the part before the move:
   `python3 measure.py <code repository> --move <part>` after steps 2 and 3 of section 10.
   It exits 1 and lists each name while one is left, and it refuses a part that has no file.
2. A tool moves the files to `internal/<part>/` and changes imports and qualifiers. No
   alias stays behind. The fresh suite already sits there, and the tool changes its
   qualifiers from `factoryd` to the part. The tool is
   [move](plan-modules-and-tests-2026-12-09/move/main.go):
   `go run . <code repository> internal/<part> <file>... <file>:<Name>@<dest file>...`.
3. Change the qualifiers in `acceptance`, `internal/facefixtures` and `internal/console`.

Proof:

- `go build ./... && go vet ./...` and `go test -race ./...` pass. The diff holds renames,
  imports and qualifiers only.
- The three import rules pass.
- The test build compiles inside the memory limit:
  `systemd-run --user --scope -q -p MemoryMax=1500M -p MemorySwapMax=0 go test -c -o /dev/null ./internal/<part>/`.
- One mutation run on the new package. A mutant in a statement that the tests run, and that
  no test detects, is a finding: one test gets stronger, or the pull request names why not.

## 6. The phases

Start after batch C of the [master plan](master-plan-2026-12-09.md) landed, because batches
B and C change the same files. This plan replaces the open decision on the split there and
the next pruning rounds.

### Phase 0: tools and a trial

1. `outline` of a directory lists its test files. Section 7 holds the change.
2. The measure reads the parts from directories and file prefixes, and it reads moved
   packages. The first version's measure could not see a moved package, so its proof could
   not fail.
3. `check` gets the three import rules and three ratchets against the merge base:
   - The method counts of `Runner`, `PGStore`, `Store` and `fakeStore` do not rise.
   - No new `Pg*` name.
   - A directory does not get more internal test files than it has.

   Each refusal names the part type that takes the new method.
4. The script that compares the statements two suites run.
5. Open workflow histories from the live cluster go into the replay test.
6. The trial: `objects` shows the mechanics of a move. `routines` runs the whole recipe: it
   has `Runner` methods, 20 `PGStore` methods, a pass switch and a registration.
7. One mutation run on `routines` after its move. Measure the cost, check that parallel
   workers do not share one test database, and choose the tool. `go-gremlins/gremlins`
   v0.8.0 does not build with Go 1.26, so its binary must be in the image.

The trial ends with the cost of one part in hours and tokens. Write the time estimate for
the rest into this plan then. Without the trial no estimate is worth writing.

### Phase 1: the ground, in place

0. `Runner`'s fields move to `runnerBase`, and every test and `NewRunner` build a `Runner`
   through `assemble` (section 12). A tool changes the 158 literals.
1. One pull request creates every part type, empty and embedded in `Runner`. From then on
   every new method has a home, and the ratchet can hold.
2. The helper methods that six or more files call (`task`, `record`, `Clock`,
   `untrusted` with `linkHosts`, `scrub`, `callModel`, `pinnedVersion`) go to
   `runnerBase`, which every part holds. `tripFacts` stays with `ladder`: it calls 11
   methods of other parts, and its callers reach it through the part pointers.
3. The kernel is prepared in place. 59 of 378 types cannot move with their methods, because
   a method calls code that stays. Each such method becomes a function of its user.

### Phase 2: every part, in place

Pull requests 1 to 4 for each of the 23 parts. Parts run in parallel on their own files.
They meet only in single lines of `Runner`, `Store` and `main()`.

- Order: the clients and the parts beside the engine first, each after the parts it calls,
  and each after its calls into the engine are gone. The engine parts follow when the replay
  of live histories exists, their types in one pull request made by a tool.
- The pass table of phase 5 comes first for `routines`, because `routines` and `upkeep`
  call each other through the passes and the bump's loop (section 12). `activities.go` goes first there: each of its 74
  methods goes to the part that owns the state it changes.
- For the engine, no activity changes its name, its arguments or its result, and no
  workflow command changes its order.
- The 81 `PGStore` methods that only the console calls go to a store type in
  `internal/console`.

At the end of this phase `Runner`, `Store`, `PGStore`, `fakeStore`, `RegisterActivities`,
`internal/factoryd/pg` and every `Pg*` name are gone.

### Phase 3: the moves

Pull request 5 for `kernel`, `ask`, the three clients, `worker` and the ten parts beside the
engine, from the bottom up. A part that still has an upward name stays in the engine
package, and this plan gets a line with the count and the reason.

Each move merges alone. Section 8 holds what a move must not break.

### Phase 4: the decision on the engine

Measure the seven parts by the rule of section 3. Cut the parts that pass. Write the result
into this plan.

### Phase 5: tables in place of switches

Three shared tables go to their owners, each as one step:

- The 49 case kinds become one value each in the part that opens the case. A kind is
  referenced from 9 production files at the median today.
- The 6 routine passes register themselves, in place of the switch in `RoutineRun`.
- The 9 gate stages become a table from stage name to function, in place of the switch in
  `runStage`.

### Phase 6: the audit routine

A routine files one audit card per moved package, in turn. The card's session runs the
mutation analysis on that package alone.

- A test is a candidate for deletion when the suite without it runs the same statements and
  detects the same mutants. The session removes one test, measures again, and continues. Of
  two equal tests one stays.
- These are never candidates: the proof tests of plans (`proof_*_test.go`), migration
  tests, replay tests, and tests of statements that hold no mutation point. 34% of the
  `PGStore` methods hold none, and no mutator changes SQL text.
- The card's pull request passes the gates as any other.

The engine package gets no audit while it is one package. Each mutant needs a new build of
its test binary, and that build is too large. Measured on `internal/policy`: 3.8 CPU seconds
per mutant plus the suite time, 1,405 mutants for 8,884 lines.

## 7. How a session finds a test

1. `outline` of the package lists its test files. Today it prints "tests left out"
   (`internal/codemap/outline.go`). This is the only change to a tool.
2. `outline` of one test file lists its test names without bodies.
3. The session reads the one test it extends.

Three properties of the fresh suites keep these reads small:

- A session reads the tests of one package. An external test cannot reach another package's
  private code, so no test of this package's behaviour sits elsewhere.
- A test file is named after a behaviour, such as `leases_test.go`. The file list then is
  the index.
- A test name is a sentence, as today: `TestTheCarryRowCarriesItsVerdict`.

The code memory of batch C carries no test block.

Limits: inside the engine package the compiler does not keep a test inside its part. The
file prefix is the only order there, and the list of test files is long. A change to a
shared type breaks tests in many packages, and the session finds them through `check`.

## 8. What the running system needs

- **Open workflow histories must replay after every deploy.** Workflow, activity and signal
  names are explicit strings, so a move of a package is safe. Phase 0 puts live histories
  into the replay test before any engine part changes.
- **A CI step runs seven tests by name in `./internal/factoryd/`** (`ci.yml` line 255). After
  a move it would print "no tests to run" and pass. The move that takes one of those tests
  changes the step's package paths, and the step fails when it runs no test.
- **`docs/evidence.md` cites 78 paths that move.** After each move, update the paths and run
  `node launch/site/evidence.js`.
- **An open plan stores a package path per proof.** A move merges with no open plan that
  names the moved directory.
- **No card changes this code while the work runs.** Intake is closed for the whole plan
  (decision 10). With intake open, 17 units that change Go code would merge each day, 80%
  of them in `internal/factoryd`. Each step carries its own proof. The fresh suites of
  several parts may share one pull request (section 12).

## 9. What is not verified

Not verified:

- Verified on 2026-12-10, no longer open: `Runner` with every part type embedded compiles
  without an ambiguous name. With every `Runner` method moved to its candidate part's type,
  the package and its tests compile after 25 one-line changes (section 12).
- The cost of the recipe per part, and so the length of the whole plan. About 100 pull
  requests follow from 23 parts.
- The cost of Postgres tests on the CI runner with the race detector.
- The size of `kernel` and `ask`. The candidate map works by file, and a file can hold
  declarations of two parts.
- Which of the 9 shared tables need a transaction over two owners.
- That `outline` of a test file lists its test names in every language of the code map.
- The claim of the architecture review that `internal/policy` and `internal/cloudres` write
  `tasks`. If it holds, the rule of one owner per table reaches those packages.

Not in this plan, each a later plan: the cut of `Console`, the shape of `taskRun`, the
ledger inside `internal/policy`, and the contract package between `factoryd` and the
gateway.

## 10. The recipe for the numbers

1. `git -C ~/repos/ai-software-factory-code worktree add --detach /tmp/arch-code 3e3b97c7c`
2. `cd plan-modules-and-tests-2026-12-09/refs && GOTOOLCHAIN=go1.26.12 go build -o /tmp/refs .`
3. `mkdir /tmp/arch-out && cd /tmp/arch-out && /tmp/refs /tmp/arch-code ./internal/... ./cmd/... ./acceptance/...`
4. `python3 <this repository>/plan-modules-and-tests-2026-12-09/measure.py /tmp/arch-code`

The tool reads the type-checked code and writes one line per reference: `refs.tsv` between
two files, `same.tsv` inside one file, `decls.tsv` for declarations. Step 3 takes about 45
seconds. Step 4 prints the numbers and writes `packages.tsv` and `teststores.tsv`.
[measure-3e3b97c7c.txt](plan-modules-and-tests-2026-12-09/measure-3e3b97c7c.txt) holds the
output, [packages.tsv](plan-modules-and-tests-2026-12-09/packages.tsv) the candidate part
of every file, and [seeds.txt](plan-modules-and-tests-2026-12-09/seeds.txt) the seeds of
that map.

Each review holds its own scripts beside its text, and names them in its last section. The
large outputs of those scripts are not committed. The scripts make them again.

The test times come from one run with a Postgres 17 beside it:
`FACTORYD_TEST_DATABASE_URL=<url> go test -json -count=1 -p 2 ./internal/factoryd/ ./internal/factoryd/pg/`.
It passed: 4,816 tests and 31 skips in `factoryd` in 283 s, and 410 tests in `pg` in 68 s.

## 11. What changed against the first version

| First version | This version | Reason |
|---|---|---|
| Cut and move a package in one step | Split in place, move afterwards | 179 files form one cycle. 245 of 289 test files cannot move unchanged |
| 21 packages, the engine cut six ways | 15 packages and a worker package. The engine stays one package with seven parts | The six-way cut causes 331 of the 883 upward behaviour names |
| `digest` is its own package | `digest` stays in the engine package | The engine calls it by 87 names and it reads the engine's types |
| One base package for shared types | A small `kernel` and the case model `ask` | 565 of 667 names fit in their lowest user. Parts beside the engine open cases |
| The registries were not named | Each part registers itself | 34% of merged units changed a shared declaration |
| "The compiler enforces the layers" | Three import rules and three ratchets in `check` | The compiler refuses cycles only |
| Convert each test to an external test | Write each part's tests fresh, with the old tests as the measure | Most tests change their setup in any case |
| The mutation score proves a rewrite | The statements both suites run prove it. Mutation data comes after a move | The score leaves out mutants that no test covers. A mutation run on the large package costs too much |
| `uses` gets a "tested by" block | Dropped. `outline` lists test files | 27% to 45% recall |
| The audit deletes on the score | A test is a candidate, removed one at a time, with four kinds never proposed | The first rule deleted both of two equal tests, and tests the measure cannot see |
| The console gets the same review in phase 5 | Its store methods move. Its cut is a later plan | Too much for one plan |
| Fuzz targets required per package | The session decides | The aims do not need a rule |

## 12. What the trial changed

The trial of phase 0 ran from 2026-12-10 on code main `a1c097084` and later. Each change
below has its measure. Section 10's recipe on `a1c097084` printed numbers within 1% of
`3e3b97c7c`: [measure-a1c097084.txt](plan-modules-and-tests-2026-12-09/measure-a1c097084.txt).

### The fresh suite sits in a test directory of its own

A test file of `package factoryd_test` inside `internal/factoryd` makes `go vet` compile the
package with all its tests in one process. Measured with a clean build cache: 5.3 GB peak
with such a file, 1.1 GB without. The CI pod has 5 GiB, and `TestNoExternalTestPackage`
refuses such a file for this reason. So the fresh suite of a part lives in the part's own
directory from the start (section 4), as `package <part>_test`, and imports
`internal/factoryd` until the part moves. `go vet` of `internal/factoryd` and
`internal/objects` with the fresh `objects` suite peaks at 1.2 GB. The comparison of section
5 then needs `-coverpkg=./internal/factoryd`.

### The kernel is called `kernel`

The local variable `card` shadows a package of that name at 346 places of
`internal/factoryd`, for the first two kernel names alone. The move tool refused the move
and listed them. `internal/kernel` has 0 such places. The case model `ask` has the same
risk: 1,067 lines name a local `ask`. Its name is chosen when it is made, by the tool's count.

### Pull request 1 cannot run per part inside one cycle

Two facts of the code break pull request 1 as section 5 writes it.

- **Calls between parts form one cycle.** Through `Runner` methods alone, 12 parts form one
  strongly connected group: the engine's seven, the store files, `messenger`, `roll`,
  `routines` and `upkeep`. When a part's methods move to its type, every `Runner` method
  they call that still sits on `Runner` must move too, or the type needs a pointer back to
  `Runner`. Measured per part, the methods that must move together: `routines` 35, `digest`
  20, `messenger` 28, `upkeep` 73, `roll` 80, `proofs` 133, `planning` 230, `session` 227,
  `ladder` 255, `gates` 378, `workflow` 589. Only `chain`, `forge` and `metrics` move alone.
- **Tests build `Runner` from field literals and change its fields afterwards.** 158 sites
  write `&Runner{cfg: ..., store: ..., forgejo: ...}`, and tests set a field of a built
  `Runner` at 107 sites for `r.cfg.Policy`, 42 for `r.store` and 25 for `r.forgejo`. A part
  type that holds its own copy of a field misses each such change, so "no test changes
  except the helper that builds a `Runner`" cannot hold for a type with copies.

The changed recipe:

1. Phase 1 adds one step before the others. Every field of `Runner` moves to one struct
   `runnerBase`, which `Runner` embeds by pointer, and one function `assemble` builds a
   `Runner` from it. A tool changes the 158 literals to `assemble(&runnerBase{...})`.
   Each part type embeds the same `*runnerBase`, so a field set after `assemble` reaches
   every part, and a method body reads `r.store` unchanged. A part's pull request 1 adds one
   line to `assemble`, and its proof holds as written. `runnerBase` is the one bag of
   dependencies that decision 3 forbids at the end: a part's pull request 4 replaces it with
   the fields its constructor takes, after the old tests that set those fields are gone.
2. A part beside the engine drops its calls into the engine before its pull request 1, by
   moving code to where it belongs or by handing a value down. This is the work that pull
   request 5 step 1 needs in any case. It is done first here, because it is also what takes
   the part out of the cycle.
3. A part's pull request 1 lands after every part it calls has its type. The order follows
   the call graph between parts, the part that is called first.
4. Every part's pull request 1 is one pull request made by a tool, since all parts sit in
   the engine package today: each `Runner` method goes to the type of the part that its
   file's prefix names. Each part type embeds `*runnerBase` only, and `runnerBase` embeds a
   pointer to every part type, so a method reaches another part's method through
   promotion and no method body changes. Its proof is the proof of pull request 1. A pull
   request of pure renames gives every file its part's prefix before it.

The shape of the embedding was measured. With each part type embedding a pointer to each
other part, `cmd/compile` ran at 100% CPU for 17 minutes at 150 MB and did not finish: its
expansion of promoted methods walks every path through the cycle. With the parts embedding
only `*runnerBase`, and `runnerBase` embedding the parts, the package builds in 7.5 s. With
every `Runner` method on its candidate part's type, 12 production sites and 13 test sites
hand `r` to a function or a field of type `*Runner`. Each becomes `r.runnerBase` or
`r.<part>`, one line each. No name is ambiguous.

### What names a method or a file by text

The move of the 742 methods broke three things that the compiler does not see, and the
rename of the files one more. Each was fixed where it lives:

- 34 method names stand as text, `factoryd.(*Runner).runSession`, in the prompt registry
  and the agent map's registry. A tool maps each to its method's new receiver.
- The agent map's walk of model calls is syntactic. It matched a call `r.x()` only when
  the callee's receiver type equals the caller's, so it lost every call from one part to
  another. It now reads which types a struct embeds and follows promoted methods.
- A method value on a nil pointer, `runner.EndCovered` with `runner` nil, was valid. A
  promoted method's value dereferences the embedded pointers when it is bound, so it
  panics. One wiring test did this.
- One test outside the package read `internal/factoryd/gatesupervisor.go` by path.

A later move of a part meets the same four kinds, and its pull request searches for them.

### `routines` is not the trial of the whole recipe

`routines` is inside the cycle. `RoutineRun` calls five passes of `upkeep` and `agentdoc`, and
`RoutineRunWorkflow` hands a bump's run to `upkeep`'s `bumpLoop`, which reads `routines`'
`routineRunBound` in turn. The six passes return six different shapes. The part leaves the
cycle only through the pass table of phase 5, where each part registers its passes, and that
table decides where the bump's loop lives in workflow code that open histories replay. So the
pass table comes first for `routines`, as the first step of phase 2, and its recipe follows.
`objects` runs the recipe to its move and its mutation run in the trial.

### A bug found by the fresh suite

The S3 client signed `host:80` for an `http` endpoint without a port, while Go sends the bare
host, so a store refuses every request (a bracketed IPv6 host fails the same way). The live
endpoint is `https`, so production did not hit it. The fresh `objects` suite reproduced the
403 and the fix signs the host the request carries.

### The tools of the trial

- [move](plan-modules-and-tests-2026-12-09/move/main.go) moves files or single declarations
  to a package below, changes qualifiers and imports, exports what it must, and refuses when
  moved code reaches a name that stays, when a method and its type part, or when a name is
  shadowed.
- `measure.py --move <part>` lists every upward name of a part and exits 1 while one is left.
  It refuses a part with no file, so its 0 cannot come from an empty part. On the `objects`
  files under the prefix it printed 7 upward names, 4 of them behaviour, as section 2.
- [suites.py](plan-modules-and-tests-2026-12-09/suites.py) compared two cover profiles for the
  first thirteen suites, before the measure of decision 5 changed. With two of the fresh
  `objects` tests skipped, it named the one block that only the old suite ran and exited 1.
  It exits 2 when its two profiles show different code. On 2026-12-11 it ran once over the
  whole engine, after the deletion of the gates tests: 284 blocks would have been run by no
  test, 143 of them in other parts' files. That chase is what made the measure change.
- [oldprofile.py](plan-modules-and-tests-2026-12-09/oldprofile.py) sums the old profiles. The
  old tests of a part sit in two packages, `internal/factoryd` and `internal/factoryd/pg`, and
  each needs its own profile at one commit. At one commit, code main
  `ff8a61689`, the tests of `pg` run 2,468 statements that no other old test runs, 667 of them
  in the ladder's files. The first twelve suites were compared with `internal/factoryd` alone,
  and their parts miss 116 of those statements: messenger 52, digest 49, freeze 11, intake 3,
  roll 1. The chase of those statements ended with the measure of decision 5.
- `.forgejo/layers` in the code repository holds the three import rules and the ratchets.
  A probe with a new `Runner` method and a new internal test file was refused.
- `go-gremlins/gremlins` v0.8.0 needs Go 1.27 or later to build, and the built binary runs on
  this repository's Go 1.26 code. On `internal/textutil` it killed 24 mutants and 3 lived,
  in 1.4 s with 4 workers.
- The live replay test holds 16 histories from the live Temporal, one per distinct
  sequence of commands among the 151 runs that replay on main. It sits in
  `internal/factoryd/workflow/`.
- [storesplit/split.py](plan-modules-and-tests-2026-12-09/storesplit/split.py) moves every
  method of `PGStore` to the store type of its part, text unchanged. It reads a file's part
  from `packages.tsv`. A comparison script showed that of 571 methods none changed beyond its
  receiver line, and that the 723 SQL strings on main are the 723 on the branch.
- [register/register.py](plan-modules-and-tests-2026-12-09/register/register.py) gives every
  part its activities. The 99 entries of `RegisterActivities` are the 99 entries of the nine
  parts' maps.

### The store splits along the files, with three rules

Measured on code main `ff8a6168` before the split. `PGStore` had 571 methods in 52 files. 439
of them run SQL on one of the 73 tables and name 64 of them. 22 tables have SQL in the files
of more than one part, most of them by a read: `tasks` in 18 and `events` in 14. 10 tables are
written from the files of more than one part: `tasks` from 9, `cases`, `events` and
`approval_requests` from 3, and six more from 2. After the split 15 places reached the SQL of
another part, and three rules settled them:

- The cases' SQL is the base's. Every part reads the cases, and the event insert derives a
  case's rows inside its own transaction.
- A method that one part alone calls is that part's: `UnnamedOpenPlans` went to the gates.
- A part whose SQL calls another part's exported SQL embeds that part's store: the console and
  the digest hold the queue's store and the chain's, the digest the plans', messenger the
  chain's.

What is open: the kernel does not import `ask`, and the cases belong to `ask`. The derivation
inside the event insert crosses that line. It needs its own decision before `kernel` and `ask`
move in phase 3.

### The cost of one part, and the estimate for the rest

Measured on `objects`, the trial's part (510 lines, 15 old tests in 350 lines), from this
session's own transcript, 14:27 to 15:23 UTC on 2026-12-10. The window also holds other
work that ran beside it, so these are upper bounds:

| step | session time min | model calls | context tokens read | tokens written |
|---|---|---|---|---|
| pull requests 1 and 2: prefix, fake store, fresh suite, comparison, the bug, descriptions | 56 | 158 | 38.2 M | 128 k |

The move of pull request 5 ran in scratch in 2 minutes: the move tool, the measure, the
memory limit and one mutation run (34 killed, 1 lived, 2 not covered after one stronger
test). CI takes about 30 minutes per pull request, and three run beside each other.

The engine's pull request 1 for every part ran as four tool-made pull requests
(`runnerBase`, the empty types, the helpers, the prefixes) and a fifth that moves the 742
methods: about 90 minutes of session time. The proof of the fifth held: the 99 registered
activities have the same names and argument types, byte for byte.

The estimate for the rest:

- **The fresh suites are the cost.** `internal/factoryd` and `internal/factoryd/pg` hold
  about 227,000 old test lines. `objects` took under an hour for 350 lines, but a third of
  that went to the fake store and the bug. At 1,000 old test lines per helper hour, the
  rest takes about 230 helper hours. Six helpers beside each other, with my review of each
  result, make that about 40 to 50 hours of wall time.
- **The store, the registration and the moves** are tool-made: about 23 parts, three
  pull requests each, under an hour of session time per pull request and 30 minutes of CI.
  About 25 hours, much of it beside the suites.
- **Tokens:** a helper starts with a fresh context, so its reads per call are a fraction
  of this session's. At the trial's rate scaled to old test lines, the suites take on the
  order of 10 to 20 billion context tokens read, almost all of them cache reads, and about
  50 to 80 million tokens written.
- **The rate is not measured for a large part.** The first helper-made suite of a part of
  the engine recalibrates it. This section then gets the measured rate.

### The measured rate, after thirteen suites

Measured on 2026-12-10 and 2026-12-11, from the helper reports of seven parts whose old tests
the `measure` counts: messenger (1,446 old test lines), intake (695), projects (990), roll
(1,171), digest (4,732) and proofs (3,102). That is 12,136 old test lines in about 18.8 hours
of a helper's wall time, each with its review and its rework. So about 650 old test lines per
helper hour, where the estimate above assumed 1,000. `digest` and `proofs`, the first two
parts of the engine, ran at 2,500 and 1,300 lines per hour, with sub-agents beside each
other. The smaller parts paid more for their rig.

The old test lines still to port, by the measure of code main `ff8a61689`:

| Part | Old test files | Old test lines |
|---|---|---|
| `workflow` | 29 | 27,851 |
| `session` | 34 | 25,619 |
| `gates` | 25 | 21,041 |
| `planning` | 18 | 17,773 |
| `ladder` | 28 | 13,428 |
| `routines` | 5 | 2,660 |
| together | 139 | 108,372 |

At 650 lines per helper hour that is about 167 helper hours: about 56 hours of wall time with
three helpers beside each other, about 28 with six. Each part is large, so a part takes one
helper 6 to 40 hours. Two limits hit on the way: the provider stopped the helpers twice in one
day (a weekly limit, then a limit of five hours), and four helpers at once put the workstation
at a load of 53 on 32 cores, which slows every suite run.

The rest of the plan stands beside the suites or after them. The store, the activities and
the routine passes took one session about four hours, in three tool-made pull requests.

The estimate above counts by the old measure. Since the measure of 2026-12-11 a suite is
written from a list, and `routines` took one helper about 70 minutes. The four parts still
open (`workflow`, `ladder`, and the old tests of `session` behind unexported names) are sized
when they report.

### Several fresh suites share one pull request, and a test-only merge rolls nothing

Each merge cost about 35 to 45 minutes on main beyond its own check: the check again, four
image builds and a roll pull request. A fresh suite changes tests and at most a few lines of
dead code, so most of that work rebuilt the same images. Sebastian decided on 2026-12-11:

- The fresh suites of the parts that are ready at the same time merge in one pull request.
  Each part keeps its own commits, its own comparison and its own proofs in the pull
  request's text.
- No image reads a test file. `.dockerignore` leaves `*_test.go` out of the build context,
  and `image-inputs.txt` leaves them out of each image's epoch, so a merge that changes
  only tests keeps every digest and the roller skips it.
- The number of helpers at once stays as it is.

### A suite is measured by a list, not by the old tests

Sebastian, 2026-12-11, in three steps:

1. The old tests had no plan behind them, so they are not the measure any more.
2. Do not count lines or tests. Keep the tests to a minimum, finish the refactoring, and
   prune in later rounds.
3. At most three helper sessions run at a time, each alone, because the provider's limit of
   five hours stopped six.

The measure is decision 5 and the proof of pull request 2. Each part has
`docs/tests/<part>.md` in the code repository: one row per behaviour that counts, with the
entry point, the behaviour in one sentence, the damage and who notices within a week, and the
test file. The suite tests the rows. An old test stays only where a row sits behind an
unexported name, and the row names it.
[plancheck.py](plan-modules-and-tests-2026-12-09/plancheck.py) holds the list and the files
together: it exits 1 when a test file belongs to no row or a row names no file.

The first five parts:

| Part | Rows | Old tests | Went | Fresh tests | Stay | Suite with `-race` |
|---|---|---|---|---|---|---|
| `upkeep` | 31 | 173 | 160 | 228 | 13: 12 for other parts, 1 behind an unexported name | 155 s |
| `planning` | 31 | 167 | 166 | 150 | 1: a proof another part's old test names | 52 s |
| `gates` | 63 | 569 | 569 | 215 | 0 | 64 s |
| `session` | 23 | 499 | 182 | 71 | 317, in 12 files behind unexported names | 47 s |
| `routines` | 26 | 47 | 43 | 34 | 3, each with its row | 3 s |

What the first five showed:

- The suites of `upkeep`, `planning` and `gates` were written against the old tests, with 246,
  287 and 440 tests. Their lists cut them to 228, 150 and 215.
- `routines` is the first part written from its list from the start: 26 rows, 34 tests, 2,283
  lines, in about 70 minutes of one helper.
- A row behind an unexported name is common in `session`, 12 of its 23 rows. Three of them
  sat in old tests that build the in-memory store, which the end of phase 2 deletes. They get
  fresh tests on the session rig, which drives a whole session inside `testing/synctest`.
- The check of the first batch failed on two tests of `gates`: one measured parallel calls by
  timing, and one wrote a prompt as a literal, which the `prompts` package refuses. My run
  before the pull request had covered the engine's packages only. Before a pull request, the
  run covers the packages that hold rules over test code too, and the fresh suites run once
  on two CPUs.

### The old tests went, and the moves start from the clients

Sebastian, 2026-12-14: the old tests accumulated without a plan, and the target is fewer
tests. A test stays only when it tests a behaviour that helps. Every old test got one
verdict: gone, a fresh test with its row in the part's list, or staying behind an unexported
name with its row. Code main `82d9534fa` holds the result:

| Count | Before | After |
| --- | --- | --- |
| Old engine tests in `internal/factoryd` | 842 | 4 |
| Tests in `internal/` | 6,412 | 5,171 |
| Test lines in `internal/` | 303,581 | 238,394 |
| Lists `docs/tests/<part>.md` | 15 | 17 |
| Rows in the lists | 306 | 413 |

`fakeStore`, the old rig, `internal/factoryd/pg` and every `Pg*` name are gone. The pruning
found three bugs in production, each fixed with a test that fails without the fix: the
policy's `supervisor_calls` that nothing read, a naming sweep that asked for plans of ended
cards, and a race in the session's screening test.

The upward names from production code, measured on code main `bc4cb4bf` with
`measure.py --move <part>`, set the order of the moves:

| Part | Upward names |
| --- | --- |
| `objects` | 0 |
| `ask` | 31 |
| `kube` | 62 |
| `metrics` | 76 |
| `card` | 81 |
| `forge` | 87 |
| `routines` | 112 |
| `freeze` | 169 |
| `messenger` | 202 |
| `projects` | 239 |
| `chain` | 247 |
| `proofs` | 273 |
| `roll` | 317 |
| `intake` | 331 |
| `upkeep` | 370 |

A move gives each file to the part that owns it, not to the part its prefix names.
`kube_places.go` admits a card, so it goes to `workflow`. A kube type that the engine reads,
such as `Rollout`, moves with the client. A rule about the factory's own rollout moves to the
part that knows the roll targets. `ask` is one file that reads the ladder's cases, events and
stops in 31 names, so it stays in the engine as part of `ladder`.

### The moves of phase 3, and the parts that stay

Moved, each in a pull request of its own, each rolled: `kernel` (the task, its hold and
usage, the event and its kinds, the task sources, the project, the repository, the moments),
`kube`, `forge`, `metrics` and `worker`. `objects` was its own package before the plan.
`cmd/agent-worker` no longer links the engine. Each move gave a file to the part that owns
it: `kube_places.go` admits a card and became `workflow_places.go`, the GitHub export and
the mirrors went to `projects`, the runner's counters to `workflow`.

The other parts beside the engine stay in it. Each calls the engine's own services: the
ladder to raise a case, the workflow to start or signal a run, the runner, the store and the
timeline. No such call is code in the wrong place, so no move can take it away. The
production names each part still reaches in the rest of `internal/factoryd`, on the worker
branch `dd0fc0d22`, and the engine parts it calls:

| Part | Upward names | Engine parts it calls |
| --- | --- | --- |
| `card` | 67 | digest, gates, ladder, session, workflow |
| `projects` | 70 | ladder, intake, roll, workflow, timeline |
| `routines` | 78 | upkeep, workflow, store |
| `chain` | 89 | upkeep, workflow, ladder, intake |
| `freeze` | 123 | ladder, workflow, intake, store |
| `messenger` | 142 | ladder, session, digest, store |
| `roll` | 167 | ladder, workflow, gates, intake, store |
| `intake` | 208 | ladder, planning, digest, workflow, store |
| `upkeep` | 231 | routines, workflow, ladder, projects, chain |
| `agentdoc` | 335 | gates, session, digest, ladder |

`ask` stays in the engine as part of `ladder`: its one file reads the ladder's cases,
events and stops in 31 names.

### Phase 4: the engine stays one package

Measured on the same commit, every engine part points upward, so none passes the first
condition of the rule for a later cut, and none is cut:

| Part | Upward names |
| --- | --- |
| `workflow` | 747 |
| `gates` | 539 |
| `ladder` | 535 |
| `digest` | 504 |
| `planning` | 453 |
| `session` | 278 |
| `proofs` | 220 |

## 13. Found during the plan, for after it

This plan does not change what the product does. These items wait until it is done.

### No press in the inbox without its card

**Sebastian's rule (2026-12-10):** an inbox entry with a press has its card attached. A
card that leaves the board takes its open requests with it. The only exceptions are
requests that belong to the factory agent alone, such as funding its pool.

**What happened.** On 2026-12-10 at 17:14 CET the news feed showed "#2674 (Deploy the new
images factoryd, gateway, worker) failed" with the presses "Try the failed card again" and
"Not now". The factory had taken card #2674, a roll that failed at 16:14 UTC, off the board
at 16:30 UTC. The entry stayed with its presses and no card to open, so Sebastian could not
see what he would retry. A retry would have rolled main `63d6a030` again, while roll #2679
already carried the newer main `6386d0fb`.

**Where it lives.** The press is `ActRetry` ("Try the failed card again",
`internal/factoryd/digest_faces_copy.go`). The console builds it in
`internal/console/actions.go`.

**The work:**

1. Make the inbox drop every request whose card has left the board, at the moment it
   leaves. Do not hide the request in the view: the request ends, so nothing can press it
   afterwards.
2. List the exceptions by kind in one place: requests that belong to the factory agent and
   have no card, such as funding its pool. Every other kind needs a card.
3. Add a check that refuses a request of any other kind without a live card, so a new
   kind cannot bring the fault back.
4. Settle what a failed roll offers. A roll that a newer roll replaces offers no retry,
   because a retry would roll an older main.

### A roll's merge question suggests "I cannot do this"

On 2026-12-10 at 20:22 CET the feed asked about roll card #2679: "Merge “Deploy the new
images factoryd, gateway, worker”? The factory suggests “I cannot do this”." "I cannot do
this" is the label of `ActHandBack` (`internal/factoryd/digest_faces_copy.go`): the card ends
and the planner plans again. A roll card has no plan, and the question's own offers are
"Merge it", "Send it back" and "Reject and close it". `suggestion` in
`internal/factoryd/messenger_pokes.go` falls back to any answer's label when the
recommendation is not among the offers. The fix: a suggestion names one of the question's
offers, or the feed shows none.

### A human card's "Not now" changes nothing a human can see

On 2026-12-11 Sebastian pressed "Not now" on card #2713 ("Re-run the check on main after a
lost runner", case 12550) three times, at 08:13:30 to 08:13:32 UTC. Each press reached
factoryd: `case_steps` holds three steps of his with decision `park` and grounds "Not now".
The card stayed in Needs you, the case stayed `at_human`, nothing was posted, and the button
answered 204 with an empty body. I reproduced it at 08:19:22 with the form the button sends:
a fourth step, the same answer.

The press is built that way. `doHumanAnswer` in `internal/console/actions.go` says of a human
card: "park and keep waiting record the answer on the case, which stays open, nothing posted,
and the card keeps its wait". `keepsWaiting` in `internal/factoryd/ladder_act.go` lists `park`
among the choices that keep a human card's case live. So the press writes a step and changes
nothing else.

Three faults follow:

1. A press without an effect. The card stays where it was and the page shows no line, so the
   human presses again.
2. A step that reads "resolved". Each park step has outcome `resolved`, while its case is open.
3. A card that needed no human. The project agent wrote on the card at 01:10:21 UTC that main
   had moved past the failed run and the re-run was optional. The card then waited seven hours
   in Needs you for a press that could change nothing.

Sebastian, 2026-12-11: this is done after the refactor, not only logged. The session that
carries the plan out starts it when phase 6 is done. What "Not now" means on a human card is
still his decision. Three ways:

- A real park: the card leaves the inbox and returns when its state changes.
- No "Not now" where there is nothing to park: the card offers what ends it or keeps it
  waiting, here "I did it" and "End the card".
- The press as it is, answered with a line: "Noted. The card stays in Needs you."

Work steps once he has decided:

1. Build the choice in `doHumanAnswer`, with a test that fails on today's code.
2. A park step's outcome reads `parked`.
3. The re-run card of a run that main moved past closes when the next run of main is green,
   and its text says that a press is optional.

### A run whose check lost its runner holds main's queue

Twice in one day a push run of main never ended and every later run waited behind it: on
2026-12-10 from 00:54 to 03:10 UTC (run 4266) and on 2026-12-11 from 07:56 to 09:08 UTC (run
4274). Both times the `check` job lost its runner. Forgejo marks that job `failure`, and its
dependent image jobs stay `blocked`, so the run stays `blocked` and the concurrency group
`ci-main` stays taken. Cancelling the run by hand on its page released the queue both times.

The factory files its card for a lost runner and re-runs the job once. After the second loss
the card waits for a human, and the queue waits with it. Card #2713 asked for that re-run on
2026-12-11; I read it as one that closes by itself, and main stood still for another hour.

Work steps, for Sebastian's decision, as this changes what the factory does:

1. After the second loss the roller ends the run, so the queue is free for the next push.
2. The card's text says what a human can do at once: re-run the job, or cancel the run.
3. If Forgejo can conclude the image jobs of a lost check by itself, `ci.yml` says so with an
   `if:` on each image job. I did not test that Forgejo evaluates them after a lost runner.
