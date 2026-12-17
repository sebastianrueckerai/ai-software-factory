# Plan, 2026-12-17: cut the run engine further

## The answer

The engine can lose about 21,500 more lines in four steps. It holds 74,486 lines today and about 53,000 after them. I ask for your go on these steps:

1. The shared terms of the engine move into packages below it.
2. The workflow code becomes a package of its own.
3. Inside the engine, code moves to the group that uses it.
4. Four groups leave the engine: `monitor`, `chain`, `roll` and `intake`.

After this plan you can read the shared terms and the workflow code without the rest of the engine.

Five groups stay in the engine: `ladder`, `digest`, `proofs`, `gates` and `planning`. Taking them out needs a kind of change that no step has made so far. Section 3 gives the counts. After step 3 I measure again and bring you a design or the advice to leave them.

**This plan makes no test smaller and removes none.** Section 5 gives the reason and names what would make tests smaller.

I come back to you after step 3 in every case. Before that, only in the cases of section 7.

## Terms

- **Engine:** the Go package `internal/factoryd` of the code repository. It holds 162 files and 5,777 declarations today.
- **Declaration:** one named thing in the code: a function, a method, a type, a constant or a variable. All line counts in this plan are the lines of declarations. The engine has 74,486.
- **Group:** the files of the engine that share a file-name prefix, for example `gates_*.go`. The engine has 31 groups.
- **Shared term:** a type, a constant, a variable or a plain function, with its methods, that two or more groups use and that needs nothing of the engine. `Case`, `Plan` and `PlanProof` are shared terms.
- **The seven steps:** on 2026-12-16, seven parts left the engine. Each became a package that imports the engine, and the engine imports none of them.
- **Shared struct:** the Go type `runnerBase`, with 54 fields. Twelve types of the groups hold only a pointer to it. Through that pointer, each of the twelve can use every field of the struct and every method of the other eleven.
- **Workflow code:** the state machine that takes a card from issue to merge. It runs under Temporal, the tool that keeps a long task alive across restarts.
- **Activity:** one step that the workflow code calls by name, for example "RunSession" or "GatePolicy". The engine has 82.
- **Replay test:** a test that runs 16 recorded live cards through today's workflow code again. It fails when the workflow code would decide differently.
- **Program's start:** `cmd/factoryd`, the program that builds the engine and its parts when the factory starts.
- **Function value:** a function that the program's start puts into a field, so that lower code can call higher code without importing it. The engine has 6 today.
- **Order:** the groups in a list, top first, so that as few uses as possible point from a lower group to a higher one. A program computed the best order.
- **Upward use:** a use that points from a lower group to a higher one. Go forbids two packages that import each other. So a group can leave the engine only when no code that stays uses it.

## 1. What the measurement found

An agent measured the engine with the Go type checker at commit `2661a647e`. A second model checked my drafts three times against the measurement and the code. The fact files and the checks are working notes on this machine, not part of the repository.

| Measure | Value |
|---|---|
| Groups that use each other in a circle | 25 |
| Upward uses in the best order, today | 1,456 |
| Upward uses after steps 1 and 2 | 528 |
| Upward uses after all of step 3, counted by the second check | about 150 |

- **1,026 declarations with 5,879 lines are shared terms.** Each sits in one group's files, and other groups use it from there.
- **The workflow code is 309 declarations with 5,823 lines.** It uses no field of the shared struct, no database call and no method of a group. It calls the activities by name. Nothing in the engine uses it.
- **Two kinds of type exist in the groups.** The first kind is a plain type: the program's start builds it and gives it what it needs. The seven steps moved such types. `monitor` and `intake` are of this kind, and so are `chain` without 6 methods and `roll` without 33 methods. The second kind is a type that holds only the pointer to the shared struct. `ladder`, `digest`, `proofs`, `gates` and `planning` are of that kind, with 409 methods. No type of that kind has left the engine yet.
- **The store,** the code that reads and writes the database, has an interface of 248 calls and one implementation. For 158 of the calls, only one group has callers. The count matched 115 of 497 calls by name, not by signature.

## 2. The steps

### Step 1: the shared terms move below the engine

Size: 1,026 declarations, 5,879 lines.

The rule for such a package: it holds the types, constants and plain functions of one subject, and its name is the subject. A declaration that only one group uses stays with that group.

The packages, in the folder `internal/words/`:

| Package | Subject | Declarations |
|---|---|---|
| `cases` | cases, answers, and the briefs of card sources | 405 |
| `gateresults` | results of the gates and the rows of proofs | 112 |
| `activityio` | inputs, results and signals of the activities | 105 |
| `stepnames` | the names of the activities and signals | 90 |
| `sessionfacts` | facts of a session and its worker | 83 |
| `plans` | plans, cards and criteria | 60 |
| `casekinds` | the kinds of a case | 46 |
| `alerts` | alerts and intake events | 44 |
| `carddigest` | the digest of a card | 34 |
| `money` | spend and caps | 17 |

14 more declarations about tasks join the package `internal/kernel`, which holds the names of tasks, projects and events today. 16 declarations fit no subject. Each goes to `kernel`, or to the lowest of the ten packages that uses it.

