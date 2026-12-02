# The guide block: today and proposed

The `guide` tool hands out longer instructions for one situation, so that
these instructions stay out of the default context. Each set of
instructions is a file, called a skill. The tool's description lists one
line per skill, and the model reads a skill by its name.

Two faults today:

- The first line, "Read a skill of your job before you act on it.", does
  not say what the tool is for.
- Most entries name the tool call that follows ("before delegate"), not
  the situation. The model must remember to read first, and nothing makes
  it.

The proposal: a tool that needs instructions hands them out itself at its
first call. `guide` keeps only the instructions that belong to no tool,
and each of its lines names the situation.

## Coding agent

### Today

The prompt, in `coding.md` and `coding-card.md`:

```
The guide tool lists skills. Read one when its line fits your case.
```

The `guide` tool's description:

```
Read a skill of your job before you act on it.
debugging: when an error does not show its cause, or a reported fault does not happen
delegate-card: before delegate
ask-human: before escalate or request_info
request-tool: when a command needs a program the sandbox lacks
```

The descriptions of the four tools that the entries point at:

```
delegate:      Found work this card does not need, but someone should? File here, move on.
               Cheaper card does it after this one lands.
escalate:      Decision, access or information only a human can give? Ask here with 2 to 5
               choices. Session ends, card resumes with the answer.
request_info:  Issue lacks what you need to reproduce the fault? Ask its author here, do not
               guess. Say what you tried, what you need.
request_tool:  Check needs a binary the sandbox lacks? Name its Debian package and why.
               Work pushed, image gains it, card restarts.
```

### Proposed

The prompt: the sentence is deleted.

The `guide` tool's description:

```
Stuck? Read how to go on before you try more.
debugging: an error does not show its cause, or you cannot make a reported fault happen
```

The four tool descriptions stay as they are. They already name the
situation. Each tool hands out its instructions at its first call in a
session and does nothing else on that call:

```
First call of delegate answers:
  delegate: nothing is filed yet. Read how to write the card, then call again.
  <the text of delegate-card, 379 words>

First call of escalate or request_info answers:
  escalate: nothing is asked yet. Read how to ask a human, then call again.
  <the text of ask-human, 375 words>

First call of request_tool answers:
  request_tool: nothing is requested yet. Read how to request a program, then call again.
  <the text of request-tool, 219 words>
```

`escalate` and `request_info` share one text, so the first call of either
hands it out, and the other then runs at once.

## Project agent

### Today

The `guide` tool's description:

```
Read a skill of your job before you act on it.
card-text: before new_card or edit
ask: before escalate or ask
tables: before a reply with a table
```

The descriptions of the four tools that the entries point at:

```
new_card:  File a card on the project. A card nobody asked for needs a roadmap line that
           grants it (needs OK).
edit:      Edit a card's brief: a field left out keeps its value (needs OK).
escalate:  Ask the humans for a decision, with its why and info.
ask:       Ask the thread's human a question their press answers, one choice bound to a
           tool call.
```

### Proposed

The `guide` tool's description:

```
Read how to write it before you write it.
tables: your reply compares several things by the same facts
```

The four tool descriptions stay as they are.

```
First call of new_card or edit in a thread answers:
  new_card: nothing is filed yet. Read how to write a card's text, then call again.
  <the text of card-text, 415 words>

First call of escalate or ask in a thread answers:
  ask: nothing is asked yet. Read how to ask, then call again.
  <the text of ask, 425 words>
```

## The code-reading skill

Two files exist, `skills/coding/code-reading.md` and
`skills/planner/code-reading.md`, 118 words each. They hold the recipes
for reading code cheaply: the file's size before a whole read, `grep` for
the declarations and the callers, and a read by offset and limit. No
profile lists them. That is on purpose: they are an arm of the code map's
measurement, and the measure file switches them on per project with
`add_skills`.

The files stay. Only their line changes, from the action to the
situation.

Today:

```
code-reading: before you read a code file whole, or to find who calls a function
```

Proposed:

```
code-reading: you need one function or its callers, and the file is long
```

## Cost and caveats

- The first call of such a tool costs one more model turn, once per
  session or thread.
- Where code can check an instruction, the tool's refusal should check it
  and the text should lose it. `escalate` already refuses fewer than 2
  choices. I look for more such checks when I build this.
- I did not measure how often the models call `guide` today.

## Decisions for you

1. The two new first lines of `guide`. Change the wording if it does not
   say it.
2. The wording of the "first call" answers.
3. The new line of `code-reading`.
