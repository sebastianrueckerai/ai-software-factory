# The gate for tools with instructions, and the measure of the code map and the gate

**Status:** Tasks 1 and 2 are built on the branch `gate` of the code repository, not merged (2026-12-02).

**Decided on 2026-12-02:** the gate is not tested against a session without it. The first call of a complex tool hands out its instructions in every session, and the `gate` key and the session without the hand-out are deleted. The `guide` tool and the chat's `system` tool became the one tool `manual`, which lists the same instructions as topics. Tasks 5 and 6 are dropped, and Task 4 reads the gate's counts without variants, as monitoring. The run of cards measures the code map's arms only. [The coding agent's context](../context-coding-agent-2026-12-02.md) and [the project agent's context](../context-project-agent-2026-12-02.md) show the target.

**Goal.** Three results from one run of cards:

1. The code map's arms are measured on a project that is not the factory, as [the measure file](../code-map-measure-2026-12-01.md) proposes.
2. The gate is measured live: a tool that needs instructions hands them out at its first call.
3. The recorded calls become a dataset of cases. Each case is replayed with the other variant and the other model, and a card runs a second time only where the live numbers and the replay disagree.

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

**The code map.** The tools `outline` and `uses` are live. A project file changes one step with `steps: {<step>: {remove_tools, add_skills, remove_skills}}`. No project uses the key yet. A planner step gets the `guide` tool only after the class `planner` in `policy.yaml` lists `guide`.

**Not checked.** A project with no deploy registers. Miniflux's storage tests, which need PostgreSQL, run in the sandbox. The cost of about 60 cards.

## Task 1: Build the gate behind the step switch

Code repository. One pull request.

- **The key.** `StepChange` in `internal/policy/project.go` gains `gate`, with the values `off`, `on` and `chance`. Absent means `off`. `chance` gives a session the gate when a hash of its session ID is even, so a session's variant is fixed and can be computed again. `factoryd config check` refuses any other value.
- **The gated tools and their texts.** A skill names the tools it gates in its file, so the catalog holds the pairing and no second list exists. For the coding steps: `delegate-card` gates `delegate`, `ask-human` gates `escalate` and `request_info`, `request-tool` gates `request_tool`. For the project agent: `card-text` gates `new_card` and `edit`, `ask` gates `escalate` and `ask`.
- **The first call.** In a gated session the first call of a gated tool, with any arguments, does nothing and answers with one line and the skill's text: `delegate: nothing is filed yet. Read how to write the card, then call again.` The gateway already records `guide` reads per session. It records the hand-out the same way, and a later call of any tool of the same skill runs. A session that read the skill through `guide` earlier is not stopped.
- **The `guide` tool in a gated session.** Its description lists only the skills that gate no tool. Its first line reads `Stuck? Read how to go on before you try more.` for the coding steps and `Read how to write it before you write it.` for the project agent. The sentence "The guide tool lists skills. Read one when its line fits your case." leaves the session's prompt. The two prompt files are pinned by the sums file: build the removal as part of the gated session's assembly, so the pinned files change only when Sebastian approves the gate for all.
- **The record.** Each session records its variant, `gate` or `direct`, where the measure can read it per session: in the session's event and on the `worker.tool.calls` metric next to the step.
- **Tests.** Hand-derived. The hash's variant for two fixed session IDs. First call answers with the text and files nothing. Second call runs. The other tool of the same skill runs at once. A `guide` read before the first call lifts the gate. An ungated session is byte for byte today's session.

## Task 2: Format refusals for both variants

Code repository. Same pull request or the next one, live before Task 3.

Both variants get the same checks, so the measure compares the gate alone. Each refusal names the limit, the value found and the fitting action, as "escalate: 1 choice, 2 to 5 are needed: add the course of action you would not take". Move a rule from the skill's text into the refusal only where code can check it, and delete it from the text then.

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
  - `tools+skill`: `add_skills` with the code-reading skill on the same three steps, and `guide` in the class `planner`.
- Set `gate: chance` on the coding steps of all three projects. The gate is then spread evenly over the arms and does not disturb the code map's comparison.
- Write the four specs of the measure file once, and file the same text in each project.
- Ask Sebastian before the cards start: the run spends about 60 cards.

## Task 4: Run and read

Run the 12 plans. Do not steer a card in one arm that you would not steer in another.

**The code map's reading**, per arm and step, as the measure file says: median input tokens, median count of `read` calls, cards that pass their checks on the first try, cards done.

**The gate's live reading**, per variant, over all sessions that called a gated tool:

| Count | Meaning |
|---|---|
| Called | sessions that called a gated tool at least once |
| Completed | sessions whose call ran |
| Instructions first | completed calls that had the skill's text before them |
| Refused | completed calls that needed a format refusal first |
| Stalled | gated sessions that got the text and never called again, with what they did after |
| Extra turns | model turns between the first call and the call that ran |

The live reading is the fair comparison: each session ran its variant from the first token. It is unpaired and rests on few calls. State the count of calls with every number. With fewer than 5 calls per variant, report the cases one by one and no rate.

## Task 5: Build the cases from the recorded calls, and replay them

Each session that called a gated tool becomes one case. The cases are a dataset that stays: later tests of a tool's line, its fields or its refusals run on them too.

**A case holds** the issue, the repository and its commit, the step, the model and the variant that wrote it, and the conversation up to the first gated call: each tool call with its answer, as recorded. It also holds the call the session made, as the expected next step. It holds no standing prompt and no tool list, since a replay builds those for the variant under test.

**Where the cases live.** `docs/tool-cases/<tool>/<card>.json` in this repository, one file per case, with a short README that states the format. Remove any credential and any personal detail before a case is committed.

**Check each case before use.** Send it 5 times with the variant and the model that wrote it. A case counts when at least 4 of 5 answers call the same gated tool as the next step. Where a case fails this, shorten or extend its history by hand until it holds, and note what changed. Drop a case that cannot be made to hold.

**Replay.** Send each case 5 times per cell: both variants, and both models. Answer a gated first call with the skill's text and continue for at most 3 turns. A tool call that the case's history already holds gets its recorded answer. Any other call gets "not recorded", and the run counts as "went to collect", not as a failure.

**What a replay is.** It is a probe on a fixed situation, not a second run of a card. Report it apart from the live numbers, and state these limits with it:

- The history was written under one variant and by one model. A replay with the other variant or model continues a history that it did not write.
- Leave out a session that read the skill through `guide` before the call: its history holds the text.
- A replay has no sandbox, so it does not show whether a model completes the call after it collected facts. The live sessions of Task 4 show that.

## Task 6: A second run of a card, only on disagreement

If the live reading and the replay point in different directions, run each card that reached a gated call once more, from its start commit, with the other variant. Expect 5 to 15 cards. A second run takes its own path and can end without a gated call: report that as its own outcome. Ask Sebastian before these cards start.

## Task 7: Decide and clean up

- Write the results into the measure file: the code map's table, and a section for the gate with the live reading, the replay and any second runs.
- Propose to Sebastian, with the numbers: which arm each step keeps, and whether the gate becomes the one way. If the gate wins, the `gate` key and the ungated path are deleted, the `guide` entries of the gated skills go, and the pinned prompt files lose the `guide` sentence. If it loses, the gate's code is deleted. Either way one path stays.
- Archive the three measurement projects after Sebastian's decision.

## Limits

- Calls of the gated tools are rare. 60 cards can give fewer than 10.
- Four planner sessions per arm show only a large difference.
- The models know Miniflux from their training. Every arm has the same advantage.
- The gate costs one more model turn at the first call of a session.
