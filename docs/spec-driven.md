# The spec-driven process, in short

This is how the factory turns a roadmap item or an issue into merged code. The human's own words become the plan's intent. A planner turns them into a spec, criteria and cards, one stored item at a time. The claims and numbers of the criteria are fixed before any work starts. A plan runs in stages. Each stage builds on a branch of its own and reaches main in one merge. Each card writes the tests of the criteria it carries, and its own gate runs them before it merges. A prover that the builders never meet writes a hidden test for each extra promise a human kept. One gate on each stage's last card runs every test on the assembled feature. This file brings a reader up to speed or serves as a reminder. The full design, the market research and every source sit in [the concept](spec-intake-concept-2026-10-16.md).

## The model in one picture

```mermaid
flowchart TD
    item["An issue or a roadmap item, as a plan card"] --> intent["The intent: the human's own words"]
    item --> planner["The planner stores the spec, stages, criteria and cards"]
    intent -.->|"read beside each spec change"| planner
    planner --> confirm["The human confirms the stage and keeps or drops each extra promise"]
    confirm --> cards["The stage's cards: each writes the tests of the criteria it carries, and its gate runs them before it merges into the stage's branch"]
    confirm --> prover["The prover: one hidden test per kept extra promise"]
    cards --> gate["The stage's integration card: the criteria gate runs every test"]
    prover --> gate
    gate --> merge["The stage merge: one pull request from the stage's branch into main"]
    merge -->|"a stage ahead"| turn["Stage turn: the planner plans the next stage"]
    turn --> confirm
    merge -->|"no stage ahead"| done["Every criterion met or waived: the plan closes"]
    cards -.->|"a criterion or the spec turns out wrong"| question["A question, or a replan"]
    question -.-> planner
```

Two refinements the picture needs:

1. A criterion is not done when its card merges. The gate of a card that carries a criterion's test runs it on the card's head, and a missing or red test holds the merge. That run settles the card, never a criterion. The verdict comes on the stage's integration card, because most criteria are only testable on the assembled feature. A card whose session ends without a push closes on the proofs of the criteria it cites, run at the branch it merges into. That run also settles the card, never a criterion.
2. Foundation cards cite no criterion. They build the contracts the other cards build on.

## Who settles a criterion

Every criterion says who settles it. The criteria belong to the plan, not to a stage. There are four kinds:

| Kind | The proof | Who writes it | Who settles it | When |
|---|---|---|---|---|
| test | one test, named by its suite and its test's name | the card that carries the criterion | the runner, from the test's report | on the carrying card before its merge, and at its stage's and each later integration card's gate |
| invariant | a suite the repository already has, for example every test under `./...`, which must stay green | nobody, the suite is there | the runner, from the suite's report | the same |
| judgement | an artifact a test writes, and a pinned prompt | the prover writes the test, the planner the prompt | one model call over the artifact | at the integration card's gate |
| human | an artifact a test writes, or the evidence the criterion names | the prover, or the planner's text | the human, on a page of the merge's ask | before the integration card's merge |

A test criterion carries a claim, inputs, expected numbers, its suite and its test's name. A card carries it when the card cites it and lists a directory that holds its suite. The carrying card writes that test, at that name in that suite, to those inputs and numbers. When several cards carry it, the first to work on it writes it, the others extend it, and the gate of the last of them to merge runs it. The integration card carries a criterion only when no other card of its stage cites it, so a test that only the assembled feature can pass is the integration card's to write. The store refuses a test criterion whose suite lies in a `proofs` directory at any depth, since the prover writes the hidden tests there. An invariant carries its suite. A judgement carries its claim, what its artifact must show and a pinned prompt. A human criterion carries its claim and the evidence the human reads. Every criterion also carries its promise: the claim in one plain line, which every ask shows in place of the claim. The planner's store refuses a criterion that lacks a field of its kind or its promise.

An extra promise is a claim the planner's list missed. It is not a criterion: the prover writes its hidden test, and the runner settles it at the integration card's gate.

