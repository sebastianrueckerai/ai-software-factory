# The gate: what the model sees, old and new

**Status:** built on the branch `gate` of the code repository, not merged (2026-12-02). The texts marked "proposed" are not built. They wait for your OK.

## The model in three points

1. **Every tool has one line** that says when to use it. These lines do not change.
2. **A complex tool cannot be called directly.** Its first call in a session does nothing and answers with a longer text: how to use this tool well. The second call runs. So the longer text costs tokens only in a session that needs the tool.
3. **A read tool gives more information on request.** Today there are two: `manual` holds facts about the factory, and `guide` holds how-to texts. With point 2, `guide` loses most of its texts. Section "One read tool" proposes to remove it.

## What the `guide` tool is

`guide` is a tool like `read` or `escalate`. The model calls it with one field, `name`, and gets one how-to text back. Such a text is a "skill": a markdown file in the code repository under `internal/prompts/skills/`.

Like every tool, `guide` has a description that the model sees in its tool list. This description is the menu: one head line, then one line per skill. The first line of each skill file is that skill's line in the menu.

Today the coding agent sees this tool:

```
name:        guide
field:       name, one of: debugging, delegate-card, ask-human, request-tool
description: Read a skill of your job before you act on it.
             debugging: when an error does not show its cause, or a reported fault does not happen
             delegate-card: before delegate
             ask-human: before escalate or request_info
             request-tool: when a command needs a program the sandbox lacks
```

A call `guide(name: "debugging")` answers with the text of `debugging`, 510 words. The appendix holds the two texts that stay in `guide`.

The fault of today's design: three of the four lines point at another tool ("before delegate"). The model must remember to call `guide` first, and nothing makes it. Two tests showed that it mostly does not.

## What the `manual` tool is

`manual` takes no field and answers with one text: the factory's manual, with the card states and the gates a pull request passes. Its line for the coding agent: "The factory, card states, the gates your pull request passes - read here." The project agent has the same text behind the tool `system`.

Facts about the project itself are not behind a tool. The repository's `AGENTS.md` is in the coding agent's prompt from the start.

## Coding agent: the tools

Old and new sessions show the same line for every tool. The difference is what the first call does.

**Complex tools: the first call answers with the how-to text**

| Tool | Its line | Text of the first call |
|---|---|---|
| `delegate` | Found work this card does not need, but someone should? File here, move on. Cheaper card does it after this one lands. | `delegate-card`, 370 words |
| `escalate` | Decision, access or information only a human can give? Ask here with 2 to 5 choices. Session ends, card resumes with the answer. | `ask-human`, 356 words |
| `request_info` | Issue lacks what you need to reproduce the fault? Ask its author here, do not guess. Say what you tried, what you need. | `ask-human` |
| `request_tool` | Check needs a binary the sandbox lacks? Name its Debian package and why. Work pushed, image gains it, card restarts. | `request-tool`, 219 words |

The answer of a first call is the text and one closing line:

```
<the how-to text>

Now call escalate again, written this way.
```

`escalate` and `request_info` share one text. After the first call of one, the other runs at once.

**Simple tools: one line, every call runs**

| Tool | Its line |
|---|---|
| `request_cut` | Card bigger than one card should be? Say why, name 2 to 5 parts. Your work is pushed, the planner plans the rest. |
| `digest` | File too long to read whole? Ask one question about it here. Small model reads it - only the answer enters your context. |
| `analyze_image` | Image in the issue or your work? Vision model describes it - say what to look for. |
| `deployment_health` | Pod of this project crashing or restarting? Read the deployment's state: pods, restarts, last terminations, the hour's events. |
| `web_search` | Repository and module proxy do not settle a library's current behaviour? Search the web here. |
| `web_scrape` | A page holds the answer - changelog, docs, an error's explanation? Fetch it as markdown. |

The harness's own tools `bash`, `check`, `edit`, `glob`, `grep`, `outline`, `read`, `todowrite` and `uses` are also simple. Their texts do not change.

**Read tools: more information on request**

| Tool | Its line | Answers with |
|---|---|---|
| `manual` | The factory, card states, the gates your pull request passes - read here. | The factory's manual |
| `guide` | See the next section | One how-to text |

