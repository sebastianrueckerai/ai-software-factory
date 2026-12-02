# The manual and the gate: what the model sees, old and new

**Status:** built on the branch `gate` of the code repository, not merged (2026-12-02). The texts marked "proposed" are not built. They wait for your OK.

## The model in three points

1. **Every tool has one line** that says when to use it.
2. **A complex tool cannot be called directly.** Its first call in a session does nothing and answers with a longer text: how to use this tool well. The second call runs. So the longer text costs tokens only in a session that needs the tool.
3. **One tool, `manual`, gives more information on request.** A call with no topic answers with the list of topics. A call with a topic answers with that topic's text.

## Old: two read tools, and a menu in the context

The coding agent had `manual` and `guide`. The project agent had `system` and `guide`.

```
name:        manual                      (project agent: system)
fields:      none
description: The factory, card states, the gates your pull request passes - read here.
answer:      the factory's manual
```

```
name:        guide
field:       name, one of: debugging, delegate-card, ask-human, request-tool
description: Read a skill of your job before you act on it.
             debugging: when an error does not show its cause, or a reported fault does not happen
             delegate-card: before delegate
             ask-human: before escalate or request_info
             request-tool: when a command needs a program the sandbox lacks
answer:      the text of that name
```

Two faults:

- The menu of `guide` was in the context of every session, used or not.
- Three of its four lines point at another tool ("before delegate"). The model must remember to call `guide` first, and nothing makes it. Two tests showed that it mostly does not.

## New: one `manual` tool

`guide` and `system` are deleted. Both agents have the one tool `manual`:

```
name:        manual
field:       topic, optional
description: Learn about your tools, your skills and the factory you work in. Call with no topic for the list of topics, with topic "factory" for the process, or with another, such as "debugging", for that part of your job.
```

The context holds this one description. The list of topics enters the context only when the model asks for it.

- The example topic is one of the session's own. The coding agent sees `"debugging"`. The project agent sees `"card-text"`, or `"tables"` in a thread with the gate.
- The call syntax is not in the text. A model calls a tool with named fields, so the text says "with topic", not `manual(factory)`.

**`manual()` for the coding agent, in a session with the gate:**

```
Call manual with one of these topics:
factory: how the factory works: the card states, the gates, the process
debugging: when an error does not show its cause, or a reported fault does not happen
```

**`manual()` for the coding agent, in a session without the gate.** The measure needs this variant. It lists the three texts that the gate would hand out:

```
Call manual with one of these topics:
factory: how the factory works: the card states, the gates, the process
debugging: when an error does not show its cause, or a reported fault does not happen
delegate-card: before delegate
ask-human: before escalate or request_info
request-tool: when a command needs a program the sandbox lacks
```

**`manual()` for the project agent, in a thread with the gate:**

```
Call manual with one of these topics:
factory: how the factory works: the card states, the gates, the process
tables: before a reply with a table
```

Without the gate the list also holds `card-text: before new_card or edit` and `ask: before escalate or ask`.

**The list is built for each session.** A topic is in the list only if the session has it:

- A text that a project removed from the step is not listed.
- A text about tools is listed only while the session has one of these tools. A session whose class lacks `delegate` gets no `delegate-card`. `ask-human` stays while the session has `escalate` or `request_info`.
- A text that the gate hands out is not listed in a session with the gate.
- A call with a topic outside the list is refused, and the refusal names the session's topics.
- `factory` is always listed. Every session may read the whole factory manual.

**`manual(topic: "debugging")`** answers with the text of `debugging`. The appendix holds every topic's text. `manual(topic: "factory")` answers with the factory's manual, which was the whole answer of the old `manual` and `system`.

A step with no how-to text, such as the planner or the screening, has the one topic. Its `manual` takes no field and answers with the factory's manual. Its line: "Learn about the factory you work in: the card flow, the card states, the gates and how a plan becomes a feature."

Facts about the project itself are not behind a tool. The repository's `AGENTS.md` is in the coding agent's prompt from the start.

