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

## Appendix: the two texts that stay in `guide`

### `debugging` (coding agent)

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

### `tables` (project agent)

````
## Tables

- One question per table. The sentence before it names the question and gives the answer.
- One metric per column, unit in the header ("before ms", "after ms"). A column name says what every cell in it is.
- A cell holds one value. Never "22.22 ms = 45.0 fps" packed into one cell.
- The comparison the reader came for is a column pair, before next to after, with the bottom line (e.g. delta or percent) as its own column. The headline row sits first.
- The relevant facts must jump out at a glance. When they do not, write prose instead.
````
