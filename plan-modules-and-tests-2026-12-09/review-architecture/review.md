# Architecture review of ai-software-factory-code

Measured at commit `0aa63c1a13a060fa2f279e3ca4bf826e35e04494` (`origin/main`, merged 2026-12-09 18:39 UTC), in a detached worktree. I changed nothing and pushed nothing.

Every number in this review is either measured or marked as inferred. Section 6 names each script and its output file. Section 5 lists what I did not verify.

## Summary

`internal/factoryd` is one component, not a set of modules. It holds 64% of the production code (135,782 of 211,327 lines) in one Go package. 179 of its 226 production files form one strongly connected component of references. Three types carry it: `Runner` (744 methods in 80 files), `PGStore` (567 methods in 51 files) and `taskRun` (207 methods, 99 fields). 80% of the merged units of the last 30 days changed this package, and 74% of all pairs of units share a package.

The file names inside the package already name about 30 topics. The topics are real, but nothing enforces them, so every one of the 5,042 functions can call every other. I tested a split along the file names against the type-checked references. 67% of the cross-topic references already point in a workable direction. 33% do not, and all 33 proposed packages still sit in one cycle. So the split is feasible, and it is not a file move. The work is the 33%.

The target I propose has four parts.

1. A small kernel package `card` (the task, the project, the event, the signal contract) and one package per domain above it. Each domain owns its tables, its activities, its passes and its tests.
2. No shared registries. The 248-method `Store` interface, `Runner.RegisterActivities`, the 856-line `main()` and the 109-field `console.Config` go. 34% of the merged units changed one of these declarations. Each package registers its own parts.
3. The Temporal workflow becomes its own package at the top of the control plane, and it knows the domains only by activity name and payload type.
4. The sandbox binary stops linking the control plane. `cmd/agent-worker` imports `internal/factoryd` for 61 symbols and links 71 Temporal and pgx packages for it.

The order of the path matters more than the target. I recommend splitting the three large types in place first, inside the package, and moving files only afterwards. The in-place steps are small, they run in parallel, and they show the true dependencies before any import cycle can block a move.

The tests are the hardest part, not the production code. Only 34% of the test files of `internal/factoryd` stay inside one proposed package and the layers below it.

## 1. Which qualities matter for this system

I rank five qualities. The first two follow from the two facts about how the code is worked on.

| Rank | Quality | Why it matters here | How I measure it |
|---|---|---|---|
| 1 | Bounded context for one unit of work | An agent session succeeds more often when the code it must understand is small. A Go package is the only boundary the compiler enforces: outside it, only the exported names count. | Lines and declarations visible without a boundary. Size of the reference component. |
| 2 | Parallel change | Several cards must merge without touching the same file or package. | Share of pairs of merged units that share a package, a file, or a registry declaration. |
| 3 | Speed of the check loop | An agent pays for every compile and test run in time and in money. The loop is per package, so package size sets its cost. | Compile time, memory and run time of the test binary. |
| 4 | Extensibility at the known seams | The factory grows by adding gates, routines, asks, signal sources and outside systems. The cost of one addition is the number of files and shared declarations it touches. | Production files in the commit that first added one. |
| 5 | Safe change under replay | Open Temporal workflows replay on every new binary. This is a constraint on the path, not a goal of the design. | Names and payloads that must stay stable. Size of the replay suite. |

Three qualities I rank low on purpose. Performance is not limited by structure here: the control plane waits on model calls and CI. Reuse outside this repository is not a need. Deployment flexibility (more binaries, more modules) would add operating cost for a system one person runs, and nothing I measured asks for it.

Security is a constraint of the whole system and I treat one structural point under it: which code the sandbox binary links (section 2.4).

## 2. The structure as it is

### 2.1 Size and concentration

Two packages hold 81% of the production code.

| Package | Production files | Production lines | Test files | Test lines |
|---|---|---|---|---|
| `internal/factoryd` | 226 | 135,782 | 323 | 207,623 |
| `internal/console` | 68 | 34,729 | 124 | 64,890 |
| `internal/policy` | 21 | 8,884 | 21 | 7,789 |
| `internal/gateway` | 12 | 6,215 | 13 | 9,878 |
| `cmd/agent-worker` | 8 | 4,141 | 14 | 7,681 |
| `cmd/factoryd` | 8 | 2,355 | 11 | 2,596 |
| `internal/factoryd/pg` | 1 | 433 | 45 | 19,382 |
| `acceptance` | 0 | 0 | 47 | 21,835 |
| 37 other packages | 80 | 18,788 | 88 | 19,058 |
| Whole module | 424 | 211,327 | 686 | 360,732 |

`internal/factoryd` declares 967 types (830 structs, 99 interfaces) and 5,042 production functions, of which 2,940 are methods. It has 4,856 test functions.

Six production functions are longer than 300 lines: `taskRun.lifecycle` (1,018), `Runner.runSession` (1,001), `main` of `cmd/factoryd` (856), `init` of `console/chat_tools.go` (804), `Runner.RunSession` (397) and `taskRun.planLoop` (327).

### 2.2 Five types hold the system

Responsibility sits on five receiver types. Each one spans many files, so the file is not the unit of responsibility. The type is, and the type is too large to be a unit.

| Type | Package | Fields | Methods | Files with its methods | Lines in its methods |
|---|---|---|---|---|---|
| `Runner` | factoryd | 68 | 744 | 80 | 21,861 |
| `PGStore` | factoryd | 5 | 567 | 51 | 6,894 |
| `Console` | console | 18 | 446 | 42 | 11,315 |
| `turn` | console | 50 | 234 | 25 | 5,189 |
| `taskRun` | factoryd | 99 | 207 | 9 | 5,158 |