## Proposed: a line per topic that says what the text holds and when to read it

Each topic's line is the first line of its skill file, written for the old menu ("before delegate"). In the list of topics it must say what the text holds and when to read it. These files are pinned, so the lines below are not built.

| Topic | Line today | Proposed line |
|---|---|---|
| `factory` | how the factory works: the card states, the gates, the process | The card flow, the gates and how a plan becomes a feature. Read it when a state, a gate or a refusal is unclear. |
| `debugging` | when an error does not show its cause, or a reported fault does not happen | The order of steps that finds the cause of a fault. Read it when an error does not show its cause, or a reported fault does not happen. |
| `delegate-card` | before delegate | Which work may go to a follow-up card, and what the card's text must hold. Read it before you call delegate. |
| `ask-human` | before escalate or request_info | When a question to a human is justified, and how to word it and its choices. Read it before you call escalate or request_info. |
| `request-tool` | when a command needs a program the sandbox lacks | What to try when a command needs a program the sandbox lacks, and how to request the program. Read it before you call request_tool. |
| `card-text` | before new_card or edit | What a card's title and body must hold, so that someone outside this thread can build from it. Read it before you call new_card or edit. |
| `ask` | before escalate or ask | When a question to a human is justified, and how to word it and its choices. Read it before you call escalate or ask. |
| `tables` | before a reply with a table | The rules for a table in a reply. Read it when your reply compares several things by the same facts. |

## Coding agent: the tools

Old and new sessions show the same line for every tool but `manual`. The difference is what the first call does.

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

`escalate` and `request_info` share one text. After the first call of one, the other runs at once. A session that read the text through `manual` before is not stopped.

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

**The read tool:** `manual`, as above.

**The prompt.** The sentence "The guide tool lists skills. Read one when its line fits your case." becomes "The manual tool lists skills. Read one when its line fits your case." A session with the gate leaves it out.

## Project agent: the tools

**Complex tools: the first call in a thread answers with the how-to text**

| Tool | Its line | Text of the first call |
|---|---|---|
| `new_card` | File a card on the project. A card nobody asked for needs a roadmap line that grants it. (needs OK) | `card-text`, 415 words |
| `edit` | Edit a card's brief: a field left out keeps its value. (needs OK) | `card-text` |
| `escalate` | Ask the humans for a decision, with its why and info. | `ask`, 425 words |
| `ask` | Ask the thread's human a question their press answers, one choice bound to a tool call. | `ask` |

**Simple tools:** the other 77 tools of the chat. One line each, every call runs.

**The read tool:** `manual`, as above. Its topic `factory` answers with what `system` answered: the states, the gates, how the tools work, autonomy, the process and its limits, with the project's own settings.

**The prompt.** "Read a skill with the guide tool before the action it covers." becomes "Read a skill with the manual tool before the action it covers."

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

## Pinned files that the rename changes

Three prompt files change one word, `guide` to `manual`, in the sentences quoted above: `steps/coding.md`, `steps/coding-card.md` and `steps/project-agent.md`.

## Open

- The four lines of the project agent's complex tools say what the tool does, not when to use it. The coding agent's four lines name the situation first. I did not change them.
- The proposed topic lines are the first lines of pinned files. They are not built.
- A session without the gate no longer has the menu in its context. It must call `manual()` to see that `ask-human` exists. This makes the variant without the gate weaker than it was with `guide`, so the measure compares the gate against this new baseline, not against the old `guide`.

## Appendix: every tool's description

These are the texts as the model sees them in its tool list, read from the code of the branch `gate`. "First call" marks a complex tool: its first call answers with the named how-to text.

### Coding agent: the harness's tools

The coding card's session has these nine. Each text below is the whole description.

**`bash`**

````
Run one shell command in a persistent shell, in the working directory. Set `workdir` to run elsewhere, never `cd`. `timeout` defaults to 120000 ms. Output past 2000 lines or 51200 bytes is cut and saved whole to a file: read it with `read` or `grep`. Scratch files go in `/tmp/opencode`. Use `read`, `grep` and `glob` for files, the shell for commands such as the project's checks.
````

