# The code memory: what you asked for, what exists, and why it misses the goal

Written 2026-12-16 for our discussion. It replaces item 4 of [revisit-after-refactor-2026-12-10.md](revisit-after-refactor-2026-12-10.md), which was too short to understand.

## The short answer

- **Your goal:** the same code is not read twice. What one step learned about the code goes to the next step.
- **What exists:** the first step of a card files a short list of places in the code. Each later step gets that list as text at the top of its task. The list is stored with the card.
- **The result:** the goal is not reached. In the one measured run, 48 % of all lines that the planning steps read had already been read by an earlier step of the same card.
- **The cause I named on 2026-12-10 was too narrow.** I said the excerpts in the list are too short. That is true, and it is the smaller part. The larger part: the list covers 3 % of what the later steps read. Nobody knows yet whether the later steps need the other 97 % or read it out of habit.
- **Nothing here needs a decision today.** Section 7 lists what I would discuss, with my recommendation.

## 1. What you asked for

Your words, 2026-12-09, after you saw that the planner had read so many files that each call carried 230,000 to 250,000 tokens:

> "how do we avboid excessive code reads, espeically sicne we have specialized tools fgor these. Also how do we avoid throwing code asway between steps?"

> "Is tehre a lot of rereading between steps going on? What can we do here? Give an extract of the neeeded code from step to step?"

The facts behind it came from card #2621. One file, `internal/console/chat.go`, was read 26 times across five steps. The second criteria step read the same line ranges as the first.

From this I wrote the proposal [proposal-sizing-transparency-reads-2026-12-09.md](proposal-sizing-transparency-reads-2026-12-09.md), section 3. Its measure of success was: "A file range read once in a card's whole run."

## 2. Three words this document uses

- **A step:** one model session with one job. A card on the plan track runs these steps in order: exploration, spec, criteria, cards. Then one or more coding sessions follow. Each step starts with an empty context. It knows only what its task text gives it.
- **A place:** one entry of the code memory. It has five fields: file path, first line, last line, an excerpt, and one line on why the card needs it.
- **Prompt tokens:** what a step pays for. Each time the model calls a tool, the whole conversation so far is sent again. So a step that makes 42 calls sends its context 42 times. One more read is one more call. This is why reads are expensive: not the lines of the file, but the repeat of everything before.

## 3. How the code memory works today

1. **The exploration step runs first.** It runs on the model class `small`. It has the code tools `outline`, `uses`, `grep`, `glob` and `read`, and no shell. It gets the card's text. It looks for the places the card's work touches.
2. **It files the code memory with the tool `file_map`.** At most 20 places. For each place the model types the path, the line range, the excerpt and the why line. Each excerpt may hold up to 1,500 bytes.
3. **The memory is stored with the card.** One row per card in the table `code_memories`. The cards that one plan creates share the plan's row.
4. **Each later step gets the memory as text in its task.** The list of places stands at the top of the step's first message. No tool fetches it.
5. **A step that finds a new place adds it** with the tool `remember`, up to 30 places per card.
6. **A card filed from the chat skips the exploration.** The chat's own reads become the memory, and for these the code copies the lines.

Who gets the memory:

| Step | Gets the memory |
|---|---|
| Spec | yes, all places |
| Criteria | yes, only the places the spec named |
| Cards | yes, all places |
| Replan | yes, all places |
| Coding session | yes, all places, in its first message |
| Prover, check-in, gate, model review | no |

What the memory does not do:

- **It does not follow the code.** The memory records the commit it was made at. That commit is used for one thing: a new planning run skips the exploration when the commit is the same. When a coding session edits a file, the places keep their old line numbers and old excerpts.
- **It does not cross cards.** A second card on the same files explores again from nothing.
- **It does not change what a step may read.** Each step keeps its own read tools. Nothing tells it that a place is complete.

## 4. What was measured

The measurement is "replay 2" of 2026-12-10: card #2621 run again on a copy of the repository, once on the plan track and once on the direct track. It is one run of each. The raw data is in the design repository under `test-cases/2026-12-09-card-2621-inbox-clear/`.

**The memory was small.** The exploration filed 16 places that span 506 lines of code. The model typed 36 lines of excerpt for them, about 2,500 bytes. The ranges themselves hold 21,000 bytes. So a reader of the memory saw 7 % of each place.

**The later steps read again.** Lines read per step, and how many of them an earlier step of the same card had read before:

| Step | Lines read | Read before by an earlier step | Model calls | Prompt tokens |
|---|---|---|---|---|
| Exploration | 2,340 | 0 | 32 | 1.70 M |
| Spec | 3,618 | 2,126 | 18 | 1.21 M |
| Criteria | 4,899 | 2,224 | 42 | 3.57 M |
| Cards | 2,772 | 2,116 | 20 | 1.56 M |
| Replan | 2,303 | 1,244 | 11 | 0.78 M |
| All | 15,932 | 7,710 | 123 | 8.82 M |

