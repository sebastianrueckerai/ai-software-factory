# Plan, 2026-12-16: cut the run engine into parts, one part at a time

## The answer

The run engine is not as modular as it can be. It can be cut into separate packages, one part at a time, and the Go compiler then keeps each cut in place. The first part to cut out is the one that files the cards about model provider outages and spending caps. It is one pull request of about 95 files.

**The decision I need from you.** The plan of 2026-12-09 set three rules for a later cut of the engine. This plan changes all three:

1. **Parts that leave sit on top of the engine and import it.** The old rule says that only the program's start (`cmd/factoryd`) and the console may import the engine. Section 3 says why the other direction costs more.
2. **A part leaves because it is a part, not because changes collide.** The old rule lets a part leave only when merged changes collide in the engine often enough to pay for the move.
3. **A part may get a field that hands it what it needs.** The old rule allows no field and no interface added only to make a move possible. Step 1 adds four fields to one type, in place of a field that holds the whole engine.

Dead code goes now without a decision. The first part follows when you say yes.

## 1. Words used here

- **The engine:** the Go package `internal/factoryd`. It takes a card from a filed issue to a merged pull request. It holds 92,865 lines of declarations in 205 files.
- **A declaration:** one named thing at the top level of a Go file: a function, a method, a type, a variable or a constant. The engine has 7,172.
- **A part:** a group of declarations with one job. The refactor of 2026-12-09 to 12-14 named each file by its part, for example `freeze_*.go` for the part `freeze`. For this plan, a program re-sorted every declaration to the part whose code uses it. That gives 31 groups: the 14 parts of the refactor, smaller groups such as `agentdoc` (the engine runs that the documentation tool records), and the bottom code that all parts use.
- **The core:** the parts `session`, `ladder`, `flow`, `planning`, `gates` and `roll`, plus the bottom code. They run a card through its steps.
- **A package:** Go's unit of code. Go enforces a border between packages: one package can use only the exported names of another, and two packages cannot import each other. Inside one package there is no border.
- **An exported name:** a name that starts with a capital letter. Only these are visible outside the package.
- **A dependency:** part A uses a declaration of part B. It points upward when B sits above A in the best order of the parts.
- **A workflow and an activity:** the engine runs a card as a Temporal workflow. Temporal is the tool that keeps a long run alive across restarts. A workflow calls activities, the steps that touch the database, the git server or a model, by a registered name.
- **The shared struct:** `runnerBase`, the one Go struct that holds the engine's connections and settings. Every part reads it.

## 2. What the analysis shows

You asked why I did not use static analysis and the call graph. I did now. A program built on the Go type checker read every declaration of the engine and every use of one declaration by another: calls, type uses, field uses and constants.

**25 of the 31 groups form one circle.** Each of them can reach each other through some chain of uses.

**Most of the circle is misfiled code.** Many dependencies that point upward go to words and helpers that sit in the file of one part and are used by many. When each of these moves to where its users are, 109 dependencies remain where two parts truly call each other. 109 is a lower bound. It assumes that the bottom code stays one unit. That bottom holds 23,726 lines, a quarter of the engine, and some of it writes to the database or the git server.

**Two real loops of code exist.** The workflow that runs a card, `taskRun`, has 63 declarations spread over the files of `flow` and `planning`. Six methods in `planning`, `roll` and `flow` end a card and replan it. The rest of the circle is one-way calls that run in both directions between different declarations.

**What this costs you today:**

| Measure | Today |
|---|---|
| Packages whose tests run again after any change in the engine | 28 of 81 |
| Test packages that build the whole engine | 17 |
| Test packages that use only one part of the engine | 0 |
| Methods of the engine's database interface `Store` | 249 |

## 3. Why parts sit on top of the engine

A part can leave the engine in two directions. I measured both for `freeze`.

| Direction | What `freeze` needs | Size |
|---|---|---|
| On top: the part imports the engine | engine names made exported | 45 names |
| Below: the engine imports the part | everything the part uses moves down with it | 523 declarations, 3,780 lines |

On top, the part uses the engine's types and helpers. The program's start builds the part and hands it what it needs. The compiler refuses any use of the part from inside the engine. The check that enforces the old rule, `.forgejo/layers/main.go`, changes in step 1 to allow each part that has left.

The collision measure for the record: since 2026-12-10, 70 commits changed the engine's production code. 15 of them touched only files of the seven parts that this plan moves out. None touched only `freeze` files.

## 4. Now: dead code goes

- **Merged as pull request #2796.** A setting the engine never read (`SandboxBaseImage`), six fields of the shared struct that nothing ever set, fourteen fields that held a fixed value and are now constants, and the method `SetTestEndpoints`, which existed only for tests. Its field, the worker's port, is now a setting. The shared struct went from 83 fields to 62. No behaviour changed.
- **Merged as pull request #2797.** `SetTaskAlertFingerprint` of the `Store` interface had no caller. The analysis had listed 21 such methods, but 20 of them are called through smaller interfaces or from other packages, which the analysis did not follow.

## 5. Step 1: the part `freeze` leaves the engine

**What `freeze` does.** It files and closes the cards that tell you a model provider is down or a spending cap is reached. It has five types. The program's start runs three of them on a timer. The engine calls the other two, `RetrySwitch` and `CapWaits`, through a function that the program's start hands it.

**Why `freeze` first.** No other part uses its types once the files are sorted. It has no workflow and no activity, so nothing replays its history. Four of its five types already list what they need as fields.