The line between judgement and human is fuzzy and the human draws it. The planner drafts the cheap judgement by default, and the human can move a criterion between the two kinds at any time. At full auto the planner cannot file the kind human. `put_criterion` refuses it, says that no human checks a criterion there, and asks for what a test can show under another kind. A human criterion filed below full auto stays, and the gate judges it as before.

## How the planner works

The planner works in small stored steps. Each tool call stores one item in a draft that factoryd keeps: `put_spec` the spec, `put_stage` a stage, `put_criterion` a criterion, `put_card` a card's row, `write_brief` and `edit_brief` a card's brief. `plan_list` and `plan_read` read the draft, and `plan_drop` takes one item out with a reason. Each put answers with the findings of the checks that read that item alone. `file_spec`, `file_criteria`, `file_cards` and `file_replan` hand the draft in, and a hand-in that passes ends the session. A session that is cut loses only the call in flight.

The planner sizes each card by the direct track's line bound, 600 changed lines by default, which its brief states as a fact. Only the merge gate measures a change's size, once, on the final diff. A planner session has 4 hours, and a card's sessions have 8 hours of agent time together. Both are configuration.

## A change, end to end

1. A roadmap item or an issue becomes a plan card. Its text joins the plan's intent when a human wrote it.
2. The planner reads the repository and stores the spec: the outcome, a glossary, whether the work changes the manifests under `deploy/`, the stages and the criteria. It then attacks its own draft once, looking for contradictions, ambiguity and missing edge cases, and turns each finding into a question. A question offers 2 to 5 choices, each with one line on what it changes, and "Answer in my words". The planner names one choice as recommended and builds the plan on it. Before the question asks, a label step says of each choice whether a plan that follows it stays inside what was asked, narrows it, widens it or contradicts it. When every answer is the recommended choice, the plan files as it stands. Any other answer sends the plan back to the planner.
3. A proposer model reads the revision and writes extra promises for the criteria that no earlier answered round asked about. So each criterion is asked about once, and a revision that changes only cards and briefs asks for none. Each promise is a claim with inputs and expected numbers and no code.
4. The confirmation asks the human "Confirm plan “X” with N cards and M promises?", or "Confirm stage i of n of plan “X”, with N cards and M promises?" for a plan of more than one stage. The human answers "Confirm the plan", or "Ask for changes" with a note that goes to the planner. Each extra promise asks on a page of its own, "Keep it" or "Drop it". The criteria are fixed at the answered revision. The confirmation says that the drafted cards have their briefs, and that each is filed as an issue once the plan is confirmed.
5. The stage's cards file in dependency order, foundation cards first and the integration card last. Every criterion the stage brings in is cited by a card of the stage, each test criterion is carried by one, and every feature card cites one. factoryd writes the integration card's acceptance items, one per criterion the stage brings in. When the spec changes the manifests under `deploy/`, one card has `deploy/` in its directories. The hand-in refuses a broken or incomplete stage before any work starts. A card starts once the cards it depends on have merged into the branch it starts from. While main is red, no card starts its first session, and the card says that it waits on main.
6. Once the stage's foundation card merges, or at once for a stage without one, the prover writes its tests on main: one per kept extra promise, and one per judgement and human criterion that writes the artifact. Its guide names the running stage and its cards, since a test runs at that stage's gate and reaches only what main and those cards build. The prover files its tests through `file_proofs`, one or more a call, and the call checks each test on its own. The session ends once every test the plan owes is filed. factoryd then runs each filed test once at main, once main is green, in a runner pod and stores it with its result there: failed, passed or did not build. Main holds none of the stage's cards, so a right test may fail, pass or not build there, and no result sends a test back. The call refuses only a fault of the filing itself: a path outside a proofs directory, a suite that does not hold its path, or a Go file that does not parse or declares no test of the declared name. If the plan still owes a test no session filed, the prover's next session starts from what the plan's store holds and what it still owes. A stored test stands while the plan keeps its claim, inputs and numbers, and a revision that changes them owes the test again. The tests live in the database alone.
7. The cards run their gates: sessions, policy, checks, review, criteria, approval, merge. Each card writes the tests of the criteria it carries and makes them pass. The agent chooses which tests it runs while it works. When it ends, the factory runs the repository's `bash check changed` before it pushes. A failure goes back into the same session with the check's output. A pass pushes the work. At 840 seconds the factory pushes with no verdict, and the pull request's checks decide. Once no other carrier of a criterion still has to merge, the card's own criteria gate runs its test on the card's head before the merge into the stage's branch, and a missing or red test goes back to the card's session. A test that two versions of the card's work still lack under its name raises a flag, and the judge can send the plan back to the planner. The model review returns findings, which hold the merge, and follow-ups, which do not. A session answers a finding with `answer_finding`: fixed, or refuted with evidence that code reads. Its hand-in is refused while a finding has no answer. The next review rules on each finding of its last round by its id, and only the review decides whether a finding stays open. A finding it keeps against evidence that code read goes to a human once, with "Overrule the review". Only a human overrules a review. From the second round on, the review also reads the diff since the head that the last round judged. A new finding holds the merge only when it quotes a line of that diff. A fault in older code is a follow-up, and after the merge the factory files these follow-ups as one card.
8. On the integration card the criteria gate runs every test of every current criterion, an earlier stage's too, and every hidden test, in one sandbox, through `bash check test`, reads each JUnit report and writes each criterion's verdict. While the plan still owes a test that its prover may store, the gate waits. factoryd holds that wait itself, asks nobody, and runs the gate again once no owed test can still come. The card says that it waits, and for how many tests. The gate waits the same way while a test that passed at main has no answer of what it asserts. A green hidden test meets its promise, blind. Any other outcome opens the test: the next session gets its code and its output, commits it at its path, and fixes the work or the test, or raises a question. A model judges each judgement criterion's artifact with its pinned prompt, but only the artifact of a test that passed. A test that did not pass opens like any other red test, and no model reads its artifact.
9. Below full auto the human settles each human criterion on its own page of the merge's ask (at full auto the criteria gate judges its artifact as it judges a judgement criterion, with the evidence line read as what the plan says a human sees): "It is met", "It is not met" with words that go back to the builder, or "Drop this promise" with a reason. "Merge it" opens once every criterion has a verdict.
10. The integration card's pull request then merges the stage's branch into main. When a stage ahead remains, the planner takes a stage turn on the code as it is then (next section), once main is green. When none remains and every criterion is met or waived, the plan closes.