`Runner` is the receiver of every Temporal activity and of most of the logic behind them. It is a bag of dependencies, not an object with state of its own. Of its 744 methods, 152 read no field, 154 read only `store`, and 253 read only `store` and `forgejo`. Its `store` field is read by 333 methods in 65 files, `forgejo` by 176 in 52, `cfg` by 151 in 58. So most methods need two or three dependencies and receive 68.

`Forgejo` (162 methods in 8 files) and `InClusterKube` (51 methods in 3 files) show the same growth on the side of the outside systems: domain code added its own methods to the client type.

Three data types are shared by nearly everything: `Task` (63 fields, referenced from 169 production files), `CaseFacts` (96 fields) and `RunState` (45 fields).

### 2.3 `internal/factoryd` is one component

I built the graph of references between the production files of the package from the type-checked code.

- 226 files, 2,922 file-to-file edges, 41,272 references.
- The largest strongly connected component holds 179 files (79%). 44 files sit in a component of their own, and 3 form a small one.
- The median file references 9 other files and is referenced by 6.
- The files most referenced by others: `store.go` (by 162 files), `runner.go` (107), `activities.go` (87), `forgejo.go` (86), `kube.go` (72), `cases.go` (70), `workflow.go` (69), `gates.go` (64).

A session that changes the behaviour of one function in this package cannot rule out any of the other 178 files from the compiler's point of view. The agent must find the callers by search, in 135,782 lines.

`internal/console` repeats the pattern at a quarter of the size: 68 files, 469 edges, 58 files in one component.

### 2.4 Boundaries that exist in name only

**The `Store` interface.** `Store` has 248 methods and two production implementers, `PGStore` and a wrapper for the agent documentation. It is not a boundary: it lists whatever `PGStore` can do. 62 of the 92 merged units that changed `store.go` changed this one declaration. The code already carries the better pattern beside it: `PGStore` satisfies 72 narrower interfaces (55 in factoryd, 15 in console, 2 in `cmd/factoryd`). 33 interfaces have `PGStore` as their only production implementer.

**The console.** `internal/console` is a separate package, and it reaches into factoryd without a contract. It uses 1,340 distinct factoryd symbols in 6,895 references: 681 struct fields, 238 constants, 149 types, 148 functions, 67 methods. The symbols come from 100 different factoryd files. The console's own persistence lives inside factoryd's `PGStore`: 116 of its 523 exported methods are called from the console and 81 are called only from the console. 32% of the merged units changed both packages.

The console does have a ports file (`ports.go`) with function-typed dependencies, which is a sound pattern. But all of it funnels through one `Config` struct with 109 fields, filled by a 171-line literal in `main()`. 34 units changed that struct.

**The `pg` test package.** `internal/factoryd/pg` holds 45 test files (19,382 lines) that were moved out of the factoryd suite. The production code did not move, so the tests reach back through a shim: 62 exported `Pg*` wrapper functions in eight `pgexport_*.go` production files, and 407 alias lines in `pg/pg.go`. The split moved the tests across a boundary that the code under test does not have.

**The sandbox binary.** `cmd/agent-worker` runs inside the agent's sandbox. It imports `internal/factoryd` for 61 symbols from 7 files (the push rules, the opencode adapter, evidence checks). That import links 71 Temporal and pgx packages into the worker and gives a 58.4 MB binary. No control-plane logic runs there, so this is not a hole. It is the wrong direction of dependency for the most exposed binary, and every factoryd change rebuilds the worker image.

**Policy.** `internal/policy` is described as "the factory's capability policy and cost ledger". These are two things. The policy document and its validation are pure. The ledger is SQL: `policy` reads and writes `tasks`, `audit` and `cap_resets`. Three packages write `tasks` (factoryd, policy, cloudres), and the gateway writes `events`. I did not read the policy package in depth, so the split I suggest for it in section 3 is inferred from its imports and its SQL.

### 2.5 How change lands

I took every first-parent commit on `main` since 2026-11-09 as one merged unit: 658 units in 30 days, of which 510 changed Go code. A unit is a card's pull request or a controller batch, so some units are large.

| Measure | Value |
|---|---|
| Units that changed `internal/factoryd` | 80% |
| Units that changed `internal/console` | 41% |
| Units that changed both | 32% |
| Units that changed `acceptance` | 30% |
| Units that changed `cmd/factoryd` | 14% |
| Pairs of units that share a package | 73.9% |
| Pairs of units that share a production file | 24.0% |
| Units that changed one of the 10 most changed production files | 54% |
| Production files per unit, median | 3 |
| Production files per unit, 90th percentile | 18 |

The most changed production files are `store.go` (18% of units), `activities.go` (16%), `runner.go` (15%), `console/actions.go` (15%), `cmd/factoryd/main.go` (13%), `workflow.go` (13%) and `plan.go` (12%).

Inside those files the changes concentrate on a few declarations that act as registries. Every new feature must add a line to them.

| Registry declaration | Units that changed it | Share of units |
|---|---|---|
| `func main()` in `cmd/factoryd/main.go` | 66 | 13% |
| `type Store interface` | 62 | 12% |
| The constant block of `workflow.go` (activity names, version markers) | 48 | 9% |
| `type taskRun struct` | 35 | 7% |
| `type Config struct` of the console | 34 | 7% |
| `type Runner struct` | 30 | 6% |
| `func init()` of `console/chat_tools.go` | 25 | 5% |
| `Runner.RegisterActivities` | 19 | 4% |
| The case kind constants of `cases.go` | 16 | 3% |

