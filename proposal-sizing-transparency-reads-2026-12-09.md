# Proposal: the track decided once, live sessions, and fewer code reads

Written 2026-12-09 after card #2621, whose analysis is [analysis-card-2621-2026-12-09.md](analysis-card-2621-2026-12-09.md). The case is captured for replay in [test-cases/2026-12-09-card-2621-inbox-clear/](test-cases/2026-12-09-card-2621-inbox-clear/README.md) (local only, not committed): the chat thread, the issue, the code commit, the five transcripts, every model call and two scripts that collect and measure a new run. The measures in section 6 are checked against it. Code paths are in the code repository, and `infra:` paths in the infra repository.

## Summary

1. **Whoever files a card decides its track: direct or plan.** The card size goes. Budget, agent time and the line bound come from the track.
2. **One measured correction:** when a direct card's diff passes the direct track's line bound, the check-in decides whether it goes on or is replanned. The push rule and the merge gate stop checking the same number.
3. **A session shows what it does while it runs:** reasoning, tool calls and a "now" line on the card, with older steps folded.
4. **The code is explored once and remembered.** The repo-map step becomes an exploration step on `small` that files a code memory: the places that matter, with their excerpts. Every later step starts from it and adds only what it finds new.
5. **Display limits leave the model's input,** so no filing loops on a length refusal.

## 1. The track, decided once

### Today

A card has a track (direct or plan) and a size (small, medium or large). Two steps decide them:

- The filer sets the track and may set a size in the card block ([cardblock.go:99](../ai-software-factory-code/internal/factoryd/cardblock.go), [cardblock.go:158](../ai-software-factory-code/internal/factoryd/cardblock.go)).
- The sizing step decides the size again: a label model first, `big` when the label is unsure ([sizing.go:128-149](../ai-software-factory-code/internal/factoryd/sizing.go)). Every size but small goes to the planner ([sizing.go:149](../ai-software-factory-code/internal/factoryd/sizing.go)). A filed small is sized again ([sizing.go:127](../ai-software-factory-code/internal/factoryd/sizing.go)).

On #2621 the project agent had read the code and filed `track: direct`. Sizing read 982 tokens of issue text and sent the card to four planner sessions, 49 minutes and 2.35 EUR with no code.

The size then drives five things:

| Use | Where | Value by size |
|---|---|---|
| Budget | [policy.go:1959](../ai-software-factory-code/internal/policy/policy.go) `sizeEUR` | 4, 5, 10 EUR |
| Agent time | [policy.go:1948](../ai-software-factory-code/internal/policy/policy.go) `SizeAgentTime` | half, base, one and a half times |
| Line bound | [plan.go:1576-1602](../ai-software-factory-code/internal/factoryd/plan.go) `sizeLines` | 300, 600, 1000 lines |
| Escalation draw | [escalation.go:165](../ai-software-factory-code/internal/policy/escalation.go) `CardDrawOf` | half, base, one and a half times |
| Planner's child cards | [plan.go:975](../ai-software-factory-code/internal/factoryd/plan.go) `sizeFindings` | each child carries a size |

The line bound is checked in three places: the worker's push rule, the supervisor's size trip ([supervise.go:311-318](../ai-software-factory-code/internal/factoryd/supervise.go)) and the merge gate ([gates.go:642](../ai-software-factory-code/internal/factoryd/gates.go)).

### Proposal

1. **The filer decides the track.** The writer knows the work best, so its track stands.
   - The project agent sets it when it files. It has read the code.
   - The planner sets it for its child cards: always direct.
   - Code sets it for a routine, roll or alert card, as today.
   - A human who types an issue may set it in the card block.
2. **One decider for an issue without a track: the track step.** Today's sizing step becomes a track step for this case only. It answers direct or plan with the label model, and `big` answers when the label is unsure. Nothing else decides the track, and nothing decides it again.
3. **The size goes.** Each of its uses takes its value from the track, and each value becomes one number in `infra:factory/policy.yaml`:
   - a direct card's budget, agent time, line bound and escalation draw;
   - the plan track's budget and the time of one planner session.

   The planner splits work into child cards that each fit the direct track, so `sizeFindings` and the child's size go.