## Stages

A plan holds its work in stages, blocks of work in build order. The planner decides what goes first and says why (`order_why`). Each stage has its own cards, its own integration card and its own gate. The bounds on cards and criteria hold per stage: in the spec process a stage files at most 20 cards and adds or replaces at most 20 criteria. A plan has no bound on its number of stages.

```mermaid
flowchart TD
    plan["The planner stores every stage, then plans the first stage's cards"] --> board["The board: real cards for the running stage, one stage card per stage ahead"]
    board --> build["The running stage's cards build and merge into the stage's branch"]
    build --> gate["The stage's integration card: its gate passes"]
    gate --> merge["The stage merge into main"]
    merge -->|"a stage ahead"| turn["Stage turn: add, replace or retire criteria, then plan the cards"]
    turn --> board
    merge -->|"the last stage"| close["The plan closes"]
```

A stage ahead holds a title and a summary, and the board shows it as one coarse card with no invented detail. Its cards are planned only at its turn, on top of what the stages before it built. A stage turn adds criteria, replaces one under a new id that names the old one in `replaces`, or retires one. A criterion a merged card cites can still be replaced: the merged card's citation then reads as the criterion that replaced it. A human's "It is met" on a human criterion carries to the next stage, unless a card of that stage works on the criterion again.

From the end of a stage's last card until the factory's next step, the stage ends. It is judging while its criteria gate is due or runs, and settled once every criterion is met or waived. A replan that a human or the project agent asks for, by any door, and a restart of the plan are refused then, and the refusal names the state and what the factory does next. The plan and the board's stage card show the state.