172 units (34%) changed at least one of these declarations. Two cards that each add a store method, an activity or a console action meet in the same lines, whatever the feature.

The units are vertical. A typical one adds a store method, an activity, a workflow step, a console action and a fixture. This shapes the target: a split by technical layer (all stores, all activities, all handlers) would keep every unit in every package.

### 2.6 The cost of the check loop

Measured on this machine, 32 cores, with a cold build cache.

| Step | Wall time | CPU time | Peak memory |
|---|---|---|---|
| `go build ./...` | 19 s | 150 s | 1.7 GB |
| Compile the test binary of `internal/factoryd` | 31 s | 189 s | 5.2 GB |
| Compile the test binary of `internal/console` | 10.5 s | 48 s | 1.4 GB |
| Run the tests of `internal/factoryd`, no database | 249 s | 141 s | 5.4 GB |

The last row is a lower bound: 358 tests failed at once because no test database was set, so the full run is longer. The repository's `check` script turns off debug information for the test build of `internal/factoryd` because of its memory need.

The default sandbox limit is 2 CPUs and 8 Gi of memory (`sandboxLimits`, `runner.go:3212`). On 2 CPUs the 189 CPU seconds of the test compile are about 95 s of wall time at best, and its peak of 5.0 GiB is 62% of the memory limit. That is the cost an agent pays before the first test of this package runs. I calculated this from the two measured numbers. I did not run it in a sandbox.

`scripts/affected-packages.sh` already selects tests by changed package. With 80% of the units in one package, it selects all 4,856 tests of that package for 80% of the units. Smaller packages turn this script into a real saving without any change to it.

### 2.7 What an extension costs today

I looked up the commit that first added each of these and counted its production Go files.

| Added | Commit | Production files | Packages | Shared files it had to touch |
|---|---|---|---|---|
| Gate: companion pins | `ef8b6ae61` | 10 | 2 | `activities.go`, `store.go`, `workflow.go`, `workflow_stages.go`, `gatewatch.go`, `policy.go` |
| Gate: criteria | `f9a83e94a` | 11 | 4 | `activities.go`, `runner.go`, `workflow.go`, `workflow_stages.go`, `gatewatch.go`, `policy.go` |
| Gate: proofs at main | `787c86acb` | 5 | 2 | `activities.go`, `workflow.go`, `gatewatch.go`, `policy.go` |
| Ask kind: provider outage | `477497ea1` | 16 | 5 | `main.go`, `store.go`, `workflow.go`, `cases.go`, `kinds.go`, `faces_copy.go`, `fixtures.go` |
| Ask kind: wake reply | `71f07f966` | 14 | 5 | `main.go`, `console.go`, `cases.go`, `kinds.go`, `faces_copy.go`, `ladder.go`, `fixtures.go` |
| Workflow: follow land | `4ff441a7d` | 6 | 2 | `main.go`, `activities.go`, `event_store.go` |

A gate has one file of its own and four to six shared files. The gate stages are a `switch` over 9 stage names in `taskRun.runStage`. The routine passes are a `switch` over the pass name in `Runner.RoutineRun`. An ask kind is the most expensive: each of the 49 `Case*` constants is referenced from a median of 9 production files, and the most used one from 23. The kind's row, its face text, its actions and its fixtures sit in four different tables.

### 2.8 Persistence

The schema is in better shape than the code that uses it.

- The migrations create 73 tables: 69 in the `factoryd` set (221 migration files) and 4 in the `gateway` set.
- I found 66 of them named in SQL string literals in Go code.
- 51 of the 66 are written from exactly one production file. 15 are written from two or more, and 4 from four or more.
- The shared tables are `tasks` (touched by 34 files, written by 12), `events` (18 and 4), `cases` (13 and 5), `case_steps` (6 and 3) and `approval_requests` (5 and 4).

So table ownership mostly exists already, by file. `PGStore` hides it by putting every table behind one type.

The use of `PGStore` is also narrower than its size suggests. Of its 523 exported methods, 353 (67%) are called from exactly one production file, 59 from two, 92 from three or more, and 19 from none. 436 methods name a table in SQL: 356 name one table, 66 name two, 14 name three or more.

`schema/additive.go` enforces that a migration only adds, and that a removal is its own migration after the release that stopped using the column. This rule constrains the path (section 4).

### 2.9 Temporal

- Three workflows are registered, all in `main()`: `TaskWorkflow`, `RoutineRunWorkflow` and `FollowMove`. Each has an explicit name.
- `Runner.RegisterActivities` registers 98 activities, each under an explicit name string.
- The workflow code has 147 activity call sites, 22 signal names and 52 `GetVersion` calls in 4 files (41 in `workflow.go`).
- I found no `ContinueAsNew` and no child workflow. A card's whole life is one history.
- Activity error types are explicit string constants (`errTerminal`, `errRoomLost`), not Go type names.
- The replay suite has 15 replay call sites in 9 test files and 16 recorded dev-server histories in `testdata`.

Because all names are explicit strings and the payloads are JSON, moving a workflow, an activity or a payload type to another package does not change what a history replays against. Renaming a payload field or reordering workflow commands does.

`taskRun` holds the whole workflow state in 99 fields. 35 units changed that struct. The workflow and the activities live in the same package as everything else, so workflow code can name any function, and only discipline keeps non-deterministic calls out of it.

### 2.10 What is well cut already