**`check`**

````
Change done? Run the repository's checks here, as the pull request's CI runs them. A failure caught here costs one fix, not a new round.
````

**`edit`**

````
Replace text in a file. Read the file first. `oldString` must match the file's text exactly, indentation included: copy it from after the `N: ` line prefix of `read`'s output, without the prefix. The edit fails if `oldString` is absent or found more than once: add surrounding lines to make it unique, or set `replaceAll` to change every match.
````

**`glob`**

````
Find files by name with a glob pattern such as `**/*.go` or `src/**/*.ts`. Returns the matching paths.
````

**`grep`**

````
Search file contents with a regular expression such as `log.*Error` or `func\s+\w+`. `include` keeps the files matching a pattern such as `*.go`. Returns each matching file with its matching lines and their numbers.
````

**`outline`**

````
Use to see what a code file or directory holds without reading it. path is a file, a directory or path:line. Returns each declaration with its line range and use count, most used first for a directory. detail: names, signatures (default), docs, or code for bodies without comments. from continues a cut result.
````

**`read`**

````
Read a file or directory: up to 2000 lines, from line `offset` when set; `limit` sets how many. Each line comes as `N: text`; a line over 2000 characters is cut. A directory lists one entry per line, a subdirectory with a trailing `/`. Images and PDFs return as attachments.
````

**`todowrite`**

````
Keep the session's todo list: each call sends the whole list. Keep exactly one item `in_progress` while work remains, and mark an item `completed` only once its work and its check are done. The next session reads the last list.
````

**`uses`**

````
Use to find who calls a function, method or type, and what it calls. symbol is a path:line from an outline, or a name. depth 2 or 3 gives a tree. from continues a cut result.
````

### Coding agent: the factory's tools

The coding card's session has these eleven.

| Tool | Description | First call |
|---|---|---|
| `analyze_image` | Image in the issue or your work? Vision model describes it - say what to look for. |  |
| `delegate` | Found work this card does not need, but someone should? File here, move on. Cheaper card does it after this one lands. | `delegate-card` |
| `deployment_health` | Pod of this project crashing or restarting? Read the deployment's state: pods, restarts, last terminations, the hour's events. |  |
| `digest` | File too long to read whole? Ask one question about it here. Small model reads it - only the answer enters your context. |  |
| `escalate` | Decision, access or information only a human can give? Ask here with 2 to 5 choices. Session ends, card resumes with the answer. | `ask-human` |
| `manual` | Learn about your tools, your skills and the factory you work in. Call with no topic for the list of topics, with topic "factory" for the process, or with another, such as "debugging", for that part of your job. |  |
| `request_cut` | Card bigger than one card should be? Say why, name 2 to 5 parts. Your work is pushed, the planner plans the rest. |  |
| `request_info` | Issue lacks what you need to reproduce the fault? Ask its author here, do not guess. Say what you tried, what you need. | `ask-human` |
| `request_tool` | Check needs a binary the sandbox lacks? Name its Debian package and why. Work pushed, image gains it, card restarts. | `request-tool` |
| `web_scrape` | A page holds the answer - changelog, docs, an error's explanation? Fetch it as markdown. |  |
| `web_search` | Repository and module proxy do not settle a library's current behaviour? Search the web here. |  |

The other sessions (planner, screening, review) have their own filing tool and a `manual` with no field: "Learn about the factory you work in: the card flow, the card states, the gates and how a plan becomes a feature."

### Project agent: the chat's tools

All 82 tools of the chat, in the order of the code. A human's role and the project decide which of them a thread has.