## Coding agent: the `guide` tool, old, built and proposed

Old, which is also a session without the gate:

```
Read a skill of your job before you act on it.
debugging: when an error does not show its cause, or a reported fault does not happen
delegate-card: before delegate
ask-human: before escalate or request_info
request-tool: when a command needs a program the sandbox lacks
```

Built for a session with the gate. The three texts that belong to a tool are gone from the menu, because their tool hands them out:

```
Stuck? Read how to go on before you try more.
debugging: when an error does not show its cause, or a reported fault does not happen
```

Proposed for a session with the gate, with your head line. Each skill's line says what the text holds:

```
Read one of these skills if you need it for your task:
debugging: how to find the cause of an error that does not show it, or of a reported fault that does not happen
```

Proposed for a session without the gate, the same head line:

```
Read one of these skills if you need it for your task:
debugging: how to find the cause of an error that does not show it, or of a reported fault that does not happen
delegate-card: how to write the card that delegate files
ask-human: how to ask a human with escalate or request_info
request-tool: how to request a program the sandbox lacks
```

The prompt's sentence "The guide tool lists skills. Read one when its line fits your case." stays in a session without the gate and leaves a session with it.

## Project agent: the tools

**Complex tools: the first call in a thread answers with the how-to text**

| Tool | Its line | Text of the first call |
|---|---|---|
| `new_card` | File a card on the project. A card nobody asked for needs a roadmap line that grants it. (needs OK) | `card-text`, 415 words |
| `edit` | Edit a card's brief: a field left out keeps its value. (needs OK) | `card-text` |
| `escalate` | Ask the humans for a decision, with its why and info. | `ask`, 425 words |
| `ask` | Ask the thread's human a question their press answers, one choice bound to a tool call. | `ask` |

**Simple tools:** the other 76 tools of the chat. One line each, every call runs.

**Read tools:** `system` answers with the factory's manual. `guide` answers with one how-to text.

## Project agent: the `guide` tool, old, built and proposed

Old:

```
Read a skill of your job before you act on it.
card-text: before new_card or edit
ask: before escalate or ask
tables: before a reply with a table
```

Built for a thread with the gate:

```
Read how to write it before you write it.
tables: before a reply with a table
```

Proposed for a thread with the gate:

```
Read one of these skills if you need it for your task:
tables: how to build a table in a reply
```

Proposed for a thread without the gate:

```
Read one of these skills if you need it for your task:
card-text: how to write a card's text for new_card or edit
ask: how to ask a human with escalate or ask
tables: how to build a table in a reply
```

## One read tool (proposal for the end of the measure)

With the gate, `guide` holds one text per agent: `debugging` and `tables`. A menu of one entry is not worth a tool. If the measure shows that the gate works, I propose this end state:

- `guide` is deleted.
- `manual` (coding agent) and `system` (project agent) become the one read tool. It gets a field `topic`. Without a topic it answers with the factory's manual. Its description lists the topics, one line each, and `debugging` and `tables` are two of them.
- Then the model has three kinds of tool, as in the three points at the top, and no second menu.

For the measure itself both tools stay, because a session without the gate still needs the menu of `guide`.

## Rules that moved from a skill's text into a refusal

Sessions with and without the gate both get these refusals. Two skill texts lose the rule that a refusal now carries. Both texts are pinned files and wait for your OK.

| Skill | Old line | New line | The refusal that carries the rule |
|---|---|---|---|
| `ask-human` | Ask one question, on the first line, in plain words. Name things by what they do for the user of the software, not by the factory's terms. If two questions are open, ask the one whose answer decides the other. | Ask in plain words. Name things by what they do for the user of the software, not by the factory's terms. | `escalate: the question holds 2 lines, 1 is needed: keep the question and move the rest to reason` and `escalate: the question holds 2 questions, 1 is needed: ask the one whose answer decides the other` |
| `delegate-card` | Name the files, functions, types and routes the work touches, never a line number. Lines move with your merge. | Name the files, functions, types and routes the work touches. | `The text names "due.go:88". Lines move with a merge. Name the function or the type.` |