4. **The one correction is a measurement.** When a direct card's diff passes the direct line bound, the supervisor's trip fires once and the check-in decides: go on, or replan. That covers the one real case, a direct card that turns out bigger. The push rule's and the merge gate's checks of the same number go. The risk classes keep their own use of a diff's size, which decides who approves a merge, a different question.

**What I recommend for the direct line bound: 600 changed lines,** today's medium bound. A direct card has no blind proofs, which the plan track writes. So a filer who picks direct for work up to 600 lines trades the proofs for speed. That is the call the filer makes.

**Before removing:** confirm that the push rule's bound has no other reason, for example the diff size the review can read (`maxDiffRead`, [gates.go:647](../ai-software-factory-code/internal/factoryd/gates.go)). That bound is far higher, so I expect none.

## 2. A session shows what it does

### Today

- The session tab shows only a model call's plain text ([board.go:3684](../ai-software-factory-code/internal/console/board.go) `sessionChat`). A tool-calling turn has none.
- The stream parser keeps text parts and drops reasoning parts ([opencode.go:1186-1191](../ai-software-factory-code/internal/factoryd/opencode.go)). GLM writes its thinking as reasoning.
- The transcript is stored live, event by event ([session.go:47-61](../ai-software-factory-code/internal/factoryd/session.go)), and kept 180 days.

### Proposal

1. **Record everything.** Write reasoning on the `model_call` event, uncut. Write each tool call with its input and the size of its result. The chat's session tools and the session tab read it through the one reader, `eachStep` ([chat_sessions.go:207](../ai-software-factory-code/internal/console/chat_sessions.go)).
2. **Show it like a chat.**
   - The newest steps are open: reasoning, tool name, one line of input, one line of result.
   - Older steps fold into one row per 20 and open on demand.
   - Use the chat's folded rows ([chat.js:169-176](../ai-software-factory-code/internal/console/static/chat.js)).
3. **A "now" line written by code:** "thinking 3 min 51 s, 116k tokens in context" or "reading internal/console/chat.go 380-620". It comes from the bus, as the chat's thinking line does.
4. **The path above the log:** "plan: step 2 of 4, spec" ([planparts.go:52-62](../ai-software-factory-code/internal/factoryd/planparts.go)).

## 3. The code is explored once and remembered

### Today

- **The repo map carries over, but holds nothing about the card.** The repo-map step runs first on `small` and files directories, conventions and the check command ([planmap.go:117](../ai-software-factory-code/internal/factoryd/planmap.go), [answers.go:87](../ai-software-factory-code/internal/answers/answers.go)). Every planner session gets it as `REPO_MAP` ([runner.go:3450](../ai-software-factory-code/internal/factoryd/runner.go)).
- **Every step rebuilds the picture of the relevant code from scratch.** On #2621:
  - `internal/console/chat.go` was read 26 times across five sessions, and `internal/factoryd/chat.go` 21 times.
  - The second criteria session read the same ranges as the first.
  - The planners ran 56 `rg`, `sed` and `cat` commands, against 4 `outline` calls.
  - The spec session found by 11:43 the two faults the project agent had named in the issue at 11:27.
- **Only filed parts travel.** `earlierParts` passes the filed spec and criteria to later steps ([planparts.go:433-451](../ai-software-factory-code/internal/factoryd/planparts.go)), not the code a step read.

### Proposal: one code memory, built once

1. **The repo-map step becomes the exploration step.**
   - It is still the first step, on `small`, with the code tools: `outline`, `grep`, `read` and the gateway's code tools, and no shell.
   - Its input is the card's intent and, when the project agent filed the card, the chat's own reads from its stored tool calls.
   - It files the directory map as today, plus a **code memory**: each place that matters for the card, with path, range, the excerpt and one line on why it matters.
   - It is one specialised agent with one job. Its profile says what a useful excerpt is, and its filing tool refuses a memory with no excerpts.
2. **The code memory is the one hand-over between steps.** It replaces the read list, so there is one mechanism, not two.
   - Every later step starts from it: spec, criteria and cards on the plan track, and the coding session on either track.
   - A step that reads something the memory lacks adds it with one tool, `remember`: path, range, excerpt and why. The next step sees the addition. Nothing is read twice to rebuild what an earlier step knew.
   - The memory is stored with the card, so a session restarted after its time limit resumes from it.