| Tool | Description | First call |
|---|---|---|
| `manual` | Learn about your tools, your skills and the factory you work in. Call with no topic for the list of topics, with topic "factory" for the process, or with another, such as "card-text", for that part of your job. |  |
| `board` | The project's board: each column's cards and approval requests in Needs you. |  |
| `find_cards` | The project's cards of any age matching a find, as on the board. |  |
| `card` | One card in full: steps and flags, the card continuing it, what it names, its model calls. |  |
| `history` | The project's events, or one card's with task_id: what was done to which card, by whom, how. |  |
| `card_step` | One step of a card in full. |  |
| `board_digest` | The project's board in a few lines: live cards with flags, the queue, slots, plans and caps. |  |
| `costs` | The project's spend this month against its cap, or the ledger by day, card or tier with cap resets. |  |
| `diff` | A card's pull request diff, lines from and to, else its first 20 KB. |  |
| `plan` | A card's plan, newest revision: its sha256, questions and cards. |  |
| `pr` | A card's pull request: checks, reviews, audit and changed files. |  |
| `file` | A file at a ref, lines from and to, else its first 64 KiB, near files if none. |  |
| `tree` | Every repository file at a ref, cut at 500 lines. |  |
| `grep` | Files at a ref whose lines match a pattern, at most 50, each as the path file opens. |  |
| `outline` | Declarations of a file or directory at a ref, with line ranges and use counts. |  |
| `uses` | Callers and callees of a declaration at a ref, by path:line or name, up to depth 3. |  |
| `web_search` | The pages a web search finds for a query, each a title, url and snippet. |  |
| `web_scrape` | One web page, digested to the ask, never raw. |  |
| `research` | A researcher reads the repository, documents and web, and answers with a sourced report. |  |
| `session` | One session of a card: outcome, summary, supervisor trips, model calls and changed files. |  |
| `session_steps` | A session's steps, one line each. |  |
| `session_step` | A session's steps in full. |  |
| `session_search` | Search a card's sessions for text, at most 20 hits. |  |
| `ci` | The CI result of main, a branch or a commit. |  |
| `alerts` | The factory's alerts, newest first. |  |
| `deployment_health` | A Deployment in the project's namespaces only: pods, restarts, terminations and events, no logs. |  |
| `cluster_facts` | What the cluster did to a card's session (task_id, n), or the platform's incidents of a window. |  |
| `resources` | The commissioned cloud resources by project. |  |
| `settings` | Every project's settings. |  |
| `policy` | The policy in force: limits, budgets, risk classes and approvers. |  |
| `project_images` | The project's sandbox images in force, its open tool cards and cards waiting for an image. |  |
| `promote_resource` | Make a leased resource standing, owned by its project. |  |
| `release_resource` | End a resource's lease now, so the collector deletes it. |  |
| `new_card` | File a card on the project. A card nobody asked for needs a roadmap line that grants it. | `card-text` |
| `request_image` | Ask for a tool card that adds a tool to one of the project's sandbox images. |  |
| `answer` | Answer a card's case or a plan's open questions, the plan's confirmation by your own decision. |  |
| `comment` | Comment on a card's issue. |  |
| `tell_card` | Tell a card one text, routed by its state to its session, merge request or question. |  |
| `retry` | File a failed work card again as its replacement, once, starting when a work slot is free. |  |
| `request_changes` | Ask the planner for changes to a plan. |  |
| `approve_merge` | Approve a card's pending merge request: factoryd merges it. |  |
| `deny_merge` | Deny a card's merge request with a reason, or close a pull request factoryd opened with it. |  |
| `rerun_checks` | Re-run the red checks of a pull request factoryd opened, from its pending merge request. |  |
| `answer_criteria` | Decide a plan's criteria on the human's word: the plan's ask, or its integration card's merge. |  |
| `set_accent` | Set a card's colour label. |  |
| `invite` | Make a Forgejo account a writer of the project's repository. |  |
| `github_export` | Export the project's repository to GitHub, in place of its last export. |  |
| `github_sync` | Bring the GitHub export's moved default branch back as a pull request to main. |  |
| `close` | Close a card's issue, which ends the card. |  |
| `edit` | Edit a card's brief: a field left out keeps its value. | `card-text` |
| `give_room` | Give a card more sessions' worth of time and money, at its stop or ahead of time. |  |
| `set_dependency` | Make an unstarted card wait until another is done. |  |
| `hold_card` | Hold a queued or running card on the human's word: a running one stops and keeps its work. |  |
| `release_hold` | End a card's hold on the human's word: it queues for a work slot again. |  |
| `replan` | Send a card or its plan back to the planner, which plans on top of what was built. |  |
| `set_pool` | Set or top up the project's escalation pool by pull request on its file. |  |
| `read_doc` | Any file of the project's document repository with its base_sha256 and line count. |  |
| `write_doc` | Commit an edit of one passage, or a new file, to the project's document repository. |  |
| `show_doc` | Open a document of the project's document repository in the human's document view. |  |
| `set_autonomy` | Set the project's autonomy state and queue cap by pull request on its project file. |  |
| `routines` | The project's routines: each one's schedule, next run, last run and open card. |  |
| `routine_write` | Create or change a project routine by pull request on its project file. |  |
| `routine_delete` | Delete a project routine by pull request on its project file. |  |
| `routine_run` | Run a project routine now, as the board's Run now does. |  |
| `routine_skip` | Skip a project routine's next run, or undo a pending skip. |  |
| `notes_read` | The project's scratchpad, shared by every chat thread. |  |
| `notes_write` | Append a note to the scratchpad, or replace one passage of it. |  |
| `escalate` | Ask the humans for a decision, with its why and info. | `ask` |
| `attach_analysis` | Record what you found on a card's ask, or hand your case up to the human. |  |
| `active_threads` | The project's active threads, every human's with its owner named, then the scratchpad's tail. |  |
| `chat_search` | Search every thread of the project, every human's, for text, at most 20 hits. |  |
| `inbox` | The factory's thread: open asks first, then the newest rows, filtered by query, paged by before. |  |
| `board_view` | Works the board's view controls as a click does: menus, find, routines, card, theme. |  |
| `board_view_reset` | Resets the board's view controls and closes the drawer. |  |
| `watch_card` | Watch a card: its moves wake this thread. |  |
| `unwatch_card` | End this thread's watch on a card. |  |
| `set_timer` | Set a one-shot timer that wakes this thread with its note. |  |
| `delete_comment` |  |  |
| `analyze_image` | One look at an image a human sent: the vision model's answer to a question about it. |  |
| `read_attachment` | A document a human sent, with its base_sha256 and line count. |  |
| `summarize_attachment` | One model call over a document a human sent: its answer to a question about it. |  |
| `ask` | Ask the thread's human a question their press answers, one choice bound to a tool call. | `ask` |

