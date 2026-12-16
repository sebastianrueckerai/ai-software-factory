# Plan, 2026-12-16: the run engine, what is certain and what needs a trial

**What this plan asks you to approve:**

1. **Stage 1:** eleven small pull requests that remove dead code from the run engine and make eight of its decisions testable without a database. Their gain was estimated by the test audits of 2026-12-15: 600 to 700 lines of test setup go.
2. **One trial,** two to three working sessions, on one part of the engine. It answers whether the engine can be cut into layers at a fair cost. It changes nothing on `main`.

**What it does not ask for:** the cut into layers itself. I wrote that plan twice. A second agent checked each version against the code and showed that it promised more than the code supports. Section 4 says what it found. The trial is there to replace my estimates with a measured result.

**One earlier decision is given up for now.** The plan of 2026-12-09 said that at its end the engine's central type and its 250-method database interface "have no successor". Both still exist, and this plan does not remove them.

## 1. Words used here

- **The run engine:** the Go package `internal/factoryd`. It takes a card from a filed issue to a merged pull request. It has about 122,000 lines of production code.
- **A part:** a group of files in that package with one job, for example `roll` (deploys what merged) or `gates` (judges a card's result before the merge). The earlier plan sorted the engine into parts by file name.
- **A method of a part:** a function that belongs to the part's own type. The 14 part types have 738 methods with about 21,900 lines. The other 100,000 lines of the package are plain functions and other types in the parts' files.
- **An upward call:** a call from a part to a part that sits above it. `flow`, which steers a card through its stages, is at the top. `roll` is near the bottom. When `roll` calls `planning`, that is an upward call.
- **The shared struct:** one data structure with 69 fields that every part's type holds: the database, the git server's client, the settings, locks and caches.
- **A plain function:** a function that takes values and returns a value. It reads no database and calls no service. A test calls it with a table of inputs and expected outputs, and needs nothing else.

## 2. The fault

**The parts exist by name only.** Go enforces a border between packages: code in one package cannot reach into another except through what that package exports. Inside one package there is no border. All parts of the engine are in one package, so any line can call any other line.

And they do. Three measurements of the same thing:

| What was counted | Result | How |
|---|---|---|
| Calls between methods of different parts | 241 | Go type checker |
| Parts joined by those calls into one circle, where each can reach each other | 11 of 14 | Go type checker |
| Calls from a part's files up to a plain function in a higher part's files | about 664 | text search, by the second reviewer |

The first two numbers come from a program that I did not keep. The trial writes it again and keeps it in the repository, so the numbers can be made again.

**What this costs.** You named the goal on 2026-12-14: a change touches one part and needs additions to one test suite. Today:

- A change to any part can break any other, because nothing stops a call in any direction.
- A test of one part runs the code of the others. The test suites are sorted by part, but each one builds the whole engine.
- 17 test packages build the whole engine, most of them to call a few methods of one part.

**What is not the cause.** My first draft blamed the shared struct for large tests. That was wrong. Building the engine in a test takes two lines, 261 lines over all tests. A part that calls ten others needs them present, with one shared struct or with fourteen.

## 3. Stage 1: what is certain

Each piece is independent and small. None changes what the factory does, with one exception that piece 2 names.

**Piece 1: delete dead settings and fields. One pull request.**

- The setting `SandboxBaseImage` is read by no code, but the engine refuses to start when it is empty. It goes.
- Six fields of the shared struct are never set anywhere. They go. One of them was meant to let a test set the engine's clock. No test ever did, so the engine's clock function returns the real time, as it always has.
- 14 more fields are set once to a fixed value. Each becomes a constant, where the documentation tool allows it. That tool builds twelve partial engines with these fields at zero, and each must be checked.

**Piece 2: remove the one method that exists only for tests. One pull request.**

`SetTestEndpoints` sits in production code, and its comment says production never calls it. Six test packages call it. It sets the port of the agent's worker and the address of the git server, because the engine checks that address at start in a way a test cannot satisfy.

The address check moves to the program's start, where the address is read from the environment. The port becomes a normal setting. The method is deleted. The exception to "no change": the engine's constructor no longer refuses a bad git address. The program's start refuses it instead, before the engine is built.

**Piece 3: eight decisions become exported plain functions. Eight pull requests.**

The tests of a part live outside the engine's package, so they can call only what the package exports. Each of these decisions is either buried inside a method that needs a database, or it is a plain function already and is not exported:

| Decision | Today |
|---|---|
| Whether a plan has a cycle | plain already, not exported |
| The warning flags on a card's summary | plain already, not exported |
| When a freeze card closes, speaks or reopens. A freeze card tells you that a model provider is down. | inside a loop that reads and writes |
| Whether every criterion of a plan is carried by a card | inside the method that files the plan |
| Whether the ladder may merge. The ladder handles a stuck card. | inside the method that acts |
| Whether a branch has outlived its card | reachable only by building the whole engine |
| The pod, network and security settings of an agent's sandbox | plain already, reachable only through a session run |
| The masking of personal data in exported test data | reachable only through the exporter, with a database and an object store |

For each: the function is exported, its test becomes a table, and the tests that set up a database to reach it shrink or go.

**Piece 4: write the truth into the earlier plan. One pull request.**

Its text says the central type and the database interface are gone. One paragraph says they are not, and points here.

## 4. Why the cut into layers is not in this plan

The idea was this. Put the parts in a fixed order. Move the code that causes upward calls down to where it belongs. Then a part needs only the parts below it.

A helper measured the 241 calls between methods. In the best order, 92 point upward. It classed 83 of the 92 as "code in the wrong part" and 9 as real, where two parts do one job together. On that I wrote a plan of about 20 pull requests.

The second reviewer checked the plan against the code. These findings stand:

- **The count left out most of the code.** It covered calls between methods of the 14 part types. Those methods are 18 % of the package. Counting plain functions too, there are about 664 more upward calls. So "ten parts would call nothing above them" was false.
- **"In the wrong part" was decided by size, not by job.** The helper called a function misplaced when it and what it needs came to under 150 lines. Among the 68 functions it would have moved, 16 write to the database or the git server or call a model. One merges `main` into a branch. One is a registered model step. Those are not small helpers that sit in the wrong place by accident.
- **The one real knot is larger than I described.** When a card ends, five parts each do a piece of the work and call each other. I proposed to put those 33 methods into a new part at the bottom. 19 of the 33 are the code that re-plans a plan after a card fails. Moving them would split re-planning over two parts and put code at the bottom that restarts workflows at the top.
- **No test would change.** After all the moves, every test suite would still build the whole engine and run the same code.
- **The guard came last.** The plan ended with a check that refuses a new upward call. Ten pull requests of moves would have run before it, with nothing to measure them against.

So the direction may be right, and the plan was not. I do not know yet what a cut costs or what it gives.

## 5. The trial

**The question:** can one part be made to depend on nothing above it, at a cost that makes it worth doing for the others?

**The part:** `roll`. It has 34 methods. Four other parts call it. By the method count it calls upward 7 times. By the earlier plan's count of all names, it points upward 167 times. It is small enough to finish and typical enough to learn from.

**What the trial does,** on a branch that is not merged:

1. **Write the counter and keep it.** A program that uses the Go type checker and counts every upward use from one part's files: methods, plain functions, types and fields. It goes into the repository's existing check for layers, which runs on every pull request. From then on the count can only fall.
2. **Sort `roll`'s upward uses by job, by reading each one.** For each: does this code belong to `roll`'s job, to the higher part's job, or to something both use?
3. **Free `roll`.** Move what belongs lower. Leave what is real, and write it down.
4. **Try the border as structure.** Today every part's type holds the shared struct, and through it every other part. In the trial, `roll`'s type holds only what is below it. An upward call then does not compile. The second reviewer proposed this. Nobody has compiled it.
5. **Look at `roll`'s tests.** Can they build `roll` without the rest? Do they get smaller?

**What comes out:** four numbers and one sentence.

| Measure | Why it matters |
|---|---|
| Upward uses of `roll`, before and after | whether the part can be freed |
| Lines moved to free it | the cost for one part |
| Upward uses that are real and stay | whether a border can hold |
| Lines of `roll`'s test setup, before and after | whether tests gain |

The sentence: does the structure of step 4 compile and hold.

**How the trial decides:**

- If `roll` can be freed, the structure holds, and its tests shrink: I write the plan for the other parts with these numbers, bottom part first, and bring it to you.
- If `roll` can be freed and no test changes: the gain is only that a change cannot reach upward. I bring you the numbers, and you decide whether that is worth the cost.
- If `roll` cannot be freed without moving a large share of another part: the engine stays one block. Work on testability then continues by the pattern of stage 1, piece 3: one decision at a time becomes a plain function with a table test.

## 6. Cost

| Piece | Pull requests | Sessions |
|---|---|---|
| Stage 1, pieces 1, 2 and 4 | 3 | 2 |
| Stage 1, piece 3 | 8 | 4 |
| The trial | none merged, except the counter | 2 to 3 |

A session is one working session of mine with CI, as in the earlier split.

The factory's intake is closed and its autonomy is set to manual since the earlier plan started. Stage 1 and the trial do not need that. Whether intake opens again is your decision and is not part of this plan.

## 7. What is not known

- **The count of upward calls to plain functions,** about 664, is a text search by the reviewer. The trial's counter replaces it.
- **Whether the structure of trial step 4 compiles in reasonable time.** The earlier plan found that one way of nesting the part types made the compiler run for 17 minutes. This way is different, and it is untested.
- **The estimate of 600 to 700 test lines** for piece 3 is the sum of the audits' own estimates. I did not verify it.
- **Parts outside the 14.** The package also holds code for intake, projects, the freeze card and the documentation tool. They are not among the 14 part types, and no count here covers them.