Nothing a human asked for is dropped or deferred by a model. The planner names what it leaves undone, and the confirmation shows it. A revision that narrows what was asked goes to a human first (see "When the spec changes"). Only a human takes a part out.

### The stage's branch

The cards of a stage build on the branch `stage-<plan>-r<revision>` and merge into it with no human once their gates pass. The integration card opens the one pull request from that branch into main. Its review reads only what no card's review read: its own commits and how it resolved the conflicts with main. At most one ask goes to a human there, and it lists each card's risk class, migrations and paths. At full auto no human is asked, except for a few classes: a migration that removes data, the prompts, the policy tree, the agent instruction files and the runner's files. A change to a file that steers later sessions, such as `AGENTS.md` or `check`, asks a human at the stage card itself, before those cards start. A merged stage card shows that it waits for its stage's merge into main, and it is done once main holds the stage.

A plan that closes stops its cards: from then on none of them starts or merges, also not the stage's pull request into main. The work that did not reach main stays on the branch `salvage/<plan>`, and a retry of such a card is refused.

The plan card shows what the plan cost, a row per stage to the cent and the total.

## The asks a human answers

Each ask of the process is a card in Needs you. Its face comes from the one face register in the code ([architecture.md](architecture.md), section 5.9): one question, a why line that says what stays blocked until the ask is settled, a story of what the plan promised, what happened and what is left, and 2 to 4 answers whose labels come from one vocabulary. An ask about several promises shows one page per promise.

An ask climbs a ladder before it reaches a human. Rung 0 is factoryd's code, rung 1 the check-in, rung 2 the project agent, rung 3 the human. At full auto the project agent is the last rung. It answers a plan's questions with an answer that stays inside what was asked, keeps or drops each open extra promise, confirms a revision that takes nothing off main, decides a goal conflict a check-in names, waives a criterion and confirms the delivered cards on a plan's criteria case. The ask of a confirmation says why it is the agent's: the project runs at full auto, the revision takes nothing off main, and it keeps no change of the spec's outcome past what was asked. A hand-up passes to a human only on a case code makes a human's. Any other hand-up names its reason: intent, money or credential. Below full auto nothing of this changed. The asks of one revision are one judgment, which the agent answers in one `answer` call. A wake on a plan's question gets a short list of tools: reads of the card, the plan and its sessions, `answer` and `hand_up`. The agent's turn on a case has 10 minutes, which code measures (`case_turn_time`). Past them, one last call may only answer the case or hand it to a human with `hand_up`, and a case still open after that call goes to a human at once, once a refused call has had another last call to read its refusal, up to five more. A first call cut at its output limit runs again at low thinking depth with all tools, and only a second cut goes to the last call. An answer that cannot be undone, as a replan or a close, runs on the agent's second call with `confirm: true`: the first says what it will do and acts on nothing. An act of the agent is recorded as the agent's and runs with the agent's rights, also inside a chat turn a human started. Only a human's press carries a human's rights. The table gives each ask's question and answers.