### The topic `factory`: the factory manual

`manual(topic: "factory")` answers the coding agent with this text. The sections "Card flow" and "Plans" are new. The project agent gets the same sections and, after them, the project's own settings: its gates in order, the notes on its tools and its autonomy states.

````
Signals and humans file cards; a card runs agent sessions in a sandbox; its pull request passes the gates (checks, policy, review, audit, approval), merges and deploys.

Card flow:
issue, alert, roadmap item or a human's request
        |  intake: it becomes a card
        v
waiting-deps --> queued --> running --> in-review --> merged --> done
                              |  ^          |
                              v  |          v
                 a wait: waiting-human, waiting-agent,
                         waiting-image, waiting-poster

waiting-deps: only a card that depends on other cards starts here.
running: an agent session works in a sandbox and pushes a pull request.
in-review: the gates run in order. A gate's finding starts another session.
a wait: the card goes on when the answer, the judgment or the image is there.
failed, closed: the card ends without a merge.

Card states:
  queued: waits for a free work slot, in filing order
  waiting-deps: waits for the cards it depends on
  running: runs an agent session
  closing: is being closed
  in-review: passes the gates after its session
  merged: is merged; done when the chain runs its change live
  waiting-agent: waits for the factory agent's judgment before a human is asked
  waiting-human: waits on a human: an answer, an approval or a decision
  waiting-image: waits for its sandbox image to be built and pinned
  waiting-poster: waits on its poster's information
  done: is done
  failed: has failed
  closed: was closed