- **The three binaries.** One control plane, one gateway, one worker is the right number of deployables. The gateway package imports policy, the cloud packages and small leaves. Only its own binary uses it, apart from 49 constants and types that factoryd imports and one that the console imports.
- **The small leaf packages.** `schema`, `cloudres`, `hcloud`, `openbao`, `bump`, `follow`, `codemap`, `agentdoc`, `prompts`, `redact`, `sanitize`, `textutil`, `writingguide`, `answers`, `harness`, `telemetry`. None imports factoryd. Each has its tests beside it. `follow`, `bump` and `agentdoc` show a sound pattern: the pure logic is a leaf, and a driver in factoryd runs it.
- **Explicit names at the Temporal seam** (section 2.9). This is what makes the split possible at all.
- **The schema discipline**: one ordered migration set, additive by rule, with a check.
- **Narrow interfaces at the consumer**, where they exist, and the test-support packages `policy/policytest` and `schema/schematest`. Both are the patterns the target uses everywhere.
- **Table-driven parts**: `caseKinds`, `Actions`, the chat `tools` list. The tables are right. They are central, and that is the problem.
- **The file names of factoryd.** They are a usable first draft of the package list.

## 3. Target architecture

### 3.1 Rules

1. **One package per domain, cut vertically.** A domain package holds its types, its store, its activities, its passes and its tests. I do not cut by technical layer, because the units of work are vertical (section 2.5).
2. **Imports point down a fixed order of layers.** A check in CI reads the order from one file and fails on any other import.
3. **A table has one owning package.** Only the owner writes it. Read models may join across owners.
4. **No central registry.** A package states its own activities, passes, routes, ask kinds and routine passes. The binary's wiring lists the packages.
5. **A dependency is concrete unless a second implementation exists.** An outside system keeps an interface at its consumer, because its fake is the second implementation. A store does not get an interface by default.
6. **A package stays under about 10,000 production lines.** This is a target for the size of one session's context, not a law. Two packages of the first cut exceed it and need a second cut.

### 3.2 Packages and layers

The control-plane packages go under `internal/factoryd/<name>`. The root package `internal/factoryd` disappears. Clients of outside systems go under `internal/<name>`, beside `hcloud` and `openbao`.

Sizes are the production lines of today's files assigned to each package by `scripts/partition.txt`, with the declarations of `store.go`, `activities.go` and the workflow files assigned by who uses them. They are a first cut, not a count of the finished packages.

| Layer | Package | Owns | Lines today |
|---|---|---|---|
| 0 Outside systems | `forge` | Forgejo and GitHub clients | 3,900 |
| 0 | `kube` | Kubernetes client, pod logs | 2,400 |
| 0 | `objects` | S3 store, timelines | 600 |
| 0 | `llm` | LiteLLM admin client, model call with answer repair, labels | 3,000 |
| 0 | `notify` | Telegram, Discord, delivery | 1,200 |
| 1 Kernel | `card` | `Task`, `Project`, `Event`, card sources, task state changes, dependencies. The signal contract: `TaskSignal`, signal names, `RunState`, the `Workflows` client. Tables `tasks`, `events`, `projects`, `task_deps` | 5,400 |
| 2 Asks | `ask` | `Case`, the case kinds, opening and ending a case, the human question, holds. Tables `cases`, `case_steps` | 4,800 |
| 3 Domains | `session` | One agent session: sandbox pod, supervision, check-in, room, death | 13,700 |
| 3 | `plan` | Planner, plan revisions, replan, rounds, sizing | 8,800 |
| 3 | `gate` | Gate results, the policy, migration, companion and reproduction gates, check results | 5,300 |
| 3 | `review` | Model review, audit, claims | 2,200 |
| 3 | `criteria` | Prover, proofs, criteria gate, verdicts, hold-outs | 6,700 |
| 3 | `delivery` | Merge queue, land, roll, revert, release, main fix, chain poll | 9,600 |
| 3 | `ci` | CI spawner, build machines, registry | 2,900 |
| 3 | `intake` | Webhook intake, intake switch, refusals | 2,600 |
| 3 | `alerts` | SigNoz webhook, monitor, platform incidents, dependency health | 4,200 |
| 3 | `provider` | Provider outage and freeze, retry switch | 2,500 |
| 3 | `budget` | Month cap, budget card | 700 |
| 3 | `routines` | Schedule, run and store of routines, the routine workflow's activities | 1,600 |
| 3 | `upkeep` | The passes: bump, scan, template update, images, tool park, branch sweep, schema sync, mirror | 6,600 |
| 3 | `followrun` | The drivers of the `follow` leaf | 1,300 |
| 3 | `docs` | The agent documentation loop | 1,700 |
| 3 | `projects` | Register and remove a project, the policy loader | 3,100 |
| 3 | `chatstore` | Chat messages, tokens, console sessions, notes | 2,700 |
| 4 Resolution | `ladder` | The rungs that settle an ask, the actions, the facts of a case, the faces, wakes and pokes | 14,700 |
| 5 Read models | `brief` | The card brief | 1,500 |
| 5 | `digest` | Card digest, board digest, card pages, card editor | 4,100 |
| 5 | `figures` | Metrics and analytics | 3,000 |
| 6 Workflow | `taskflow` | `TaskWorkflow`, `RoutineRunWorkflow`, `FollowMove`, and nothing else | 9,900 |
| 7 Human interface | `console/web`, `console/board`, `console/actions`, `console/chat`, `console/docs` | See 3.7 | 34,700 |
| 8 Wiring | `cmd/factoryd` | One wiring file per package | 2,400 |
| Support | `runtime` | The pass runner, the work gate, spans, meters | 700 |
| Support | `fixtures` | Fixture export, with `facefixtures` | 2,400 |