7,710 of 15,932 lines is 48 %. The whole plan run cost 3.78 EUR.

**The coding session read again too.** On the direct track the coding session got 19 places in its first message. Of its 46 reads, 18 were of a range that one of those places covered. This session was stopped early by a fault in the test setup, so it is a weak sample.

**Two corrections to what I wrote before.**

- The revisit document said the exploration filed 12 places. It filed 16. The criteria step saw 12 of them.
- The figure "about 0.78 M prompt tokens for re-reading in the criteria step" is my estimate, not a measured value. About 1.56 M of the criteria step's 3.57 M had a different cause: 45 reads to sort out a contradiction in the factory's manual.

## 5. Why it misses the goal

Three causes, in the order of their size as far as the data shows.

**Cause 1: the memory covers little of what the steps read.** The places span 506 lines. The steps read 15,932 lines. So the memory names 3 % of what was read. Even a perfect copy of every place would leave the other 97 % untouched. The data cannot say whether the steps needed those lines. Either the exploration misses most of what matters, or the later steps read far more than their job needs. These two have different fixes, and no run so far separates them.

**Cause 2: the excerpts are short, so a place cannot replace a read.** The model types each excerpt by hand and keeps it short: 36 lines for 506. A step that needs the body of a function must read the file. This is the fault I named on 2026-12-10.

**Cause 3: nothing tells a step that it may trust a place.** A step sees an excerpt and cannot know whether it is the whole range, or whether the file changed since. Reading again is the careful choice. With excerpts of 7 % it is also the right one.

## 6. How this relates to the code-reading skill and tools of 2026-12-02

You built two things a week before the code memory. They solve a different half of the same problem.

- **The tools `outline` and `uses`.** `outline` shows the declarations of a file with their line ranges and no bodies. `uses` shows who calls a function. They make one read cheap: a step sees the shape of a file in a few lines and then reads only the range it needs.
- **The skill `code-reading`.** Nine lines of text that tell a session to use `outline` first, to read a range and not a whole file, and to use `uses` for callers.

The tools make each read smaller. The code memory was to make reads fewer. They are meant to work together: the exploration step uses the tools to find the places, and the master plan of 2026-12-09 says the exploration step uses your skill.

One gap here: the skill is given to the exploration step only. The planner steps and the coding session have the tools but not the skill text. Before the planners lost their shell, they ran 56 shell reads against 4 `outline` calls on card #2621.

## 7. What I would discuss

**The fix I built on 2026-12-10 and did not merge.** It is on the branch `revisit/code-memory-lines`. The model no longer types the excerpt. It gives path, range and why, and the code copies the lines of that range at the card's commit, up to 3,000 bytes per place. This removes cause 2. It changes the input of the tools `file_map` and `remember` and one sentence of the exploration step's prompt. Under your rule of 2026-12-10 that needs your decision, which is why it waits.

What it does not fix: cause 1, cause 3, a place going out of date, and memory across cards.

**My recommendation, as three steps with a measurement between them.**

1. **Take the copied lines.** The cost is small and it is the base for everything else: a memory that the code fills can be trusted, and one that the model types cannot.
2. **Run the replay again and measure your own test:** how many line ranges are read more than once in the card's run. This run answers the open question of cause 1. If the later steps still read 15,000 lines with full places in front of them, the memory is not the tool for the job.
3. **Decide the next step from that number.** Two candidates:
   - **The reads themselves become the memory.** Each read through the code tools is recorded already. The next step's task would hold every range an earlier step read, copied by code, with a note of the commit. No model types anything, and the exploration cannot miss a place, because the memory is what was in fact read. The cost is a larger task text for each step.
   - **Reading moves to a helper on `small`.** This was your own idea of 2026-12-09: "dedicated research agents were small models gather data". The step asks a question, a small model reads the code in its own context and returns the answer. The expensive model never carries the file text. The coding profile has a skill `delegate` for this today, and the planners do not.

**Three smaller questions for the same talk.**

- Should a place be marked as out of date when its file changes after the memory was made? Code can measure this from the diff.
- Should the planner steps and the coding session get the `code-reading` skill text, as the exploration step does?
- Should a card start from the memory of an earlier card that touched the same files? Nothing does this today, and I would not build it before the steps of one card stop reading twice.

## 8. What is not known

- How much of a card's cost goes to reading code. No run measured it. The 48 % is a share of lines, not of money.
- Whether copied lines lower the number of reads. No run with copied lines exists.
- What the coding session reads again in a normal run. The one sample was stopped early.