Gates:
  intake: the issue becomes a card
  session: an agent works in a sandbox
  checks: the pull request's CI
  policy: risk class from the changed paths and lines
  review: a model reviews the diff
  audit: a model audits the diff for security
  approval: a human approves the merge
  merge: factory-merge merges
  human: a human decides

Plans:
A feature is built from a plan card. A roadmap item makes one, and so does an issue with the label plan.

plan card --> spec and criteria --> confirmation --> cards --> integration card --> plan closed

1. The planner reads the repository and writes the spec: the outcome, a glossary and the criteria. A criterion is one promise with an id. A test, a test suite, a model or a human settles it.
2. A human confirms the spec and its criteria. Then they are fixed. A card that finds one wrong raises a question and rewrites nothing. A project on full auto confirms without a human.
3. The planner files the cards in dependency order: foundation cards first, the integration card last. Every other card cites the criteria it works for. A large plan files one round of cards at a time.
4. The prover writes one test for each criterion. No card's sandbox holds these tests.
5. Each card runs as every card does. A merged card is evidence for its criteria, not the verdict.
6. On the integration card every test runs on the assembled feature. A green test meets its criterion. Any other test goes to the builder with its code and its output, and the builder fixes the work or the test.
7. The plan closes when every criterion is met or waived.

Sandbox images:
A sandbox image is the sandbox base with the tools a project's cards need. A project declares at most 4 in factory/images.yaml, and the factory builds, signs and pins each one. A card names one in image, or runs the default: the project's image default where it is pinned, else the factory image. A code session asks for a missing tool with request_tool, the project agent with request_image. Either files a tool card that adds the tool to an image; a second ask for that image joins the open tool card while no session has started it. A tool card's pull request merges by the project's merge rule and autonomy, as any card's does. A card in waiting-image waits, at no cost, until the factory pins its image, after its tool card merges where it asked for a tool. Then it restarts on the image; if no image comes, its next session is told why. After 24 hours of waiting it asks a human.

A writer of your project can message you through the card's chat. Ask for a decision with escalate; ask the issue's author with request_info. A code session asks to cut a card that is too big with request_cut. The project agent's ask tool questions the thread's human in place: a press answers it, in a thread of their own so does their next message, and a bound choice's press runs the tool call the ask carries.
````

## Appendix: every topic of `manual` and the text it returns

The text below each topic is the whole answer of `manual(topic: "<topic>")`. With the gate, a complex tool's first call returns the same text, plus the closing line. The topic `factory` is not shown: it is the factory's manual, built from the code.

| Agent | Topic | Words | With the gate, handed out by |
|---|---|---|---|
| Coding | `debugging` | 510 | `manual` |
| Coding | `delegate-card` | 370 | first call of `delegate` |
| Coding | `ask-human` | 356 | first call of `escalate` or `request_info` |
| Coding | `request-tool` | 219 | first call of `request_tool` |
| Project | `card-text` | 415 | first call of `new_card` or `edit` |
| Project | `ask` | 425 | first call of `escalate` or `ask` |
| Project | `tables` | 112 | `manual` |

The texts of `ask-human` and `delegate-card` are shown with the two rules removed, as on the branch.

### `debugging` (coding agent)

Line in the list of topics today: "when an error does not show its cause, or a reported fault does not happen"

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

Line in the list of topics today: "before delegate"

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

Line in the list of topics today: "before escalate or request_info"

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

Line in the list of topics today: "when a command needs a program the sandbox lacks"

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

Line in the list of topics today: "before new_card or edit"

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

Line in the list of topics today: "before escalate or ask"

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

Line in the list of topics today: "before a reply with a table"

````
## Tables

- One question per table. The sentence before it names the question and gives the answer.
- One metric per column, unit in the header ("before ms", "after ms"). A column name says what every cell in it is.
- A cell holds one value. Never "22.22 ms = 45.0 fps" packed into one cell.
- The comparison the reader came for is a column pair, before next to after, with the bottom line (e.g. delta or percent) as its own column. The headline row sits first.
- The relevant facts must jump out at a glance. When they do not, write prose instead.
````