`session` (13,700) and `ladder` (14,700) exceed the size target. I infer from the file names, without having measured inside them, that `ladder` splits into `faces` (the face register and its texts, about 3,900 lines) and the rungs, and that `session` splits into the sandbox (pod, namespace, egress), the supervision (check-in, limits, death) and the room (messages between a human and a running agent).

The name `followrun` is a placeholder. `internal/follow` exists as the pure leaf, and two packages named `follow` would confuse.

### 3.3 The dependency rule, and how far today's code is from it

A package imports only packages of a lower layer. Inside a layer there are no imports by default. A needed one is listed in the layer file as a one-way exception.

I tested the table above against the measured references (`scripts/partition.py`). The unit is a use of one declaration by one other package.

| Direction of the use | Declarations used |
|---|---|
| Down (allowed) | 3,474 |
| Sideways inside a layer | 596 |
| Up (forbidden) | 1,095 |

67% of the uses fit today. All 33 packages still form one cycle, and the lighter direction of every mutual pair sums to 1,049 declarations. That number is my first estimate of what must move to another package or be turned around.

The largest misfits, and what I infer each one is:

| Use | Declarations | Reading |
|---|---|---|
| `ask` uses `ladder` | 73 | The case model names its faces, actions and facts. Either the face contract moves down into `ask`, or kinds register their face (section 3.9). |
| `card` uses `ask` | 70 | Kernel files open cases, for example for a failed dependency. That code belongs to the domain, not to the kernel. |
| `criteria` uses `plan` | 45 | Criteria are part of a plan. One-way exception: `criteria` may import `plan`. The 22 uses in the other direction must turn around. |
| `gate` uses `review` | 38 | `gates.go` holds the review activity. It moves to `review`. |
| `card` uses `session` | 34 | `sessionSpec` and `sessionOutcome` are used by kernel files. They are contract types and move down, or the using code moves up. |
| `session` uses `taskflow` | 29 | Helpers in `activities.go` that only the session uses. They move to `session`. |

Each of the remaining misfits is one of three cases, in this order of preference:

1. The declaration sits in the wrong file. Move it.
2. A lower package calls a higher one. Turn it around: the workflow or the caller passes the data down, or the lower package records an event that the higher one reads.
3. Neither works. The lower package declares a function-typed dependency and the wiring fills it. `console/ports.go` and several `Runner` fields do this today. I rank it last because a function value with one production value is an interface with one implementation under another name. Each use needs its reason beside it.

### 3.4 State and persistence

- Each package that owns tables has one concrete store type over the connection pool, in its own `store.go`. The 51 tables with one writing file go to that file's package without a decision. The 353 `PGStore` methods with one calling file go with their caller.
- `card` owns `tasks`, `events` and `projects`. It offers named state changes, as `TransitionTask` and `Record` do today. `tasks` stays one table. Its 63 fields include columns of single domains (GitHub mirror, tool image, hold). Moving those to side tables would need additive migrations plus removals a release later, and I see no collision that pays for it: `type Task struct` was changed by 8 units in 30 days.
- A read model (`brief`, `digest`, `figures`) may read any table. It writes none. This keeps the 66 two-table and 14 many-table methods legal where they are joins.
- A write that must cover the tables of two owners in one transaction takes the transaction as a parameter. I did not classify how many of the 80 multi-table methods are such writes, so I do not know how often this is needed (section 5).
- The migrations stay one ordered set. Ownership is a property of the code, not of the migration directory. Splitting the set would add ordering problems and solve none.
- The ledger part of `internal/policy` (holds, cap resets, the SQL on `tasks`) becomes its own package, and `policy` keeps the document and its validation. Inferred, see 2.4.
- Persistence fakes: the test `fakeStore` implements all 248 methods of `Store` by hand and is used from the test files of 20 proposed packages. It is a second implementation of the persistence layer. It splits with the stores. Whether each part then stays or gives way to the real test database is an open question (section 5).

### 3.5 Wiring

`main()` is 856 lines and 66 units changed it. It builds every dependency, fills `RunnerConfig` (32 fields) and `console.Config` (109 fields), registers the workflows and starts the passes and background loops (22 `passes.Run` calls and `go` statements, counted by pattern).

In the target, each package has a constructor that takes exactly the dependencies its code reads, and returns what it contributes to the process as plain data:

```go
// package runtime
type Part struct {
    Activities []Activity // name and function
    Passes     []Pass     // name, period, bound and function
    Routes     []Route    // pattern and handler
}
```

`Part` is a struct, not an interface. `cmd/factoryd` gets one small file per package (`wire_gate.go`, `wire_delivery.go`) that builds the package and returns its `Part`. `main()` lists the files' functions and registers every part in one loop.

The concrete need: 98 activities registered in one function, 22 pass and goroutine starts in another, and two config structs of 32 and 109 fields. With `Part`, a new activity or pass is a line in its own package. A new package is one new wiring file and one line in a list.

`Runner` has no successor. Its 744 methods go to the packages of their files, on a receiver that holds the three to twelve fields those files read (`out/runner_files.tsv` lists the fields per file).

### 3.6 The workflow package

`taskflow` holds the three workflows and the workflow-side helpers, about 9,900 lines. It sits above every domain and imports them for two things only: the activity name constants and the payload types. Domains reach a running workflow through the signal contract in `card`.

Three consequences.

- Workflow code can no longer call domain logic by accident, because the logic is not exported for it. The deterministic part of the system becomes a package that a session can hold in context.
- The stage `switch` in `runStage` becomes a table from stage name to stage function, one file per stage. The need: 9 stages today, and every new gate edits the same function.
- `taskRun` (99 fields) splits into the state of each phase: plan loop, session loop, gates, merge, waits. The fields are workflow-local memory, so regrouping them does not touch any history. I measured that 35 units changed the struct. I did not measure which fields belong to which phase.