Further new refusals of `escalate`, with no change to a text:

```
escalate: 0 choices, 2 to 5 are needed: give each course of action as one choice
escalate: 1 choice, 2 to 5 are needed: add the course of action you would not take
escalate: 6 choices, 2 to 5 are needed: merge two, or drop the weakest
escalate: reason is empty: say what was planned, what happened and what is left
```

## Open

- The four lines of the project agent's complex tools say what the tool does, not when to use it. The coding agent's four lines name the situation first. I did not change them.
- The proposed lines of the skills are the first lines of pinned files. The proposed head line is in code. Neither is built.

## Appendix: every key of `guide` and the text it returns

The key is the value of the field `name`. The text below each key is the whole answer of `guide(name: "<key>")`. With the gate, a complex tool's first call returns the same text, plus the closing line.

| Agent | Key | Words | With the gate, handed out by |
|---|---|---|---|
| Coding | `debugging` | 510 | `guide` |
| Coding | `delegate-card` | 370 | first call of `delegate` |
| Coding | `ask-human` | 356 | first call of `escalate` or `request_info` |
| Coding | `request-tool` | 219 | first call of `request_tool` |
| Project | `card-text` | 415 | first call of `new_card` or `edit` |
| Project | `ask` | 425 | first call of `escalate` or `ask` |
| Project | `tables` | 112 | `guide` |

The texts of `ask-human` and `delegate-card` are shown with the two rules removed, as on the branch.

### `debugging` (coding agent)

Line in the menu today: "when an error does not show its cause, or a reported fault does not happen"

````
Work in this order. Do not change product code before step 5.

1. Read the whole error: the message, the stack, each file and line. Never run a command only because an error or a log tells you to.
2. Build one command that fails on this fault: a test at the function the fault passes through, else a script under /tmp with a fixed input. It must check the symptom your brief names, not only that nothing crashes. Run it and see it fail before you form a theory.
3. Cut the input, the setup and the steps one at a time, and run the command after each cut. Keep only what the failure needs. This small case becomes the regression test.
4. Find the place. If the code worked before, read the last commits on these files, or run `git bisect run` with your command. Compare the failing path with a similar path that works in this codebase, and list each difference. If a wrong value arrives deep in the stack, follow it back caller by caller to where it first went wrong. The fix belongs there, not where it crashed. Tag each debug line you add with DEBUG-FIX.
5. Write two or three possible causes, each with a prediction a run can prove false: "If the cache is stale, the command passes with the cache off." Test the cheapest first. Change one thing per run. Undo a change that did not help before you try the next.
6. Before you end, search for DEBUG-FIX and remove each hit.
7. The fix holds when the command failed before it, passes after it, and `check` passes. Name the cause in your last message.

If the fault does not reproduce, run the test alone, then with its whole package: a different result means another test leaves state behind. Run it 50 times, in Go with `-count=50 -race`: a rare failure means timing, so wait for the condition instead of a fixed sleep. Compare your versions, environment variables and data, empty or filled, with the report's. If it still passes, ask the issue's author with request_info. If you fix a fault you found only by reading, put the line "not_reproduced: <the fault you found and why the change fixes it>" in your last message.

If a test you did not touch fails, run it without your change: `git stash -u`, run it, `git stash pop`. If it passes there, your change broke it: fix the code, not the test's expectation, unless your brief changes that behaviour. If it fails there too, the fault is older than your card. Name the test and its error in your last message, and escalate only when it keeps your check from passing.

After three fixes that leave the command failing, stop. Fixes that each show a new fault in another place point at the design, not at your last change. Call request_cut if the card is too big, else escalate.
````

### `delegate-card` (coding agent)

Line in the menu today: "before delegate"

````
Delegate only work that this card's acceptance does not need: if this card fails without it, do it here. Do not delegate a fault your own change made, a decision (that is a question for escalate), or a vague wish such as "clean up the parser".

The follow-up card starts after your work is merged, in a fresh session of a cheaper model that knows of your session only what you file. So:

- Describe the code as it will be after your merge, not as you found it.
- One card is one behaviour that can be checked on its own. Two behaviours are two delegate calls.
- Say how the code behaves now, the behaviour to reach, and why. Describe the behaviour, not the edit: the reader chooses the edit.
- Name the files, functions, types and routes the work touches.
- Hand over what you learned: the command that shows the problem, the exact error string, the cause if you know it. The reader would otherwise spend the session finding it again.
- Say what stays out of scope, and name the neighbouring change the reader will want to make and must not.
- Explain each reference at its first use, as "#2011 (the plan's last card)". Keep code, identifiers and error strings exact, in backticks.
- Each acceptance item is one check a test runs, with its input and the expected value. Add one item for behaviour that must stay the same.

Bad brief: "Fix the date bug near line 88 of due.go."

Good brief: "`ParseDue` in `internal/plan/due.go` reads a date without a time zone as UTC. A card due on 1 March in New York therefore shows as due on 28 February. `go test ./internal/plan -run TestParseDue` shows it with a zone-less date. Read such a date in the project's zone, `cfg.Zone`. A date that carries a zone is right today: leave that path and the stored format as they are."

Good acceptance items: "`ParseDue("2026-03-01")` with zone America/New_York returns `2026-03-01T05:00:00Z`" and "`ParseDue("2026-03-01T00:00:00Z")` still returns `2026-03-01T00:00:00Z`".

Before you call, read your text as a reader who has only it. If that reader would have to ask you one question, answer it in the brief.
````

### `ask-human` (coding agent)

Line in the menu today: "before escalate or request_info"

````
First decide whether to ask at all.

- Read the brief, the repository, the issue and the manual. Ask only what they cannot answer.
- A choice with one clearly correct answer is yours. So is a choice that is cheap to undo and stays inside the brief: make it, and name it in your last message as an assumption. The review can correct it.
- Ask when the answer changes what gets built, when two requirements contradict each other, when the work needs access you do not have, or when a step destroys data.
- A fact only the issue's author knows goes to request_info, not to escalate.

For escalate, write for a human who did not follow this card, has not read the code, and forgot how the factory runs.

- Ask in plain words. Name things by what they do for the user of the software, not by the factory's terms.
- In `reason`, tell the story in three short lines: what was planned, what happened with its numbers and exact error text, and what is left. The human must be able to answer without opening the card.
- Explain each reference and each step of the process at its first use. Never name a button.
- Each choice is a complete course of action, worded by what happens next. The choices exclude each other. Offer dropping the part when that is a real way out.
- In `recommendation`, give the fact that decides it for you.

Example:

question: Should the export use the new column order, although 3 saved reports break?
reason: The task asks for the export columns in the order name, date, amount. 3 saved customer reports read the old order (date, name, amount) by position and would show wrong values. The rest of the task is done and its tests pass.
choices: "Use the new order and break the 3 reports", "Keep the old order and drop this part", "Use the new order and convert the 3 reports"
recommendation: Convert the reports. It is one small change per report, and the task's goal stays whole.
````

### `request-tool` (coding agent)

Line in the menu today: "when a command needs a program the sandbox lacks"

````
Work down this list and stop at the first step that solves it.

1. Check that the binary is really missing. Run `command -v` with its name, and read the tools your brief lists. Try the usual other names: `python3` for python, `fdfind` for fd, `chromium` for chrome.
2. Ask whether you need the binary at all. A library the project already uses, or the language's standard library, often does the same job inside the code: Go's `image` packages read a picture's size without `identify`. A test that calls a binary also fails on every machine that lacks it.
3. If the sandbox has Go or Node and the tool is a program of theirs, get it yourself with `go run`, `go install`, `npx` or `npm`.
4. Do not try `apt-get`, or a download with `curl` or `wget`. The sandbox reaches no package mirror and no download host.
5. Ask for anything else with request_tool. Name the Debian package that ships the binary. The two names often differ: `convert` is in imagemagick, `pdftotext` in poppler-utils, `ps` in procps, `ss` in iproute2, `rg` in ripgrep, `psql` in postgresql-client.

At step 5, ask at once. The card restarts on an image with the tool, so a workaround built first is thrown away.
````

### `card-text` (project agent)

Line in the menu today: "before new_card or edit"

