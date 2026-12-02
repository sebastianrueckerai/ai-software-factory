# The gate: what the model sees, old and new

**Status:** built on the branch `gate` of the code repository, not merged (2026-12-02). "Old" is a session without the gate, which is also today's session. "New" is a session with the gate. A project's step switches it with `gate: off | on | chance`.

No tool description changes. The change is in three places: one sentence of the prompt, the `guide` tool's description, and the answer to the first call of nine tools.

## Coding agent (steps `coding` and `coding-card`)

### The prompt

Old:

```
The guide tool lists skills. Read one when its line fits your case.
```

New: the sentence is gone. Nothing replaces it.

### The `guide` tool's description

Old:

```
Read a skill of your job before you act on it.
debugging: when an error does not show its cause, or a reported fault does not happen
delegate-card: before delegate
ask-human: before escalate or request_info
request-tool: when a command needs a program the sandbox lacks
```

New:

```
Stuck? Read how to go on before you try more.
debugging: when an error does not show its cause, or a reported fault does not happen
```

### The tools

The description of every tool is the same in old and new. The last column is the only difference.

| Tool | Description (old and new) | First call in a new session |
|---|---|---|
| `delegate` | Found work this card does not need, but someone should? File here, move on. Cheaper card does it after this one lands. | **Hands out `delegate-card`** (370 words), files nothing |
| `escalate` | Decision, access or information only a human can give? Ask here with 2 to 5 choices. Session ends, card resumes with the answer. | **Hands out `ask-human`** (356 words), asks nothing |
| `request_info` | Issue lacks what you need to reproduce the fault? Ask its author here, do not guess. Say what you tried, what you need. | **Hands out `ask-human`**, asks nothing |
| `request_tool` | Check needs a binary the sandbox lacks? Name its Debian package and why. Work pushed, image gains it, card restarts. | **Hands out `request-tool`** (219 words), requests nothing |
| `request_cut` | Card bigger than one card should be? Say why, name 2 to 5 parts. Your work is pushed, the planner plans the rest. | Runs. One line only. |
| `manual` | The factory, card states, the gates your pull request passes - read here. | Runs. One line only. |
| `digest` | File too long to read whole? Ask one question about it here. Small model reads it - only the answer enters your context. | Runs. One line only. |
| `analyze_image` | Image in the issue or your work? Vision model describes it - say what to look for. | Runs. One line only. |
| `deployment_health` | Pod of this project crashing or restarting? Read the deployment's state: pods, restarts, last terminations, the hour's events. | Runs. One line only. |
| `web_search` | Repository and module proxy do not settle a library's current behaviour? Search the web here. | Runs. One line only. |
| `web_scrape` | A page holds the answer - changelog, docs, an error's explanation? Fetch it as markdown. | Runs. One line only. |
| `bash`, `check`, `edit`, `glob`, `grep`, `outline`, `read`, `todowrite`, `uses` | The harness's own texts, unchanged | Runs |
| `guide` | See above | Runs. It hands out `debugging` only. |

### What a first call answers

The first call of a tool with a hand-out does nothing. Its answer is the skill's text and one closing line. Example for `escalate`:

```
<the text of ask-human, without its first line>

Now call escalate again, written this way.
```

- The tool's fields stay visible from the start of the session.
- The second call runs.
- `escalate` and `request_info` share `ask-human`. After the first call of one, the other runs at once.
- The skill files hold no line about the gate. The pairing of skill and tool is in the step's profile.

## Project agent (the console's chat)

### The prompt

Old and new, unchanged:

```
Read a skill with the guide tool before the action it covers.
```

In a new thread this sentence still holds for `tables`, the one skill that `guide` lists.

### The `guide` tool's description

Old:

```
Read a skill of your job before you act on it.
card-text: before new_card or edit
ask: before escalate or ask
tables: before a reply with a table
```

New:

```
Read how to write it before you write it.
tables: before a reply with a table
```

### The tools

| Tool | Description (old and new) | First call in a new thread |
|---|---|---|
| `new_card` | File a card on the project. A card nobody asked for needs a roadmap line that grants it. (needs OK) | **Hands out `card-text`** (415 words), files nothing |
| `edit` | Edit a card's brief: a field left out keeps its value. (needs OK) | **Hands out `card-text`**, edits nothing |
| `escalate` | Ask the humans for a decision, with its why and info. | **Hands out `ask`** (425 words), asks nothing |
| `ask` | Ask the thread's human a question their press answers, one choice bound to a tool call. | **Hands out `ask`**, asks nothing |
| The other 77 tools of the chat | One line each, unchanged | Runs |
| `guide` | See above | Runs. It hands out `tables` only. |

The closing line is the same: `Now call new_card again, written this way.`

## Rules that moved from a skill's text into a refusal

Old and new sessions both get these refusals. Two skill texts lose the rule that a refusal now carries. Both texts are pinned files and wait for your OK.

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

- The four descriptions of the project agent's tools with a hand-out say what the tool does, not when to use it. The coding agent's four lines name the situation first. I did not change them: they are pinned texts.
- The plan's sentence for the first call (`escalate: nothing is asked yet. Read how to ask a human, then call again.`) is not built. The closing line replaces it.
- The proposal's new trigger for `debugging` is not built. `guide` shows today's line.