I do not propose child workflows or `ContinueAsNew`. Both change the shape of histories and would need a version marker and a second path until every open card closes.

The 52 `GetVersion` markers are the one legitimate legacy path in this code: each guards a branch that an open history may still need. They are also a cost that only grows. A pass that reads the oldest open workflow's start time can say which markers no history needs any more. Removing those is then a safe deletion. I did not measure how many are dead today, because that needs the live cluster.

### 3.7 The console

The console stays the top layer of the control plane and splits by the parts of the screen, not by domain: `web` (server, login, access, events stream), `board` (the read side), `actions` (the write side), `chat` (the project agent and its tools) and `docs`. I tested this cut the same way (`scripts/console_partition.txt`). It fits worse than the factoryd cut: 316 uses point down, 59 sideways, 241 up. The cause is the same as in factoryd: two receiver types, `Console` (446 methods) and `turn` (234), carry everything.

So the console needs the same first step: split the two types in place. `console.Config` splits into one dependency struct per part. The chat tools' `init()` (804 lines, 25 units) splits into one tool list per topic file, joined in one place.

Whether each domain's console code should live with the domain instead is a real alternative. I decided against it: the human interface is one screen with its own rules of wording and layout, and a domain package that renders HTML would pull the web layer into layer 3.

The console's persistence (chat messages, sessions, tokens: the 81 `PGStore` methods only the console calls) moves to `chatstore` or into the console packages that use it.

### 3.8 The worker and the gateway

- `cmd/agent-worker` stops importing the control plane. The 61 symbols it uses (push rules, the opencode adapter, evidence checks, the repository map) move to packages under `internal/worker/`, which the control plane imports too. The worker binary then links neither Temporal nor pgx.
- `internal/gateway` stays one package of 6,215 lines. Two files hold 58% of it (`server.go` 1,824 and `tools.go` 1,765), which is a matter of file size, not of structure. The 49 constants and types that factoryd imports from it (header names, refusal codes, audit kinds) are a contract between two binaries and belong in a small shared package.

### 3.9 Adding a capability, today and in the target

| Capability | Today | Target |
|---|---|---|
| A gate | Its own file, plus a method on `Runner`, a line in `RegisterActivities`, a constant in `workflow.go`, a `case` in `runStage`, an entry in `gatewatch.go`, the stage name in `policy.go`. Measured: 5 to 11 production files. | A file in `gate` (or a package beside it) with the activity and its line in the package's `Part`. A stage file and one table row in `taskflow`. The stage name in `policy`. Three places, one of them shared. |
| A routine pass | The pass name in `policy/routine.go`, a `case` in `Runner.RoutineRun`, the pass's file, sometimes a field on `Runner`. | A file in `upkeep` that registers a `routines.Pass` (name and function) with the 6 that exist. The name in `policy`. |
| An ask kind | A constant in `cases.go`, a row in `caseKinds`, a face in `faces_copy.go`, actions in `actions.go`, the list in `kinds.go`, fixtures, and often `ladder.go`. Measured: median 9 files per kind, 14 and 16 for the two newest. | One `ask.Kind` value in the domain that opens the case: its words, its face, its rows for rung 0, what retires it. Plus its fixture. |
| A signal source | A handler type in factoryd, its store methods on `PGStore` and in `Store`, its wiring in `main()`. | A package or a file in `alerts` or `intake` with its routes in the `Part`. It files cards through `card` and `intake`. |
| An outside system | Methods on a client type in factoryd, a field on `Runner`, wiring in `main()`. | A leaf package under `internal/`, one wiring file. The package that uses it declares the narrow interface it needs, and its fake is the second implementation. |

`ask.Kind` and `routines.Pass` are the two new abstractions here. Both replace tables and switches that exist, with 49 and 6 entries.

### 3.10 What I do not propose

- More binaries or more Go modules. One control-plane process on Temporal and Postgres is right for this system.
- A generic repository layer, or an interface in front of every store.
- A dependency injection framework. Constructors and one list are enough.
- A plug-in mechanism. Every extension point above is a compile-time table.
- A split of the migration set.

## 4. The path

### 4.1 What constrains the order

1. **Import cycles.** A file can leave `internal/factoryd` only when nothing it references stays behind. With 179 files in one component, no domain can leave first. The order is bottom-up by layer, and before that the cycle must be cut inside the package.
2. **Temporal replay.** Workflow type names, activity names, signal names, error type strings, the JSON shape of every payload and the order of workflow commands must not change in a move. Package paths may change freely.
3. **The schema rule.** Migrations only add, and a removal follows a release later. The path below needs no migration at all. Table ownership changes in code only.
4. **Traffic.** 17 units that change Go code merge each day, and 80% of them change `internal/factoryd`. A wide move collides with everything in flight.
5. **The tests.** 318 test files share one package with the code. 81% of them use unexported production names. They share 753 helpers, and 486 of those are used across the proposed packages.

### 4.2 The steps

Constraint 1 decides the main choice: **split the large types in place first, move files second.** Phase B changes receivers and field types inside `internal/factoryd`. It needs no new package, so it cannot hit an import cycle, and its steps touch disjoint files. Phase C is then a mechanical move per package.