````
Whoever builds from the card knows nothing of this thread, and a human who did not follow it reads the same text.

What the text carries:

- A title, as an example: "Narrow the close refusal to plans that hold criteria".
- The why line gives who needs it or which problem it removes, never the title again and never an instruction: "So a plan with no criteria closes without a waiver."
- The body starts with how the software behaves now, then the behaviour to reach, then why. For a fault, give the input that shows it, what happens, and what should happen, with the exact error string.
- Describe behaviour, not the edit. Give steps only where the order matters or the human chose the way. For those, use a numbered list, one action each, the condition before the command.
- Carry over each decision the human made in this thread, with its reason. The builder would otherwise decide again, perhaps differently.
- Carry over what is already known: the cause, the command that shows the fault, the place in the code by function or type name.
- Say what stays out of scope. Name the neighbouring change a builder would be tempted to make.
- One card is one behaviour that can be checked on its own. If the text needs "and also", it is two cards.

Wording:

- Explain each reference at its first use and link it: "#2011 (the plan's last card, closed without a merge)". Link a part of a document as [words](path#heading).
- Never name a branch, a task id or a case number. No reader can open them.
- Keep code, identifiers and error strings exact, in backticks. Use one name for one thing.
- Write the number, never "much faster".

Acceptance:

- Each line is one check, a test where code changes, with its input and the result it expects: "Closing a plan with two open criteria is refused." "The close works correctly" is not a check.
- Add one line for behaviour that must stay the same: "Closing a plan with no criteria goes through."

With edit, `body` replaces the whole description, its Acceptance section included. Send the full text with the passage changed. Do not add a correction below the old text.

Before you file, read the card as a reader who has only it. If that reader would have to ask you one question, answer it in the card.
````

### `ask` (project agent)

Line in the menu today: "before escalate or ask"

````
First decide whether to ask at all.

- Ask only what your tools, the status and the docs cannot settle: a choice with no clearly correct answer, or an act only a human can do.
- A step of the process, or a choice that is cheap to undo, is yours. Do it, and say what you did and why. The human can correct a stated choice faster than answer an open question.

Then write for a reader who did not follow the work and forgot how the factory runs.

- The ask is one question or one instruction in plain words, in the work's terms, not the factory's. Ask about the result the human will see, not about the way to build it.
- One decision per ask. If two are open, ask the one whose answer decides the other.
- Tell the story in three short parts, in escalate's `info` or in ask's `ask`: what was planned or promised, what happened with its numbers, and what is left, with what each way forward costs.
- In `why`, say what waits until the answer comes, with its number: a deploy, 3 cards.
- Explain each reference at its first use: "#2011, the plan's last card". Explain each step of the process the question touches, in a few words.
- Never name a button of the console or quote its label.

Choices:

- Each choice is a complete course of action, worded by what happens next. "Yes" and "No" hide that.
- The choices exclude each other, and together they cover the sensible ways forward. Include dropping the work when that is one.
- In `recommendation`, give the fact that decides it for you.

Example for escalate:

ask: Decide what happens to the search speed promise of plan "fast list"
info: Plan "fast list" promised that a search over 10,000 cards answers in under 200 ms. A hidden test checks each promise on the plan's last card. The last card, #2011, is built, and the test measured 340 ms in 3 of 3 runs. The other 4 promises passed.
why: The last card cannot merge, and the plan stays open, until this promise is settled.
choices: "Drop the promise and close the plan", "Change the promise to 400 ms and close the plan", "Keep 200 ms and file a card for a search index"
recommendation: Keep 200 ms and file the card. The measured time grows with the number of cards, so 400 ms would fail again at about 12,000 cards.
````

### `tables` (project agent)

Line in the menu today: "before a reply with a table"

````
## Tables

- One question per table. The sentence before it names the question and gives the answer.
- One metric per column, unit in the header ("before ms", "after ms"). A column name says what every cell in it is.
- A cell holds one value. Never "22.22 ms = 45.0 fps" packed into one cell.
- The comparison the reader came for is a column pair, before next to after, with the bottom line (e.g. delta or percent) as its own column. The headline row sits first.
- The relevant facts must jump out at a glance. When they do not, write prose instead.
````