**What moves and what stays.** The `freeze_*.go` files hold 183 declarations today, in four kinds:

| Content | Declarations | Lines | Where it goes |
|---|---|---|---|
| The five types and their 14 database queries | 117 | 1,816 | the new package `internal/freeze` |
| Words and reads that other parts use, for example the cap words and `openFreezeCards` | 50 | 373 | stays in the engine, in other files |
| The chat tokens for the console | 11 | 101 | stays in the engine, in a file of its own |
| Five database queries that other parts call | 5 | 55 | stays in the engine |

The 1,816 lines count declarations only. With the file headers, imports and the engine's prefix `factoryd.` on every name it uses, the new package has about 2,400 lines.

**The work, in one pull request:**

| Piece | Files | Lines moved | Lines edited |
|---|---|---|---|
| Sort the declarations that stay into the right engine files | counted below | 700 | 0 |
| Export 45 engine names with a renaming tool | 74 | 0 | 610 |
| `ProviderOutageCards` takes four fields in place of the whole engine | counted above | 0 | 15 |
| Move the 117 declarations to `internal/freeze` | 5 | 2,400 | 362 |
| Program start, 14 test files and the layers check | 16 | 0 | 110 |
| Total | 95 | 3,100 | 1,100 |

**The database queries.** A new type `freeze.Store` holds the engine's database store and adds the 14 freeze queries. It writes through the engine's exported helpers, for example the one that writes an event row, so every write keeps the same rules as today. The freeze types get this one value, so the 14 freeze queries and the 6 engine queries they need come from one place. The engine's store loses the 14 freeze queries. Every later part does the same with its queries.

**What step 1 gives:**

| Measure | Before | After |
|---|---|---|
| Packages whose tests run again after a change in `freeze` | 28 | 2 |
| Lines of the part's own code an agent reads to change `freeze` | 92,865 | 1,816 |
| Engine names `freeze` uses | all | 82 |
| Freeze queries on the engine's store | 14 | 0 |
| Test files of `freeze` that build the whole engine | 2 | 1 |

The one test file that still builds the engine tests the engine's own reconcile step. It moves to the engine's tests.

**What step 1 does not give.** A change in the engine still runs the `freeze` tests too, because `freeze` imports the engine. The `freeze` tests still use the engine's real database store. `freeze` changes rarely on its own. So step 1 is the first cut that shows the cost per part. The gain grows with each part that follows.

**The risk for production is low.** No query text and no workflow code changes. The full test suite and the deploy's health check judge it.

## 6. The parts after `freeze`, in this order

After step 1 I tell you its measured size. If it touched more than 190 files or edited more than 2,200 lines, twice the estimate, I come back to you before the next part. Otherwise I go on in this order:

| Order | Part | Job | Lines | Engine names it uses that are not exported | Uses by lower parts to cut first |
|---|---|---|---|---|---|
| 1 | `freeze` | cards for provider outages and caps | 1,816 | 48 | 0 |
| 2 | `agentdoc` | the engine runs the documentation tool records | 2,857 | 89 | 0 |
| 3 | `upkeep` with `routines` | the factory's scheduled jobs | 3,761 | 61 | 8 |
| 4 | `projects` with `dephealth` | registration of projects | 1,863 | 27 | 1 |
| 5 | `messenger` | messages to and from running agents | 3,700 | 41 | 6 |
| 6 | `digest` with the card editor | the card's texts | 4,287 | 157 | 9 |
| 7 | `proofs` | the proof tests of a card | 1,467 | 76 | 12 |

The lines of `freeze` were counted by hand in the code. The lines of the other parts come from the re-sorting program and are about 10% too high: for `freeze` it counted 1,972. Some names of the fifth column stay in the engine and are not exported, as 3 of the 48 for `freeze` do. "Uses by lower parts to cut first" are places where a part lower in the order, most of them in the core, uses this part. Each must move into the part or get the value handed down before the part can leave.

**Why this order.** `agentdoc` uses `upkeep`, `messenger`, `digest` and `proofs`, so it leaves first. `upkeep` and `routines` use each other, so they leave together. `projects` and `dephealth` share one type, so they leave together.

**Work the table does not show.** From step 3 on, parts own activities: the workflow calls 4 activities of `proofs` and 1 of `upkeep` by name. Each such part gets one registration function outside the engine that the program's start and the tests share. The shared struct holds five of these parts as fields, and each such field goes when its part leaves.

**`gates` and `roll` stay with the core.** The workflow calls 55 activities of `gates` by name. Such a call needs the activity's types inside the engine.

## 7. The core comes after the parts

After step 7 the engine is a fifth smaller and still holds 79% of its lines: 73,114 of 92,865. A change there still runs 28 packages of tests.

Most of the 109 dependencies start in four parts of the core: 87 of them, from `session` (32), `ladder` (32), `flow` (15) and `planning` (8). 29 of these 87 go up into the seven parts of section 6, and each step cuts its share first. The other 58 stay inside the core. They start in a few functions, for example `session.RunReport`, `ladder.salvage` and `flow.RunSession`.

I plan the core when the seven parts have left, with the same analysis on the smaller engine.

## 8. What is not known

- **The real size of step 1.** The 95 files are an estimate from the analysis, checked by a second agent that read the code.
- **How many names the engine exports in the end.** The seven parts use at most 392 distinct names that are not exported today. Each one that becomes exported is visible to every package, so the engine's surface grows.
- **The plan for the core.** Section 7.