| Step | What | What makes it safe | Runs in parallel with |
|---|---|---|---|
| A1 | A check that reads the layer order from one file and fails on a forbidden import. It starts with today's packages. | Adds a test, changes no code. | All |
| A2 | Ratchets: the method counts of `Runner`, `PGStore`, `Console`, `turn`, `taskRun`, the size of `Store` and of `console.Config` may fall and never rise. No new `Pg*` wrapper. | A test over the type-checked code. It stops the growth while the split runs. | All |
| A3 | Record histories of open and recently closed workflows from the live cluster into the replay suite. | Adds test data. This is the guard for every later step that moves workflow or activity code. | All |
| A4 | A move tool: it moves named declarations to another package, rewrites every reference and reports each unexported name that crosses the new boundary. | The moves in phase C are done by a program, not typed by a session. The report is the list of interface decisions. | All |
| B1 | Free the worker: move the 61 symbols `cmd/agent-worker` uses to `internal/worker/`. | No Temporal code involved. The worker's tests and the acceptance tests cover it. | All |
| B2 | Remove the `Store` interface. Every field and parameter of type `Store` gets the narrow interface that exists for it, or the concrete store. | The compiler finds every use. `fakeStore` satisfies the narrow interfaces as it does today. | B1, B4 |
| B3 | Split `PGStore` into one store type per owner, still in the package. Start with the 353 methods that have one calling file. | Same SQL, same pool. Each owner is one card on its own files. | Per owner, after B2 |
| B4 | Split `Runner` into one service type per domain, still in the package. `RegisterActivities` becomes one registration per service. Activity names stay. | A receiver change does not change behaviour. The replay suite and the activity tests cover it. Each domain is one card. | Per domain |
| B5 | Split `Console` and `turn` the same way, and `console.Config` into one struct per part. | Same as B4. | B2 to B4 |
| B6 | Cut `main()` into one wiring file per service, with `runtime.Part`. | The process starts the same parts. `cmd/factoryd/wiring_test.go` already checks the wiring. | After B4 for each service |
| C1 | Move the clients of outside systems out: `forge`, `kube`, `objects`, `llm`, `notify`. Their outward references first (44, 13, 15, 72 and 19 declarations). | Done by the move tool. Compile, tests, replay. | One at a time, see below |
| C2 | Move the kernel `card`, then `ask`. | Same. Both must have no upward reference left. | In sequence |
| C3 | Move the domains of layer 3. Packages with no reference to each other go in any order. Pairs with sideways references go in their one-way order, for example `plan` before `criteria`. | Same. The layer check from A1 now guards each finished boundary. | Several at once, on disjoint files |
| C4 | Move `ladder`, then the read models. What stays in `internal/factoryd` is the workflow code. Rename it `taskflow`. | Same. | In sequence |
| C5 | Move the tests with their code. Shared fakes go to a test-support package beside their owner, as `policytest` does. Delete `internal/factoryd/pg`, the 62 wrappers and the 407 aliases. | Each test file moves in the same card as its code, so no card leaves code without its tests. | With C1 to C4 |
| C6 | Split the console into its five packages. | After B5 and C4, the move is mechanical. | After C4 |
| D1 | Replace the central tables by registration in the owning package: ask kinds, routine passes, stages, chat tools. | Each table is checked by an existing test over its entries (`kinds.go` feeds such checks today). | Per table |
| D2 | Second cut of `session` and `ladder`. Regroup `taskRun` by phase. Remove dead version markers. | Smaller packages, measured again with the same scripts. | Per package |

Phase B alone removes the three largest registry declarations and gives every card its own receiver to extend. If the work stops after B, the code is better and nothing is half-moved. That is why I put it before the package moves.

Phase C steps are wide: 86 production files reference `forgejo.go`, and moving `forge` changes each of them. Such a step must merge alone. Either the merge queue holds other factoryd cards for the minutes it takes, or the step runs at a quiet hour. Because the tool does the move, redoing it on a newer `main` costs a run, not a session.

### 4.3 The hard parts

1. **The tests.** 66% of the test files of `internal/factoryd` reach a package that would not be below their own. `fakeStore`, `fakeObjectStore`, `fakeWorkflows`, `fakeKube` and the workflow test harness are each used from 10 to 20 proposed packages. The fakes must become test-support packages early, in phase B, or every move in phase C stalls on its tests. The test code is 1.5 times the production code, so most of the lines this refactoring touches are test lines.
2. **The knot of `card`, `ask` and `ladder`.** 143 declaration uses point up between them. It is the factory's most worked-out concept (an ask, its face, its rungs), and 96 fields of `CaseFacts` collect facts from every domain. I expect the ask kind registration of step D1 to be needed earlier, as the way to cut this knot, and I would plan C2 with that option open.
3. **The session.** `Runner.runSession` (1,001 lines) and `Runner.RunSession` (397) are the two largest methods of `Runner`. The `Runner` methods of `runner.go` read 25 of its fields, more than those of any other file, and the session start calls into most domains to build a brief. Either the workflow composes the brief in an activity before the session (a new workflow command, so a version marker), or `session` takes the brief builder as a function. I would start with the function and note the reason beside it.
4. **Doing it through the factory.** Each step is a card for an agent with a limited context. Steps A4, B2 and the phase C moves suit a program more than a session. Steps B3 and B4 suit sessions well: each is bounded to the files of one topic.

## 5. Risks, open questions and what I did not verify

### Risks