The measurement proposed the subjects from the file names and from which declarations use each other. Between the ten packages, imports go one way only. The third check confirmed that, and that no package name is taken.

A program moves the declarations and writes the package name before each use. The seven steps used such a program.

| What changes | Count |
|---|---|
| Names that become exported | 219 |
| Struct fields that become exported | 49 |
| Uses in the engine that get a package name | 7,169 |
| Uses between the ten packages that get a package name | 314 |
| Uses in other packages and in tests that get a new package name | 4,234 |
| Files touched outside the engine | 350 |
| Local variables named `cases`, `plans` or `money`, which get a new name | about 58 |

Two things can change behaviour, and each gets a check:

- **Stored data.** Two of the 49 fields belong to types that are written as JSON, one of them into the database. Each gets the tag `json:"-"`, and a test compares the JSON before and after.
- **One variable is filled at program start** from a list that is not a shared term. Its filling stays in the engine.

### Step 2: the workflow code becomes a package

Size: 309 declarations with 5,823 lines, and 99 declarations with 525 lines that only the workflow code uses.

The package is `internal/taskflow`. It imports the packages of step 1 and nothing of the engine. The activities stay in the engine. The workflow code calls them by their names, and no name changes. The replay test must pass with the same recorded cards.

The second check went through the rules of Temporal: the registered name of the workflow, the names of the signals and the error types are all fixed strings, so the move changes none.

Three things move with the code: the constant `FollowWaitTimeout`, two test files that test the state machine from inside the engine, and 25 links of the evidence page to engine files.

### Step 3: inside the engine, code moves to the group that uses it

Nothing is exported in this step, and no type is added.

| What moves | Declarations |
|---|---|
| Declarations in group files that the store, the configuration and five more pieces shared by all groups use: to those pieces | 289 |
| Declarations that one lower group uses: to that group, with what they need | 230 |
| Session methods in the file `runner.go`: to session files | 60 |
| Six functions that open and close cards, which seven groups call: to one place below those groups | 33 |
| The rest of `messenger`: into `session`, its main caller | 26 |
| Fields of the shared struct that are one group's own state: into that group's type | 25 |
| Database calls that only `freeze` and the program's start make: to those callers | 5 |
| The database call `Session`, which nothing calls: deleted | 1 |

The counts 230 and 33 are the second check's.

### Step 4: four groups leave the engine

Each becomes a package that imports the engine, by the method of the seven steps. One group per pull request, in this order:

| Group | Lines that leave | Declarations to cut first |
|---|---|---|
| `monitor` | 350 | 0 |
| `chain` | about 3,300 | 18 |
| `roll` | about 2,370 | 23 |
| `intake` | 3,290 | 32 |

"Declarations to cut first" are the group's declarations that code staying in the engine uses. By the measurement, 13 of the 18 of `chain` and 17 of those of `roll` can move into the engine as they are. The counts 23 and 32 and the two "about" values are the checks' counts.

`monitor` and `intake` leave whole. `chain` has 6 methods and `roll` has 33 on a type that points at the shared struct. Those methods stay in the engine with what they use: about 400 lines of `chain` and about 1,640 lines of `roll`.

For each group, the database calls that only it makes move to a type of its own. `freeze`, `upkeep` and `projects` each have such a type since the seven steps.

## 3. The five groups that stay, and why

`ladder`, `digest`, `proofs`, `gates` and `planning` hold about 27,700 lines. Three things set them apart from everything moved so far:

- **Their types point at the shared struct,** which is not exported. Outside the engine they need a type of their own, and the eight shared fields and seven shared methods of the struct must be exported.
- **Code below them calls 33 of their methods.** Each such method must move down or become a function value. For all groups together, the second check estimates that a little under half must become function values. The engine has 6 today.
- **About 385 of their declarations that are not exported are used across the new borders.**

The counts 33 and 385 are the checks', not the measurement's. They already assume steps 1 and 2. Only the moves of step 3 can lower them.

So I do not ask for these five now. After step 3 I measure again and bring you one of two answers: a design for the first of the five with its counts, or the advice to keep the five together in the engine. Step 4 goes on while you read that answer.

## 4. What stays in the engine

| State | Lines in the engine |
|---|---|
| Today | 74,486 |
| After steps 1 to 4 | about 53,000 |
| If the five groups also left | about 25,400 |

The last two values are worked out from the measurement and the checks' counts. What stays in every case: the store, `session`, the activities of the `workflow` group, the methods of `chain` and `roll` named above, and 15 small groups of 1,373 lines together. `session` runs the agents in their sandboxes, and every group above it uses it.

## 5. What this gives for the tests

It makes no test smaller and removes none.

- **The tests of a group build as much as today.** 281 of the 344 tests of the engine's groups use the database, and all of them import the engine. A group that leaves the engine still imports it.
- **A change to the workflow code reruns fewer test packages:** 7 and its own, where a change to the engine reruns 26 of 71 today. The 7 is worked out from the imports, not measured.
- **For the four groups of step 4, fewer test packages rerun only if other test packages do not run their methods.** For `roll` they do: by the second check's count, 9 of the 10 test packages of the engine's groups hold a test that reaches a `roll` method.