| Ask | Question | Answers |
|---|---|---|
| Plan question | the planner's question | the planner's choices, the recommended one first, each with its change line and its label as its effect, and "Answer in my words" |
| Plan confirmation | "Confirm plan “X” with N cards and M promises?" | "Confirm the plan", "Ask for changes" |
| Stage confirmation | "Confirm stage i of n of plan “X”, with N cards and M promises?" | "Confirm the plan", "Ask for changes" |
| Confirmation that takes cards off main | "Confirm plan “X” with N cards and M promises, and take #A off main?" | "Confirm the plan", whose effect names the cards that leave main, and "Ask for changes" |
| Extra promise | "Keep the extra promise “claim” for plan “X”?" | "Keep it", "Drop it" |
| Change past what was asked | "Plan “X” narrows what was asked. Keep the change?", or widens, or contradicts | "Keep the change", "Undo the change", or an answer in the human's words |
| Promises not met, one page each | "Plan “X” finished, but O of M promises are not met. Settle each one." | "Build the missing part" with its price, "Drop this promise", and "It is met" on a promise a human judges |
| Promises no test checked, one page each | "Plan “X” finished, but no test checked its N promises. Settle each one." | "Run the tests now" where a run can check the promise, else "Build the missing part", and "Drop this promise". A promise a human judges takes "It is met", "It is not met" and "Drop this promise" |
| A failed plan | "This plan failed. Start its last step again, or end the plan?" | "Try the failed card again", "End the failed card" |
| Merge | "Merge “title”?" | "Merge it", "Send it back", "Reject and close it" |
| Merge with red checks | "The checks of “title” are red. Send it back to its agent?" | "Send it back", "Reject and close it" |
| Factory pull request with red checks | "The checks of “title” are red. Run them again, or close it?" | "Run the failed checks again", "Reject and close it" |
| A promise a human judges, one page each before the merge | "Is this promise of the plan met?" | "It is met", "It is not met", "Drop this promise" |
| Plan card closed with promises open | "Close plan “X” and drop its N open promises?" | "Drop them and close", "Keep the plan open" |

Only a human gives an answer to the planner's question that does not stay inside what was asked, so a question with no such choice goes to a human at once. While a question of the planner is open, the agent's only act on the plan is to answer it. Only a human answers a change of the spec's outcome past what was asked, at full auto too. At full auto the agent answers any other change past what was asked. Dropping extra promises takes a list: the answer names each promise it drops. The page of a promise no test checked says why no test ran, for example "The last card, #2011, closed without a merge, so the factory never ran the plan's tests." "Run the tests now" runs the plan's tests through the criteria gate's own path, with its money guard and its records, and only an approver may press it. On the checks of a factory pull request whose class keeps a human, the agent's one act is to run the failed checks again, once per head. A failed plan's card also offers Retry and Close. A queued prover or screening on the plan's card offers Close too. No ask holds a colon, and no ask names an answer it does not offer.

### An ask closes itself when its reason goes away

An ask stands for a reason. When the reason ends, the factory closes the ask and the work goes on, with no human. A stopped checks wait goes on once its checks are green. A cap's ask closes once the cap no longer binds. A card that the model provider stopped goes on once a call on its model answers again. The step that closes an ask reads facts and calls no model, and it runs every minute on each open ask. When a guard refuses the close, one line in the card's life says why. A press whose own work ended the ask it was posted on, such as a replan that withdraws the ask, is a success: the answer gives the text of what ran, and the record names who pressed. A card whose dependency a pending replan stopped waits with no ask, under the line "waits for the revision of plan #P that replaces #k", and moves to the card that carries the work on once the revision files. An ask that no agent could judge, because the provider refused its calls, goes back to the factory agent once the provider answers, after each such refusal. Only an ask that needs a real decision waits for its answer. [architecture.md](architecture.md), section 5.9, lists the facts.

## Extra promises: one blind try, then the blindfold comes off

An extra promise, also called a hold-out, is a claim the planner's list missed. The planner can read its claim. Its hidden test stays out of every planner and builder read until it ran once at the gate, and it is public after.

```mermaid
flowchart TD
    A["After a revision, a proposer model writes extra promises for the criteria no round asked about yet"] --> B["A human keeps or drops each"]
    B --> C["The prover writes one hidden test per kept promise and files each on its own"]
    C --> D["factoryd runs each once at main in a runner pod"]
    D -->|"each test, with its result at main"| E["Stored on the plan, outside every workspace"]
    E -->|"once the plan owes no test, or its prover has ended"| J["A review model judges each test against the plan's cards"]
    J -->|"broken or beyond its claim, the first time"| C
    J -->|"an extra promise the cards cannot pass: the ladder may send it back once"| C
    J -->|"can pass"| F["The criteria gate runs it on the integration card's head, blind"]
    F -->|"green"| G["Met: the work passed a test it never saw"]
    F -->|"red, missing, skipped or no report"| H["Opened: the builder gets the test's code and its output"]
    H --> I["The builder fixes the work or the test, or raises a question"]
```