- **A half-done split is worse than none.** Two styles of wiring and two homes for stores at the same time raise the context a session needs. Phase B is ordered so that each step ends in a consistent state. The ratchets of A2 keep the old types from growing back.
- **The first cut is by file name.** I assigned files to packages from their names and header comments, not by reading every file. The fit numbers of section 3.3 measure that first cut. A better assignment of single declarations lowers the 1,095 upward uses, and I do not know by how much.
- **A pure file move does not make units narrower.** I replayed the 510 units of the last 30 days against the proposed packages (`scripts/replay.py`). Pairs of units sharing a package fall from 73.9% to 45.2%. But the median unit touches 3 packages instead of 2, and the share of pairs sharing a production file stays at 23%, because the same hub files move with their contents. The gain in parallel work comes from removing the registries (phases B and D), not from the directory layout. Of the 402 units that touched factoryd, 44% stay within one domain package or none, and 25% touch four or more.
- **Replay.** A move that also "tidies" a payload field or the order of two activity calls breaks open cards. The move tool must not change anything but package and qualifier. The live histories of A3 are the proof.

### Open questions for the owner

1. **Store fakes or the real database in domain tests?** `fakeStore` is a hand-kept second implementation of persistence. The repository can already run tests against Postgres (`scripts/pg-test.sh`, 45 test files do). Replacing the fake removes a second implementation, and it rewrites more than 100 test files and makes them slower. I would split the fake first and decide per package later.
2. **How long does an open workflow live?** This sets how soon a version marker can go, and how many live histories A3 must record.
3. **Is a merge window for wide moves acceptable**, or must the queue order them among the feature cards?
4. **`tasks` as one wide table.** I propose to leave it. If single-domain columns start to collide, side tables are the answer, at the cost of the two-release removal rule.

### Not verified

- I did not run the tests that need Postgres, and no race run. The 249 s test time is a lower bound with 358 tests failing at once for lack of a database.
- All timings are from a 32-core machine, not from a sandbox pod.
- The table use comes from a pattern match on SQL string literals. SQL built from parts at run time is missed. Seven tables did not show up in any literal (`alias_switches`, `backfills`, `chat_conversations_new`, `envelopes`, `plan_holdouts`, `pulses`, `roll_holds`). I did not check whether they are dead.
- I did not classify the 80 multi-table store methods into joins and multi-owner writes.
- The interface counts treat a test type that embeds a fake as an implementer.
- A changed declaration in the churn numbers is the one git names in the hunk header. It is the declaration before the hunk, which is wrong for a change at the very start of a declaration.
- A merged unit is a first-parent commit. Controller batches count as one unit, so the per-card numbers are somewhat better than shown.
- I did not read `internal/policy`, `internal/gateway`, `k8s/`, the Dockerfiles, `opencode-plugin/` or `scripts/` in depth. For policy and gateway I used sizes, imports and SQL only.
- I did not measure inside `session`, `ladder` or `taskRun` for their second cut.
- I did not check the live cluster: number of open workflows, their age, and which version markers are still needed.
- From the docs repository I read `goal.md`, `spec-driven.md` and parts of `architecture.md` (its head and the start of section 5). Nothing else.

## 6. Scripts and outputs

Everything is under `/tmp/claude-1000/arch-review/`. The scripts that read git history (`churn.sh`, `replay.py`, `hunks.py`, `registries.py`) need the worktree at `code/`. I removed it at the end, as asked. To run them again:

    git -C ~/repos/ai-software-factory-code worktree add --detach /tmp/claude-1000/arch-review/code 0aa63c1a13a060fa2f279e3ca4bf826e35e04494

| File | What it does |
|---|---|
| `measure/main.go`, `measure/sql.go` | Loads the type-checked module with `go/packages` and writes the tables in `out/`: `files.tsv`, `funcs.tsv`, `types.tsv`, `ifaces.tsv`, `symbols.tsv`, `globals.tsv`, `refs.tsv` (every reference between declarations of the module) and `sql.tsv` (tables named in SQL literals, per function). Build with `GOTOOLCHAIN=go1.26.12 GOFLAGS=-mod=mod GOPROXY=off go build`. Run as `measure <code-dir> <out-dir>`. |
| `scripts/filegraph.py <pkg>` | File-to-file reference graph of one package, its strongly connected components, fan-in and fan-out. |
| `scripts/pkgrefs.py`, `scripts/crossuse.py` | Symbols one package uses of another, by count and by kind. |
| `scripts/fields.py`, `scripts/runnerfiles.py` | Which methods and files read which fields of a type. Output for `Runner` in `out/runner_files.tsv`. |
| `scripts/fileprofile.py <pkg>` | Per file: lines, methods by receiver, declared types. Output in `out/factoryd_profile.tsv`. |
| `scripts/store.py` | Callers and tables of the `PGStore` methods. |
| `scripts/tables.py` | Files and packages that read or write each table. Output in `out/tables_use.tsv`. |
| `scripts/churn.sh`, `scripts/churn.py` | The merged units since a date and their statistics. Output in `out/churn.tsv`, `out/churn_summary.txt`. |
| `scripts/hunks.py <file>` | The declarations of one file that the merged units changed. |
| `scripts/registries.py` | Units that changed a central registry declaration. |
| `scripts/partition.txt`, `scripts/console_partition.txt` | The proposed packages as lists of file stems, with the layer order. |
| `scripts/partition.py` | Tests a proposed split against `refs.tsv`: sizes, uses by direction, cycles, mutual pairs. `--pair A B` lists the declarations one package uses of another. `--matrix` prints the full matrix. Output in `out/partition_v3.txt`, `out/assign.json`. For the console: `PKG=internal/console GOD=Console,turn partition.py scripts/console_partition.txt`. |
| `scripts/replay.py` | Replays the merged units against the proposed packages. |
| `scripts/testsplit.py` | Where the test files and the shared test helpers of factoryd fall in the proposed packages. |
| `out/time_*.txt`, `out/test_factoryd.txt` | The raw timing and test output behind section 2.6. |
