# The gate for tools with instructions, and the measure of the code map and the gate

**Status:** Tasks 1 and 2 are merged into the code repository's main (2026-12-03). Task 3 is set up: the three Miniflux projects are registered, each cache capped at 2 GiB, and main's CI is green in all three. The cards wait for Sebastian's OK.

**Decided on 2026-12-02:** the gate is not tested against a session without it. The first call of a complex tool hands out its instructions in every session, and the `gate` key and the session without the hand-out are deleted. The `guide` tool and the chat's `system` tool became the one tool `manual`, which lists the same instructions as topics. Tasks 5 and 6 are dropped, and Task 4 reads the gate's counts without variants, as monitoring. The run of cards measures the code map's arms only. [The coding agent's context](../context-coding-agent-2026-12-02.md) and [the project agent's context](../context-project-agent-2026-12-02.md) show the target.

**Goal.** Two results from one run of cards:

1. The code map's arms are measured on a project that is not the factory, as [the measure file](../code-map-measure-2026-12-01.md) proposes.
2. The use of the complex tools is read live: how often a session gets the instructions at a first call, goes on after them, and meets a refusal.

**Read first.** [The gate's proposal with today's and the proposed texts](../gate-proposal-2026-12-02.md), [the measure file](../code-map-measure-2026-12-01.md), [the code map's spec, section 8](../code-map-spec-2026-12-01.md), and `CLAUDE.md` of the three repositories.

**Repositories.** Code: `~/repos/ai-software-factory-code`. Infra: `~/repos/ai-software-factory-infra`. This repository holds the plan and the results.

## What is known before the start

**The gate.** Today the coding agent reads instructions through the `guide` tool, by its own choice. Two tests showed that it mostly does not:

- 540 sandbox sessions on 2026-12-01: 14 called `escalate`. The 10 callers without a gate all read the skill first, and none followed the format. The test hid the need to ask in two of three varieties, so it measured whether a model decides to ask, not the gate.
- 90 conversations without a sandbox on 2026-12-02, [rig](../gate-test-2026-12-02/rig.py): with the gate, 9 of 9 completed calls had the instructions. Without it, 2 of 11 did. 5 of 14 gated sessions did not complete the call: after the instructions they went to collect the facts the instructions ask for, and the canned tool answers gave them nothing. 70 of 90 conversations ended at the cap of 6 turns, so the numbers are small.

Three facts follow, and the build rests on them:

- The gate keeps the tool's fields visible. The form with hidden fields got fewer calls, and its escalations missed the choices.
- A format rule that code can check belongs in the tool's refusal, with the limit and the fitting action. Reading the instructions did not produce the format.
- Whether a model goes on after the instructions, in a real sandbox, is not measured. Task 4 measures it.

**The code map.** The tools `outline` and `uses` are live. A project file changes one step with `steps: {<step>: {remove_tools, add_skills, remove_skills}}`. No project uses the key yet. Every planner step offers `manual`, so a skill a project adds to it is a topic there.

**Not checked.** A project with no deploy registers. Miniflux's storage tests, which need PostgreSQL, run in the sandbox. The cost of about 60 cards.

## Task 1: Build the gate

Code repository. One pull request.

- **The first call.** In every session and every chat thread, the first call of a complex tool, with any arguments, does nothing and answers with the tool's instructions and the line `Now call <tool> again, written this way.` The next call runs. A tool that shares its instructions with another runs at once after the other's first call: `escalate` and `request_info` for the coding steps, `new_card` and `edit`, `escalate` and `ask` for the project agent.
- **The pairing.** A step's profile names, per skill, the tools whose instructions it holds: `gated: {delegate: [delegate], escalate: [escalate, request_info], request_tool: [request_tool]}` for the coding steps, `gated: {new_card: [new_card, edit], escalate: [escalate, ask]}` for the project agent. The profile is the one list. A project file has no key for it.
- **The manual.** The tool `manual` replaces `guide` and the chat's `system`. With no topic it lists the topics: `factory`, the how-to texts that belong to no tool, then the instructions of each complex tool the session holds, named after the tool. A read of a tool's topic counts as its first call.
- **The record.** The gateway writes an audit row per call of a complex tool with the session and the step: `skill_handed` for a first call, `skill_read` for the manual's read. A chat row's tool call names the instructions it was answered with in `handed`. The operations manual of the code repository holds the queries per step.
- **Tests.** Hand-derived. The first call answers with the text and files nothing. The second call runs. The other tool of the same instructions runs at once. A manual read of the topic lifts the first call. The tools reach the model in the step's order.

## Task 2: Format refusals

Code repository. Same pull request or the next one, live before Task 3.

Each refusal names the limit, the value found and the fitting action, as "escalate: 1 choice, 2 to 5 are needed: add the course of action you would not take". Move a rule from the skill's text into the refusal only where code can check it, and delete it from the text then.

- `escalate`: 2 to 5 choices, each at most 60 characters. One question on one line. `reason` and `recommendation` not empty.
- `delegate`: title at most 70 characters, summary at most 600. No line number in the brief or the summary. `why` is one sentence.
- Read each of the four gated skills once more for further rules that code can check.

Changing a skill's text changes a pinned file. Show Sebastian the diff of each text before the merge.

## Task 3: Set up the measurement project

- Fork Miniflux at commit `59394d2` into three repositories on the forge, one per arm: `none`, `tools`, `tools+skill`. Keep the Apache 2.0 licence file.
- Register each as a factory project with its own month cap. Settle the two unchecked points first: registration without a deploy, and PostgreSQL in the sandbox. If the storage tests cannot run, the specs name the tests that need no database.
- Set the arms with the `steps` key:
  - `none`: `remove_tools: [outline, uses]` on `planner-spec`, `planner-cards` and `coding-card`.
  - `tools`: no change.
  - `tools+skill`: `add_skills` with the code-reading skill on the same three steps. The planner's steps already offer `manual`, which lists the skill as a topic.
- Write the four specs of the measure file once, and file the same text in each project.
- Ask Sebastian before the cards start: the run spends about 60 cards.

## Task 4: Run and read

Run the 12 plans. Do not steer a card in one arm that you would not steer in another.

**The code map's reading**, per arm and step, as the measure file says: median input tokens, median count of `read` calls, cards that pass their checks on the first try, cards done.

**The complex tools' reading**, per step, by the queries in the code repository's operations manual, section "The instructions of a complex tool": the sessions that called a complex tool, the calls that got the instructions, the sessions that never called a complex tool again after them, and the calls a refusal stopped. State the count of calls with every number. With fewer than 5 calls, report the cases one by one and no rate.

## Tasks 5 and 6: dropped

Decided on 2026-12-02: the gate is not tested against a session without it, so no cases are built, nothing is replayed and no card runs a second time.

## Task 7: Decide and clean up

- Write the results into the measure file: the code map's table, and the complex tools' reading.
- Propose to Sebastian, with the numbers: which arm each step keeps, and which instructions or refusals to change.
- Archive the three measurement projects after Sebastian's decision.

## Limits

- Calls of the complex tools are rare. 60 cards can give fewer than 10.
- Four planner sessions per arm show only a large difference.
- The models know Miniflux from their training. Every arm has the same advantage.
- The gate costs one more model turn at the first call of a session.