The blindness is construction, not a rule: no brief carries a hidden test and no sandbox holds it before its run. One blind try, then the blindfold comes off, whatever the outcome. A test will sometimes be wrong and the work will sometimes drift for good reason, and the builder, the review and the human answer which in the open. The review and the card's drawer compare each opened test with the plan's test: the stored code for the card whose gate opened it, and the file at the merge base for every later card. So a change of the test belongs to the pull request that makes it. A weakened test is a finding unless the builder's summary says why. Each met row records blind or open.

A run at main cannot tell whether the cards can ever make a test pass. So once the plan owes no test, or its prover has ended for good, a review model judges the stored tests against the plan's cards in one call. It reads the stages up to the running one and no stage ahead, since the running stage's gate runs every test: a test that needs a stage ahead cannot pass. A test it finds broken before it checks its claim, through a wrong import, set-up or path, or one that checks more than its claim says, goes back to the prover once. The prover files it again with the judgment's reason and recommendation, and the judgment runs on it again, while the gate waits. A verdict that the cards cannot pass a test holds for its own revision of the plan. After a new revision the prover's run runs each such test again, as stored, and the judgment judges the new result. Only a second failure is settled as below: a broken test opens at the gate without a blind try. A test that passed at main waits for the judgment's answer of what it asserts: its claim, or nothing. A test that asserts its claim gets its blind try. A test that asserts nothing opens without one, and so does a test whose judgment ended with no answer after three failed calls. The opened test's finding carries the judgment's reason. A criterion's test the cards cannot pass, or that is still beyond its claim, goes back to the planner once. An extra promise the cards cannot pass climbs the ladder, which may drop it or send its test back to the prover once, with a note on what to check, while one of its extra promises has a stored test that never went back. The offers on the ladder's case say what each action does to the tests: settling names every extra promise of the ask and changes no test, sending back returns tests to the prover, and dropping takes promises off the plan, each with its test. The prover's next brief holds the test's code, the review model's finding and that note. A judgement can still be wrong. When the integration card's sessions cannot make an opened hidden test pass and the card asks for help, its ask also offers "Drop what cannot pass" for each opened test that no gate found met.

A human can drop a kept extra promise at any time before a gate found its test green, with a reason. The agent cannot: it tells the human why the promise should go. When the dropped promise's test was opened on a card, the card's next session removes the test's file from its branch, so the checks no longer run it.

## When the spec changes

```mermaid
flowchart TD
    wrong["A criterion, its test or the spec turns out wrong"] --> q["The card raises a question. No card rewrites a criterion silently"]
    q --> replan["The planner files a revision: add, replace or retire criteria"]
    replan --> check["One label call compares the spec's change with the intent"]
    check -->|"inside"| files["The revision files. Nobody is asked"]
    check -->|"narrows, widens or contradicts"| human["A human: Keep the change, or Undo the change"]
    human -->|"keep"| files
    human -->|"undo"| replan
    files --> cards["Cards not started get the new entry. A started card keeps its entry or is dropped with a reason"]
```

The intent is the human's own words addressed to the plan: the issue, the answers to its questions, change requests, replan notes and messages to its running planner. A model's words never join it, nor do words that came through the chat, since the project agent wrote them. When a revision changes the spec, one label call reads each change with its text before and after, compares it against the intent and answers `inside`, `narrows`, `widens` or `contradicts`. `inside` asks nobody. Any other label, or a call that gave none, becomes a question for a human. There is one such check, when the revision is filed.