A test gets smaller only when it builds one group against stand-ins of the groups below it. The measurement says how many tests that could reach: of the 344, 192 run the methods of at most one group, and 70 run seven or more and stay as they are. This split comes from following calls in the test code. Only 5 of the 344 tests were read.

The code base has no stand-in for the store today, and this plan adds none. A stand-in is a second implementation. It must change with every change to the store. You decide whether to add stand-ins. I ask you for that with the answer after step 3, when the counts are known.

## 6. What this gives for a reader

- **After step 1:** each shared term has one home, by subject. To learn what a case is, you read `cases`.
- **After step 2:** the state machine of a card is one package of about 6,300 lines.
- **After step 3:** a declaration that one group uses sits in that group's files, and the shared struct has at most 29 fields, not 54.
- **After step 4:** four more groups are packages. Their exported names are their interface.

## 7. When I come back to you before the end of a step

| Step | I come back if |
|---|---|
| 1 | more than 2,052 declarations move |
| 1 | stored JSON differs after the move |
| 2 | more than 816 declarations move |
| 2 | the replay test needs a changed recording |
| 3 | more than 1,338 declarations move |
| 4, `monitor` | more than 10 declarations must be cut first |
| 4, `chain`, `roll`, `intake` | more than twice the group's count must be cut first |
| 4, each group | more than 3 new function values are needed |

## 8. What is not known

- **Whether each move compiles.** The measurement says what uses what. No move was tried.
- **The cut of the shared terms by subject.** It starts from file names. At the start of step 1 I check each package and may move a declaration to another one.
- **The 528 upward uses after steps 1 and 2.** They were measured on a set of shared terms that was 124 declarations larger, and not measured again.
- **Uses the measurement cannot see:** values passed as `any`, and names written in strings, such as the names in the lists of the documentation tool `cmd/agentdoc`. The seven steps met five kinds of such strings. Each step searches for all five.
- **The counts that come from the checks,** each marked above. The second model derived them from the raw data of the measurement. Nobody checked them a second time.

## 9. Result, 2026-12-17

All four steps are built, merged and deployed. One cut was added after the measurement of step 3.

| Step | Pull requests | What was built | Size |
|---|---|---|---|
| 1 | #2858, #2861, #2864, #2867 | Ten packages of shared terms under `internal/words/`, and 19 declarations in `internal/kernel` | 1,022 declarations |
| 2 | #2870 | `internal/taskflow`, the state machine of a card, in 14 files | 8,547 lines |
| 3 | #2873, #2874 | Inside the engine: the base in 28 files, each declaration with its group, the session's code out of `runner.go`, `messenger` into `session`, 28 fields onto their parts | 928 declarations |
| 4 | #2879, #2882, #2883, #2886 | `monitor`, `intake`, `chain` and `roll` as packages on top of the engine | 11,725 lines |
| Added | #2891 | `internal/words/cardfaces`, the vocabulary of a card, in 5 files | 258 declarations |

**The engine went from 98,306 lines in 162 files to 67,285 lines in 157 files.** That is 32% less.

**The packages below and beside it:**

| Packages | Files | Lines |
|---|---|---|
| The eleven under `internal/words/` | 87 | 12,105 |
| `internal/taskflow` | 14 | 8,547 |

**What a change reruns now.** Measured with `go list -test -deps` at commit `0152b2bfb`. The module has 72 packages with tests.

| A change in | Test packages before | Test packages after |
|---|---|---|
| The engine | 26 | 25 |
| `monitor` | 26 | 5 |
| `intake` | 26 | 15 |
| `chain` | 26 | 17 |
| `roll` | 26 | 18 |
| The state machine | 26 | 12 |

"Before" is the count for the engine, because all of this code sat in it.

**What differs from the plan:**

- **Step 3 moved 928 declarations,** where the plan's table listed 669. The ceiling was 1,338.
- **After step 3, 311 uses point upward.** The plan said about 150. That number was an estimate.
- **The shared struct has 25 fields,** where the plan said at most 29. The store's interface has 242 calls, six less.
- **No group of step 4 needed a function value.** The plan allowed three per group. 87 names of the engine became exported for the four groups.
- **The heal pass moved into the intake package.** It calls four methods of the intake, one more than a group may take as function values.
- **`AuthorStanding` stayed in the engine.** In the kernel it would have made the kernel import the agent harness.
- **One constant moved with its block.** `FieldFixed` counts up from zero with five shared terms.
- **The plan worked out 8 test packages for a change to the state machine. The count is 12.**

**The five groups that stay.** `ladder`, `gates`, `planning`, `proofs` and the reader of `digest` hold 31,941 lines, 47% of the engine. None can become a package on top within the limit of three function values. Each has 11 to 24 methods that other groups call, and the four larger ones call 85 of each other's methods. A further cut needs a design that turns these calls into data.

**Not done:**

- No test got smaller. A test of one of the five groups still builds the whole engine.
- The trial cannot try a new minor version of Forgejo, Temporal or LiteLLM.