3. **Each step's brief takes what it needs from the memory.**
   - Spec and cards: the whole memory.
   - Criteria: the spec's change sites and their excerpts. Criteria judges behaviour more than code.
   - The coding session: the whole memory and the spec's change sites.
4. **The direct track needs no exploration step.** When the project agent filed the card, its reads are the code memory, and the coding session starts from them. A direct card a human filed without reads starts with the exploration step, then codes.
5. **No shell for the planner profiles.** Their reads go through the code tools, which return excerpts and leave a record. Files: `internal/prompts/profiles/planner-*.yaml`.
6. **One session per step stays.** A shared session would carry about 150,000 tokens into the cards step on every call. The memory carries what matters at a fraction of that.

### Files

- The exploration step's answer and filing: [answers.go](../ai-software-factory-code/internal/answers/answers.go), [planmap.go](../ai-software-factory-code/internal/factoryd/planmap.go), `internal/prompts/profiles/repo-map.yaml`.
- The `remember` tool: the gateway's tools ([tools.go](../ai-software-factory-code/internal/gateway/tools.go)).
- The memory in each brief: [runner.go:3450](../ai-software-factory-code/internal/factoryd/runner.go), [plan.go:3066](../ai-software-factory-code/internal/factoryd/plan.go) `planGuide`.
- The chat's reads into the card: the chat's `new_card` filing ([chat_tools.go](../ai-software-factory-code/internal/console/chat_tools.go)).

## 4. Display limits leave the model's input

Criteria 1 of #2621 filed three times. The tool's schema refused each one: `promise ... contains 90 Unicode code points, more than 80`. It sent the same draft back twice, then ran out of time: 14.8 minutes and 0.89 EUR.

The 80- and 100-character caps on criteria and questions are limits of the card face. The renderer shortens the text for display and the full text is stored, so the caps leave the schema ([answers.go](../ai-software-factory-code/internal/answers/answers.go)). Before removing a cap, check that no other step relies on it.

## 5. The planner's time

The planner class has 30 minutes of agent time for the whole card ([infra policy.yaml:273](../ai-software-factory-infra/factory/policy.yaml), "a plan is a single short answer"). Four sessions share it, so the cards session was cut after 109 s. With the plan track's own time per planner session (section 1, item 3), each step gets its own measured limit.

## 6. Order of work

| # | Change | Measured by |
|---|---|---|
| 1 | The track decided once: the filer decides, the track step only for an issue without one, size removed | No sizing row for a card that has a track. A direct card's first session starts within a minute of filing |
| 2 | Display limits out of the schema | No length refusal in any filing |
| 3 | The exploration step and the code memory, no shell for the planners | A file range read once in a card's whole run. A criteria session's prompt tokens at most half of #2621's 1.6 million. A direct card filed by the chat starts coding with no exploration step |
| 4 | Reasoning and steps on the session tab | During a call over 30 s the card shows the now line and the reasoning so far |
| 5 | The planner's time per session | No planner session cut by the card's total time |

Each item is one pull request, in this order.

**The replay.** After items 1 and 3, the same intent is filed again from the captured case, once on the direct track and once on the plan track, and measured with its `tools/measure.py`. The baseline: 49 min 13 s, 2.35 EUR, 77 calls, 4.64 million prompt tokens, no code. The real fix is 325 changed lines, 269 of them tests, which fits the direct bound of 600. A replay needs what does not exist yet: a copy of the code repository at `5564add0` without the CI file that pushes images, its project file, a driver that files one issue on a chosen track, and fixed answers to the planner's questions. The case's README lists them. Item 1 is the largest: about 15 files over `internal/policy`, `internal/factoryd` and `internal/console`, plus the policy file.

## Not verified

- That the push rule's line bound serves no other purpose (section 1).
- That opencode's event stream carries reasoning parts for every provider in the model map (section 2). It does for z.ai's GLM, where `reasoning_tokens` is filled.
- That no step relies on the display caps (section 4).