Criterion ids never change after the criteria are fixed. An id that changed its definition would make every record that cites it a lie, so a change is always a new id that names the old one in `replaces`, and the revision is visible on the plan. A card leaves the plan only by `plan_drop` with its reason, never by omission. A card that a newer revision dropped cannot merge. When the repair of a red main takes a merged card's work off main, the work is filed again as a card that takes its place in the open plan, and the plan waits for it.

A replan stops only the card it names, and the plan's other running cards go on. The planner drops a card in work only with `stops_running`, which says that it stops the card on purpose. While the new revision is not filed, the plan's cards that have not started wait.

## What the factory does that others do not

Other spec-driven tools leave the spec as text a model reads against the code, once, at the end. The factory does four things differently, and each has a reason.

**The criteria are data, not prose.** Each criterion carries an id, a kind and the fields of the kind. So programs do the bookkeeping: the hand-in refuses a stage that forgets a criterion, and the gate runs each test and reads its report. A program cannot forget a test, skip a run or invent a result. A model asked the same question can.

**The claim is fixed before the code exists.** The claims and numbers are fixed at the confirmation, before any card starts. The card's test must meet those inputs and numbers, so the test cannot bend to the code. The extra promises go further: the prover writes their tests on main before the feature exists, and a review model judges each test that already passes there.

**One blind try, then full view.** The hidden tests are blind by construction, and one that is red, missing or skipped opens to the builder with its code and its output, in full view. A test kept hidden with no way to answer it goes wrong in the open: the one large deployment of hidden tests, SWE-bench Verified, rejected correct solutions and was abandoned.

**Nothing is rewritten silently.** Ids never change, revisions are recorded, a change past the intent asks a human, and a dropped card cannot merge. Rewriting a test quietly is how a spec dies: the code drifts, the spec text follows it, and no record says it happened. An opened test that a pull request changes shows beside the plan's test, in that pull request's review and in the drawer.

Four smaller moves follow from the same shape:

- The human confirms, never writes the plan. The planner drafts because it sees the repository and costs a fraction of a human minute. The human's words stay as the intent. The human answers the questions, confirms each stage, keeps or drops extra promises, settles the human criteria one page each and approves merges. A human minute buys the most at the spec, before any code exists.
- Verdicts and catches are data. Every verdict is a row with its source: the gate's blind or open, the model's with its prompt's hash, the human's. Every catch names its finder on the plan: the self-attack's findings, the confirmation edits, questions, revisions, the prover's refusals, the opened tests and delta cards. One query gives the share of met promises the blind try settled, which says whether the prover earns its session.
- No spec tax. A medium change takes the spec path as one card that is its own integration, and the small stuff pays nothing: a bug fix's spec is the report plus the reproduction gate, a dependency bump's spec is the test suite.
- Construction over prompts. Every guarantee lives in the schema, the store's checks, the gate and the routing. Prompts draft, they never enforce. A step that is too large is split by rule, not by asking the agent to be careful.

## The limits

- A wrong test the work can satisfy without a fight goes green and grades nothing. The card's tests answer to the criterion's numbers, the run at main catches a hidden test that passes too early, and telemetry after merge is the backstop.
- Whether the criteria cover the spec is a judgement no check makes. The extra promises and the review are the watch on it.
- A proof the sandbox cannot run does not exist here: no browser in the default image (a card can run on a project image that has one, but criteria stay in-process under `check`), no external database, no model call inside check. A judgement is one model call over what a test wrote, never over the diff, and any other want becomes a human criterion that names the weakness, or waits as a note.
- One blind try per hidden test. A test that opens red because it is wrong, or because a contract moved, costs the builder a session with the test in hand, and the blind share of met promises says whether that pays.

## Reading further

- [The concept](spec-intake-concept-2026-10-16.md): the full design, the market research and every source.
- [blind-proofs-plan-2026-11-03.md](blind-proofs-plan-2026-11-03.md): the plan that led to the blind proofs and the runner.
- [roadmap.md](roadmap.md), items 285 to 291 and 336: the build, step by step.
- [architecture.md](architecture.md): where the pieces sit in the factory's planes.
