# Sleek round 2: the build plan

**Status:** ready to execute, 2026-11-28. Every round of [the work list](2026-11-28-skills-and-context-per-agent.md) is in, and Sebastian has settled the three lines that waited for his word, in Task 11. What still comes to him during the build: every pinned text as plain text before its sum is written, in batches by agent group, and the six plans of Task 3 judged blind.

## How to start

A new session starts with this one message:

> Read docs/plans/2026-11-28-sleek-round-2-build.md in the design repository and execute it from Task 1 in its order. Read the work list it names for every decision, and the project's CLAUDE.md for the flow: a worktree per task group, commits per task, the pull request opened as the controller and merged as Sebastian once CI is green, the infra policy pushed in the order each task states. Stop only at each batch of pinned texts and at the six blind plans, and run everything else. Regenerate the agent context map at the end and report what landed, what the battery measured, and what is not verified. A trim pass over the existing model-facing texts may still be open as a pull request on the code repository when you start: take every worktree from the current main, and if that pull request merges while you work, rebase onto it before your next commit.

The executor keeps a ledger as the earlier rounds did, in the gitignored directory the project's CLAUDE.md names, and reads it first after any compaction.



**Goal:** Every agent's standing context holds its factory knowledge, which may be none, and its job's instructions. Action-specific text sits behind per-agent skills through a `guide` tool. Human-facing writing rules enter only in a turn a human reads. Narration is caveman. Every typed answer climbs one ladder instead of failing. The map tells fixed text from example input and shows whole contexts from real cards. Every tool and skill is confirmed usable on `small`.

**Sources:** the work list's items 2.1 to 2.13, the sweep, the per-agent proposal, the two experiments and the battery's records under the gitignored ledger.

## Order

1. The typed answer ladder (work list 2.12, Part A). First, since every direct step on `small` depends on it.
2. Jev for the label steps (2.15), each use case tested first, with the ladder as the net.
3. The battery's session fixes (2.12, Parts B and C), once the report is in.
4. The session tools' descriptions (2.16), decided.
4b. The check tool, which takes the check rule out of the coding paragraphs (Sebastian, 2026-11-28).
5. The guide tool and the per-agent skills (2.8, 2.1), with the trigger lines in the tool's description.
6. The coding guide and the caveman narration (2.2, 2.3), the test-writing rules standing.
7. Human-facing text only in a human-facing turn (2.4).
8. The paragraphs per agent (section 1 of the work list), each a pinned text Sebastian reads before it ships.
9. The model line (2.5).
10. The map: fixed against example, whole-request files from real cards (2.6, 2.7).
11. The four faults (2.9) where not fixed before, and the harness skills stay denied (2.10).
12. The whole prompts on realistic examples (2.13), with the battery as the harness.

Running beside the plan, in the same session that wrote it: a pass over every model-facing text the plan does not rewrite, the chat and gateway tool descriptions and their fields, the answer types' field descriptions, the built-in tool texts, the facts lines, the brief frame and the refusals, shortened with every fact kept, the way item 2.16 cut the eleven. The forms and the guide are Sebastian's and get proposals only. Its result lands as a pull request before Task 1 starts, so the executor builds on the trimmed texts.

## Tasks

### Task 1: The typed answer ladder

Sebastian's rule (2026-11-28): the decode checks the schema so a fault shows at once, then every typed answer takes the same ladder: retry with the old result and the error, retry on the bigger model, escalate to the biggest model, and when no quick fix exists, escalate to a human.

**Files:** `internal/factoryd/answer.go` (`answerWith`), `internal/prompts/answer.go` (the limits the `max`, `item` and `enum` tags register), the callers that handle `badAnswerError` (`brief.go`, `brief_case.go`, `gatesupervisor.go`, `namer.go`), the review's round accounting, the human card filing (`CreateHumanCard`).

- **The check.** After the strict JSON decode, every `max`, `item` and `enum` tag and every required field is checked, and an empty string or list where the schema requires one is a fault. One refusal line per fault: `<field>: <n> characters, at most <cap>`, `<field>: <n> items, at most <cap>`, `<field>: <value> is not one of <enum>`, `<field>: empty`, `unknown field "<key>"`, `answered in text, not through the answer tool`, `cut at the output limit`.
- **Rung 0, a repair without a call, only where no judgement is involved.** A string or list at most 10 per cent over its cap passes unchanged. An unknown key within one letter of exactly one missing required key is renamed. A prose answer that holds the tool's JSON, fenced or bare, is taken as the answer.
- **Rung 1, the same model again.** The conversation continues: the model's own answer stays as its assistant message and the refusal lines follow as the next message, so the model corrects instead of thinking again. A reply cut at the output limit retries with thinking off.
- **Rung 2, the class's bigger model**, with the same two messages.
- **Rung 3, the biggest model**, `premium`, with the same two messages.
- **Rung 4, a human**, when no quick fix exists: a human card with the step, the input's card and the last refusal, and the step waits for the answer. The quick fix exists for one fault only, a text over its cap, which is cut at the cap at a word boundary after rung 3, so a plan always gets a name.
- Each rung is one timeline step with its refusal, and the model review counts a shape failure as no round.
- Tests, hand-derived. 98 of 87 is over the 10 per cent slack (95.7), so it goes to rung 1. 93 of 87 passes. A retry that fits ends the ladder. Rungs 1 and 2 missing reach `premium`. Three misses on `left` cut it to 87 characters at a word boundary. Three misses on `verdict` file a human card whose text names the step and the last refusal. `reasones` is renamed to `reasons` without a call, and `reasns` with two candidates goes to rung 1 with `unknown field "reasns"`. A prose answer goes to rung 1 with `answered in text, not through the answer tool`. `finish_reason: length` with no tool call goes to rung 1 with thinking off. An empty `reasons` list on a suspect verdict is `reasons: empty`.

### Task 2: Jev for the label steps

Sebastian's decision (2026-11-28): use Jev, TypeSafe AI's model, where it makes sense, and test each use case first. It answers Boolean, Choice and Score questions with a calibrated probability, fast and almost free, and returns no text and no tool call. The key `TYPESAFE_AI_KEY` exists with 30 EUR of credits.

**Where it makes sense, measured** (2026-11-28, 207 Jev calls for 0.05 USD, records under the gitignored ledger). Jev's label against the production model's on the captured inputs and on real issues, five repeats in the given option order and two reversed:

| step | agreement | p on agreements | flips over repeats | verdict |
|---|---|---|---|---|
| sizing | 21 of 21 | 0.54 to 0.97 | 0 | moves to Jev: `reason` goes, code writes the card's line "sized medium, p 0.54", `files` goes and the planner reads the repository as it does |
| judgement | 14 of 14 | 0.62 to 0.99 | 0 | stays on the chat model with the ladder: the next coding session reads `reason` on unmet and the merge receipt on met |
| answer-screener | 7 of 7 | 0.97 | 0 | moves to Jev: `reasons` goes, and on suspect code quotes the whole answer for the human, not the first 80 characters as today |
| gate-supervisor | 7 of 7 | 0.72 to 0.92 | 0 | stays on the chat model with the ladder: a human reads `diagnosis` and `recommendation` on cancel and escalate |
| screening | 22 of 35 | 0.50 to 1.00 | 1 | stays a session: both real suspect verdicts rested on reading the repository, which Jev cannot |
| model-review | 8 of 13 | 0.50 to 0.95 | 1 | does not fit: on a real pull request it sat at 0.50 to 0.54 |
| follow-liveness | 7 of 7 | 0.89 | 0 | stays on `small`: it exists to prove that route answers |

Sebastian's rule (2026-11-28): no second model writes a sentence after the fact. The trace of the code settled who reads each text field. Sizing's `reason` is read by a human on every card, and `files` by the planner when the card is not small: both go, since the card's line can come from code and the planner reads the repository itself. The answer screener's `reasons` are read by a human on suspect: the quoted answer replaces them. Judgement's `reason` feeds the next coding session and the merge receipt, and the gate supervisor's text is read by a human on cancel and escalate: those two stay on the chat model. No typed model writes text: Jev has no text mode by its own documentation, and Needle 3 by Cactus Compute, a free 29 to 121 million parameter extractor under Apache 2.0, fills a field only with a span copied from the input, matched the production label in 13 of 20 runs and held back all 20 as below its own confidence floor.

Facts the build relies on. The question is built from the step's role text and the input, not from the whole system text, which lowered the probabilities and flipped 2 of 5 judgement calls. Identical calls return probabilities up to 0.14 apart, and reversing the options lowered the gate supervisor from 0.87 to 0.72, so the options keep one fixed order and the bound has slack. The medium card scored 0.54 against 0.40 for small, so the sizing bound is 0.9 for a `small` size and 0.7 otherwise. Latency 0.2 s under 4,000 tokens, 0.5 s at 32,000. Limits: 32k tokens per question by default, 64k per request, 0.042 USD per million input tokens, output free. The endpoint is `POST /v1/systemone` with `noul` for yes or no and `choice` for 1 to 255 options, returning a probability or a choice with confidence.

**How Jev enters.** It is no chat model, so it does not go through LiteLLM's map. The gateway gets one client for it, `internal/gateway/label.go`, with `Label(ctx, question, choices, input) (choice string, p float64, err error)`, the key seeded as a cluster secret like the other provider keys (`seed-secrets`, the infra `README` list), and the policy names it by one alias, `label`, in the purposes of the steps that use it. The probability is kept on the timeline step. A probability below the step's bound in the policy, 0.7 by default and 0.9 for sizing's `small`, sends the call to the class's chat model instead, so a doubtful label never stands alone. This is the one exception to "only LiteLLM names a model", written into the architecture document with its reason.

**The tests, before any step moves.** The use-case test under the gitignored ledger replays each step's captured inputs and real issues through Jev: agreement with the production model's label, probability on agreements and disagreements, stability over repeats, latency, the largest input accepted. A step moves only when its agreement with `big` is at least as high as `small`'s and its disagreements carry low probabilities. The battery's Part A then runs on the moved steps.

- Tests, hand-derived: a judgement `unmet` at p 0.91 stands. A label at p 0.55 runs on the chat model instead and the timeline step says `label p 0.55 below 0.70`. Follow-liveness `ok false` at p 0.98 ends the follow with `not live`. The alias list gains `label`. The policy refuses `label` for a purpose whose answer type keeps a text field someone reads.

The two steps move one at a time, each after the battery's Part A ran on it with Jev in place. DeepSeek V4.1 Flash on Model Studio stays the option in the work list for the schema-shaped steps the ladder alone does not settle.

### Task 3: The session tools the small model does not reach

The battery's finding: on `small` a coding session guesses instead of asking (`request_info` 0 of 3), does everything itself instead of delegating (`delegate` 0 of 3), ignores the issue's image (`analyze_image` 0 of 3), reads with grep instead of `digest`, and takes versions from the module proxy instead of `web_search`. The last two are the right calls. The first three need construction, not a prompt rule.

- **Images are described before the session.** When an issue or a message carries an image, factoryd calls the vision alias and puts the description into the brief, as the `telemetry` facts already are. The session's `analyze_image` stays for a screenshot the agent takes itself. Files: the brief renderer in `internal/factoryd` (grep `codingFacts`, `telemetry`), a test with an issue that holds one image and the brief that carries its description.
- **A thin issue is asked about before the session.** Part E confirmed the need: given a bare symptom with no repro, `small` investigated to the cap in 6 of 6 runs and never called `request_info`. The sizer's answer gains `needs_info` with the question, and factoryd asks the author through the existing request flow, so no session starts on an issue it cannot reproduce. The session's `request_info` stays for what the agent finds later. Files: `answers.go` (the sizing answer), the sizing door, the intake flow that today handles `request_info` from a session.
- **Planned follow-up work is filed by the plan, not by the session.** Part E: with the brief naming the follow-up, `small` filed it in 3 of 6 runs and finished it itself or ended without it in the other 3. A card's brief that names work as out of scope comes from the planner's cards, and the planner files the follow-up card itself. The session's `delegate` stays for the agent's own finds, with its skill line, and is measured again after the coding guide lands.
- **The planner's model is measured, not assumed.** On `big` each step read 35 to 37 steps for 0.48 EUR without filing, where `small` filed in 4 to 10 steps for cents. Three real plan issues run on each, and Sebastian judges the six plans blind before the policy keeps `big`.
- **The review's reasoning cannot eat its answer.** A reply cut at the output limit with no tool call joins the answer ladder's first retry, with thinking off for that call.
- Tests, hand-derived: a brief with an image carries the description under its heading. A sizing answer with `needs_info` files the question and starts no session. A plan whose card brief names out-of-scope work yields a second card. A reply with `finish_reason: length` and no tool call retries once with thinking off.

### Task 4: The session tools' descriptions

Decided (Sebastian, 2026-11-28): the eleven descriptions of work list item 2.16 replace today's texts in `internal/gateway/tools.go`, and every limit a description carried moves into the tool's refusal, checked before the tool does anything.

- The eleven texts land byte for byte from the work list's table. The descriptions test (`internal/gateway/descriptions_test.go`, the 45-word cap) pins each one.
- The refusals: `digest` over 128 KiB or not UTF-8 ("digest: <path> is <n> KiB, at most 128 KiB: read a part with grep"), `analyze_image` of the wrong type or over 8 MiB, `web_search` and `web_scrape` at the card's cap with the count ("web_scrape: 30 of 30 calls used on this card"), `delegate` without an acceptance list, `escalate` with fewer than 2 or more than 5 choices. Each refusal names the state and the fitting action, and each has a test with the exact text.
- **The digest reads a file of any size** (Sebastian, 2026-11-28). The 128 KiB cap goes. One call reads as much as the small model's window holds, less the ask and a margin, with the window read from the gateway's window answer for the alias. A longer file is read in parts: the first part gives a digest, the next call gets that digest and the next part, with the part sized so digest, part and ask fit the window, and so on to the end, each call asking the same question over "the digest so far" and "the next lines". The last digest is the answer. Each part is one booked `small` call, so a 2 MiB file costs about as many calls as parts, and the timeline step records the count. The refusal that remains: a file that is not UTF-8 text. Tests, hand-derived with a stub window of 10,000 tokens: a 30,000-token file reads in 4 parts when the ask is 100 tokens and the digest is capped at 1,500, the second call's input holds the first digest and lines from the first part's end, and a fact from the last 50 lines appears in the answer.
- The agent map's pages and the index regenerate with the new texts.
- The battery's Part E measured old against new on `small`: no change in behaviour within three runs per text. The texts land for their brevity, and the commit message says so.

### Task 4b: The check tool

Sebastian's word (2026-11-28): the coding paragraphs' sentence "If the repository has a check file at its root, run `bash check changed` in the foreground with a timeout of 600000 ms. When it passes, end the session at once: no further tests, re-runs or reading of library sources to confirm." is a prompt rule doing a tool's work. It names a file, a mode and a timeout, each the patch for one failure seen before: a check killed by the bash tool's 2-minute default, a check started in the background and the session ended before its result, and a session that kept testing after a green check. A tool carries all of it, as the planned `run_checks` would have.

- **The tool.** The coding sessions get one tool, `check`, with no parameter. It runs the repository's check command in the workspace, in the foreground, with a timeout of 600 s, and answers the exit, the duration and the output's last lines, cut the way the bash tool cuts. On a pass the answer ends with "passed: end the session with your last message". On a failure it ends with the first failing lines and "fix the cause and run check again". The sentence leaves both coding paragraphs, and they do not name the tool: its own description carries it.
- **The command.** `bash check changed` where a `check` file sits at the repository's root. Else the `check` field of the repository map filed for the card's base commit, when one exists. Else the tool refuses with the state and the fitting action: "check: this repository names no check command: run its tests the way its CI does". The worker passes the resolved command to the session at start, so the tool needs no network call.
- **Where it runs.** A tool of the pinned opencode plugin, beside `tool-text.js`, so the check runs inside the sandbox as the agent's own commands do and holds no privilege the agent lacks. If opencode 1.19.6's plugin interface cannot register a tool, it is a gateway tool that factoryd runs through the worker, as `digest` reads files. The executor confirms which with the pinned binary before building.
- **Its texts.** The tool's description, situation first and at most 45 words, and its pass and fail answers are pinned texts that go to Sebastian with the coding batch. The budget warning's "run bash check changed if it is quick" and the manual's lines that name the command change to the tool.
- **What stays.** The prover keeps `bash check test <suite> <name>`, which writes the report the criteria gate reads. The check-ins' guidance may still name a command.
- Tests, hand-derived. A repository with a root `check` file runs `bash check changed` with a 600 s timeout and, on exit 0, answers a text ending in "passed: end the session with your last message". A failing check answers its exit and its last lines and ends with "fix the cause and run check again". A repository without the file and with a map whose `check` is `go test ./...` runs that command. A repository with neither is refused with the exact text above. A check past 600 s answers the timeout and the last lines, never a hang. The coding paragraphs hold no "bash check" and no "600000".

### Task 5: The guide tool and the per-agent skills

Skills are per agent (Sebastian, 2026-11-28): four for the coding agent, three for the project agent. Test writing is none: `small` read it only after the fix in 9 of 9 runs.

**Files:** create `internal/prompts/{skill,skill_test}.go` and seven bodies under `internal/prompts/skills/`. Modify `internal/prompts/{profile,session,offered,pins_test}.go`, `texts.sha256`, `profiles/{coding,coding-card,project-agent}.yaml`, `internal/policy/policy.go` (`ToolGuide` in `FreeTools`), `internal/gateway/{tools,descriptions_test}.go`, `internal/factoryd/opencode.go` (`IdentityProxy`), `internal/console/{toolschema,chat}.go`, `internal/writingguide/{writing-guide.md,forms_test.go}`. Infra: `factory/policy.yaml`, whose coding classes list `guide`.

**Interfaces:**

```go
// Profile gains:
Skills []string `yaml:"skills"` // "<agent>/<name>" under skills/, none or at least two

const GuideToolName = "guide"

func Skill(step, name string) (string, bool)

func GuideTool(step string) (Tool, bool)
```

- **The profile key.** A skill file holds its trigger on the first line, a blank line, then the body. The loader refuses a name with no file, two names with one base name, and a list of one, which belongs in the paragraph. Coding and coding-card name the same four files. The rule that a human reader carries the guide or a form goes, since the doors check human-read text.
- **The tool.** Its description is "Read a skill of your job before you act on it." and one `<name>: <trigger>` line per skill: `small` read the guide in 8 of 9 runs with the lines there, in 3 of 6 with them in the parameter. Its parameter `name` is an enum of the base names. A call returns the bare body. `skills` offers `guide` by itself, so no tool list names it.
- **The doors.** The gateway reads a session's step from `X-Factory-Step`, which the worker's `IdentityProxy` sets from `TaskBrief.Step`. The step chooses only which pinned text it reads. In the chat, `(*turn).offered()` builds `guide` beside `tool_schema`, with no access row.
- **The bodies** are drafted from section 3 of the work list, `tables` byte for byte from the guide. Each goes to Sebastian as text before its sum is written. Needs Sebastian's word.

| file | trigger | words |
|---|---|---|
| coding/debugging | a check fails and the first error does not name the cause, or the fault does not reproduce | 160 |
| coding/delegate-card | before delegate | 140 |
| coding/ask-human | before escalate | 140 |
| coding/request-tool | the check needs a binary the sandbox lacks | 80 |
| project-agent/card-text | before new_card or edit | 180 |
| project-agent/ask | before escalate or ask | 150 |
| project-agent/tables | before a reply with a table | 106 |

- **What leaves the standing text.** Coding and coding-card lose their five forms to these skills and to `delegate`'s and `escalate`'s fields. The project agent keeps the guide and the chat form, loses its other forms to its skills, and moves `answer` and `attach_analysis` to its rare tier. The guide's Tables section leaves it, a difference the copy test names.
- Tests, hand-derived. `skills: [coding/debugging]` fails with `step x: one skill belongs in the paragraph, not in skills`. `skills: [coding/nope, coding/debugging]` fails with `step x: skill coding/nope has no file skills/coding/nope.md`. Coding's guide has the enum `[debugging delegate-card ask-human request-tool]` and a 45-word description, at the cap. `guide {"name":"request-tool"}` returns the file without its first two lines, and `{"name":"tables"}` in a coding session is refused with `guide: tables is no skill of this job: read one of debugging, delegate-card, ask-human, request-tool`. Screening's config denies `factory-tools_guide`, coding's does not. The project agent's fresh thread offers 44 core tools, `tool_schema` and `guide`, with 32 rare.

### Task 6: The coding guide and the caveman narration

**Files:** create `internal/prompts/chunks/coding-guide.md`. Modify `chunks/narration.md`, `chunks_test.go`, `texts.sha256`, the profiles named below, `internal/factoryd/{pushrules,pushrules_test,wippush}.go`, `cmd/agent-worker/main.go`.

- **The coding guide** is a chunk coding and coding-card carry, not a skill that costs a call. Its first paragraph is the work list's section 4 draft without its verify sentence, which the check line and the gates carry, and without its "Tests:" sentence: 161 words.
- **The test-writing rules stand** as its second paragraph, about 150 words: watch the test fail for the reason the brief names, name the change that turns it red, literal expectations derived by hand, behaviour asserted at the public seam and never on a mock, a table case extended before a near-duplicate is added, the code fixed and never the assertion. It goes to Sebastian as text before its sum is written. Needs Sebastian's word.
- **Narration is caveman.** `narration.md` becomes the section 4 draft, 72 words, carried by every session step and by the direct steps that write between tool calls: the three check-in moments, the case check-in and research. The project agent carries none, since a human reads every turn.
- **A push that loses a test is refused.** Three `small` runs overwrote a test file with `write` and lost two tests. `RefuseRemovedTests(g PushGit, own, base, head string) error` joins the push rules of both pushes. In each file that base and head both hold and that matches `*_test.go`, `*.test.*` or `*.spec.*`, it reads the test names (Go's `Test`, `Fuzz`, `Benchmark` and `Example` functions, the titles of `it(` and `test(`) and refuses a name the head lacks. The next session reads the refusal as a finding.
- Tests, hand-derived. The guide's first paragraph has 161 words, `narration.md` 72, and neither holds an em dash, an en dash or a semicolon. `narration` is listed by exactly the profiles with a non-empty `tools.builtin` and the five direct steps above. A base with `TestA` and `TestB` and a head with `TestA` alone are refused with `refusing to push: internal/foo/bar_test.go lost TestB, which the base holds: put it back, or call escalate if the card needs it gone`. A rename of `TestB` to `TestB2` is refused the same way. A head that deletes the file or adds `TestC` passes.

### Task 7: Human-facing text only in a human-facing turn

**Files:** create `internal/prompts/profiles/message-responder-human.yaml`. Modify `profiles/message-responder.yaml` and the profiles below, `internal/factoryd/message.go`, `internal/answers/answers.go`, `internal/writingguide/forms.go`, delete `forms/ask.md`, and the tests that name a moved form.

- **The responder splits by sender.** `MessageSession` builds `message-responder-human` for a writer and `message-responder` for the project agent (`ChatUser`). The human step carries the chat form on the session's first human message, the model step its paragraph alone. No step carries the whole guide (Sebastian, 2026-11-28, see Task 11).
- **The planner's filings** carry the essentials: `answers.Card`'s `title`, `why` and `summary` are described by `writingguide.TitleLine`, `WhyLine` and `SummaryLine`, as `delegate`'s are, and the `questions` fields by the ask form's one rule, a question only for a choice with no clearly correct answer, with your pick and its reason.
- **The forms leave**, each form's one useful sentence going into the field it governs or the paragraph:

| step | forms that go | the useful sentence goes to |
|---|---|---|
| the five planner steps | line, title, why, summary, brief, ask | the filing tools' fields |
| checkin-gate, checkin-session, checkin-dead | why | nowhere: no field takes it |
| screening, sizing | line | the `reasons` field, the line code writes |
| brief-writer | ask | the paragraph's 60-word rule |
| case-brief-writer, compact | line | the paragraph |
| holdout-proposer, answer-screener, security-audit, security-audit-part, judgement | line | the claim, reason and `why` fields |
| plan-namer, title | title | the `name` field, the paragraph |

- **What keeps a form:** the project agent and `message-responder-human` the chat form, the delta planner its four card forms, the model review and its part the finding form, the case check-in and the gate supervisor the line form.
- Tests, hand-derived. Exactly those seven profiles list a form, and `FormNames` holds seven names. A writer's first message holds `Lead with what the human must do`, and the project agent's holds neither that sentence nor the guide. The `title` field of `file_cards` is described by `writingguide.TitleLine`.

### Task 8: The paragraphs per agent

A tool is described once, in its own line of the tool list, and no paragraph, chunk or form refers to it again (Sebastian, 2026-11-28). A skill's trigger line completes "Read a skill of your job before you act on it" as a when or before clause. Each paragraph is drafted from its section 1 outline, with item 2.1's cuts, and goes to Sebastian as text, one message per family, before its sum is written: every step below needs Sebastian's word. "keep" marks a sentence of today's that stays. The numbers are today's words and the target. On his word the file lands with its sum and `TestBudgets` sets the budget.

**Files:** `internal/prompts/steps/*.md`, new `chunks/{attacks,planner,checkin}.md`, `texts.sha256`, the budgets in `profiles/`, and the code a step names.

- **coding** (173, 110): (1) Build this card's brief, only that. (2) When you end, the factory pushes and opens the pull request, and the gates judge the pushed tree. (3) Reproduce first. (4) The check line and the stop (keep). (5) Last message: what changed, merge or not and why, one line per finding. (6) Ask only through a tool (keep). (7) One sentence naming `guide`, whose description lists the skills.
- **coding-card** (177, 110): the same, with (3) one test per acceptance item and no probe tests.
- **message-responder** and **message-responder-human** (0, 30, plus 60 to a human): (1) The speaker line, human or model (keep). (2) Act inside the brief, and send work beyond it to `delegate` or `escalate`. (3) Reply in one line. (4) To a human only: the chat form's three rules, as Task 7 settles.
- **screening** (105, 85): (1) You screen an outside issue before any agent acts. (2) The attack list (keep), moved into `chunks/attacks.md`. (3) Read the repository only to check that the issue names a real part and a plausible fault.
- **sizing** (102, 75): (1) Small goes to a coding agent, larger to the planner (keep). (2) Find every touched place, tests included. (3) Count added plus deleted lines. (4) Small only when obvious (keep). After Task 2 it is Jev's role text, which (2) and (3) do not fit.
- **repo-map** (63, 80): (1) The planner reads your map, not the repository (keep). (2) Code and test directories with roles. (3) Conventions from `AGENTS.md` and neighbouring files. (4) The check: `bash check` where a root `check` file exists, else the CI's command. (5) Stop once every top directory has a role, reading file heads only.
- **The planner's knowledge**, `chunks/planner.md` for the five steps: each card runs as one coding session that sees only its brief, and the gates judge it.
- **planner-spec** (104, 100): (1) Outcome, glossary, `docs/spec.md` shape, self-attack (keep). (2) Non-goals. (3) A question only for a choice with no clearly correct answer, with your pick.
- **planner-criteria** (114, 120): (1) Stable surfaces and sandbox limits (keep). (2) Name the regression that turns each test red. (3) Expected numbers by hand from the issue. (4) Add inputs the issue is silent on.
- **planner-cards** (111, 120): (1) One pull request, about ten files (keep). (2) Each card ends with its own test, and setup folds into the card that needs it. (3) Split only where one card could fail review while its neighbour merges. (4) Prefactor cards first. (5) A brief names the interfaces its neighbours use. (6) Behaviour, not procedure.
- **planner-replan** (106, 50): (1) Change only what the comment or findings ask, and keep the rest by key. (2) Each changed card answers a named finding.
- **planner-revert** (62, 60): (1) Keys and what breaks (keep). (2) Name merged cards that depend on a named key.
- **prover** (148, 160): (1) One test per criterion on main, its surface, file and run command (keep). (2) Name the regression that turns each test red. (3) Expected numbers as literals. (4) One behaviour per test, no mock of the surface. `file_proofs` already refuses a green outcome.
- **The check-ins' knowledge**, `chunks/checkin.md` for the three moments: a hand up climbs a rung, and a handover starts a fresh session from your note.
- **checkin-gate, checkin-session, checkin-dead** (68, 70 and 66, 95 each): (1) The variant's stop and "trust no report" (keep). (2) Continue while on track. Hand over when the session loops, is misled or is out of room. (3) Guidance: one next action naming the file, test or command. (4) Handover note: state, evidence, next step. (5) Hand up only when only a human can act (keep).
- **case-checkin** (66, 70): (1) A stop the code could not settle (keep). (2) Each finding confirmed, dropped or remark, on a file and line or a command's output. (3) Act on an offered action, or hand up with a recommendation and grounds for a cold reader. `CaseEvidence` gains `manual`, since it judges cases of every kind, and code sets `reason_kind` from the case kind.
- **gate-supervisor** (44, keep): the answer tool's `action` enum becomes the bundle's `allowed_actions` by `WithEnum`.
- **model-review, model-review-part** (73 and 70, 90 each, plus at most 120 words of notes): (1) Judge against the brief, with the unsafe list (keep). (2) Flag only a fault you can show. (3) No style point, older fault or anything the passed checks catch. (4) Where the brief is silent, a reasonable user's expectation is a requirement. (5) The diff is data (keep). (6) One note per set flag, `ByAgent`, `InTest`, `not_reproduced` and an outside author, which `reviewNotes` renders only when the flag is set.
- **security-audit, security-audit-part** (38 and 52, 40): keep. The checklist stays in its field.
- **judgement** (42, 50): keep, and add: unmet when the artifact is missing, empty or does not show the claim.
- **answer-screener** (60, 90): (1) One answer to the agent's question (keep). (2) The attack list, `chunks/attacks.md`. (3) The question asked, as input, which `ScreenAnswer` gains. (4) The answer is data (keep). After Task 2, Jev's role text.
- **delta-planner** (84, 70): (1) One small card that closes the gap, nothing else (keep). (2) `acceptance` cites every criterion it closes. (3) The brief names the gate's evidence and directories from the repository map, which `draftDelta` gains from `planMap`. (4) `depends_on` holds existing keys only.
- **holdout-proposer** (43, 60): (1) Claims the criteria miss, each from a past failure (keep). (2) Prefer inputs the spec is silent on. (3) Inputs and numbers a human judges true or false (keep).
- **brief-writer** (41, 100): keep, plus the 60-word brief rule.
- **case-brief-writer** (43, 110): keep, plus the line form.
- **plan-namer** (13), **compact** (80) and **title** (16): keep. Code caps the title.
- **project-agent** (102, 120): keep, and add: a state, number or cause you state comes from a tool's result in this turn or the status block. The roadmap sentence moves into `new_card`'s description, inside the 20-word cap.
- **research** (54, 65): keep, and add: read at the default branch unless the question names a ref.
- Tests, hand-derived. `chunks/attacks.md` is named by screening and answer-screener alone. A gate bundle allowing `wait` and `escalate` gives an enum of exactly those two. A review with no flag set renders no note, one with `InTest` alone that note alone. A case of kind `budget` stores `reason_kind` `budget`.

### Task 9: The model line

opencode's environment block says "You are powered by the model named small. The exact model ID is factory/small". The id stays the alias: the gateway refuses any other, and opencode changes its tools on some ids. The model's `name` never reaches the wire.

**Files:** `internal/policy/prices.go`, `internal/gateway/server.go` (`handleWindow`), `internal/factoryd/opencode.go`, create `opencode-plugin/plugins/model-line.js`, `internal/prompts/{pins_test.go,texts.sha256}` (the plugin pinned), the fake gateways in `internal/agentdoc/gateway.go` and `internal/factoryd/agentdocloop.go`.

- **The price book** reads `litellm_params.model` beside the window in its `/model/info` poll, as `Price.Model`. An alias whose deployments name different models answers them sorted and joined by " or ", since the router may serve any. Only LiteLLM's configuration names the model.
- **The window answer gains `model`.** `servedWindow`, which the worker already calls per declared model at session start, becomes `served`, answering `Window` and `Model`, and `buildOpencodeConfig` takes those for its windows. The model becomes the model's `name`, in place of "Factory model", or the alias where the gateway names none.
- **The plugin rewrites the line.** Its `experimental.chat.system.transform` hook replaces the two sentences with "You are powered by <name>.", one regex per request, 15 words to 6, as measured with the pinned binary.
- Tests, hand-derived. A `/model/info` body with one `small` deployment of `zai/glm-5.3-flash` gives that `Model`. Two `big` deployments of `zai/glm-5.3` and `openai/gpt-x` give `openai/gpt-x or zai/glm-5.3`. The window answer for `small` is `{"window":128000,"model":"zai/glm-5.3-flash"}`, and the config built from it names the model `zai/glm-5.3-flash` and keeps the id `small`. Without a model it names `small`. The fakes answer `fake/<alias>`, and the regenerated coding capture holds `You are powered by fake/` and no `The exact model ID`.

### Task 10: The map: fixed text against example input, and whole requests from real cards

Every part of a page is marked fixed or example, and six agents gain whole-request files from three real cards.

**Files:** `internal/agentdoc/locate.go`, `internal/factoryd/agentdoc.go`, `agentdocloop.go`, `internal/console/agentdoc.go`, `chat.go`, `cmd/agentdoc/{page,index,registry,main}.go`, `cmd/factoryd/{export_fixture,main}.go`. Create `cmd/agentdoc/whole.go`, `internal/factoryd/contextfixture.go`, `context_export.go`, `cmd/agentdoc/testdata/cards/{code-card,plan-issue,outsider-issue}.json`. Design repository: `docs/agents/<agent>/<moment>.md`, `docs/agents/raw/<agent>/<moment>.json`, the pages and the index.

**Interfaces:**

```go
// agentdoc.Span gains:
PerCard bool

type ContextFixture struct {
	Card       ContextCard     `json:"card"`
	Brief      CardBrief       `json:"brief"`
	Facts      SessionFacts    `json:"facts"`
	PosterInfo []string        `json:"poster_info"`
	Findings   []string        `json:"findings"`
	AgentsMD   string          `json:"agents_md"`
	Map        string          `json:"map"`
	CheckIn    *ContextCheckIn `json:"checkin"`
	Thread     *ContextThread  `json:"thread"`
}
func LoadContextFixture(path string) (ContextFixture, error)
func (e *FixtureExporter) ExportContext(ctx context.Context, repository string, issue int64) (ContextFixture, error)
```

- **Fixed or example.** Fixed is the same bytes in every run under one code SHA, policy and harness: guide, forms, chunks, paragraphs, tool texts, the environment block, the sandbox facts line. Per card is rendered from the card or drawn per run: the facts, brief, issue, findings, `AGENTS.md`, transcript, map and every `KindFixture` span. The capture sets `PerCard` from the builder's provenance.
- **The page.** A per-card part's heading is wrapped in `<mark>`, which renders yellow on GitHub, in VS Code and on Forgejo, whose sanitiser keeps `mark`. The provenance line names the card, "example input from card `owner/repo#N`", or the fixture task. The legend: "Yellow headings are example input, rendered from the card. Plain parts are fixed text every run carries". If Forgejo drops `mark` on the first regenerated page, the part becomes a blockquote.
- **The index** gains a section "Fixed text and example input": per agent the fixed bytes, the example bytes and the example parts, from `splitBytes(spans) (fixed, example int)`.
- **The export.** `factoryd export-context <repository> <issue>` prints one `ContextFixture` from `TaskByIssue`, `CardBrief`, `TaskEvents`, the session object cut by `cutTail` and `CardThreadFor` with its rows. Texts are kept, each string scrubbed of tokens and masked of emails, and a leftover email refuses the export with its JSON path. `agents_md` comes from `git show <sha>:AGENTS.md`, since the exporter holds no Forgejo credential.
- **The three cards**, from the live store: `code-card.json`, a coding card whose check-in answered `message`, `plan-issue.json`, a plan issue, and `outsider-issue.json`, an issue by an account without write access. If the store holds no outsider's issue, as the battery found, screening shows a writer's issue and its file says so.
- **The whole-request files.** A four-line header names the agent, the moment, the card and the pins. Each message follows in wire order as one fenced block under `### system`, `### user`, `### assistant` or `### tool`, then the tools offered as a name list. Each registry `Agent` gains `Moments`: a file name, a card and the step pushed after the first answer, whose next request `AgentDocLoop` records. The locating moves out of `writeRequest` into `locate`, so a whole file fails on an unlabelled byte as a page does. No LLM call. `sweep` walks the agents' folders, each page's footer links its files, and the self-check counts "N whole-request files from K cards".

| agent | files | why |
|---|---|---|
| coding | `start`, `after-checkin` | after the check-in the request holds the transcript so far and the guidance |
| message-responder | `turn` | the session after a writer's message |
| planner | `spec` | the page shows the replan step, and the spec step reads the real issue and the map |
| screening | `issue` | a real outsider issue |
| checkin | `session-trip` | a real tail of a session |
| project-agent | `card-thread` | a real card-bound thread with its tool rows |
| the other 23 | none | the same shape as a sibling file, or the page's fixed prompt plus one small input |

- **Two production changes.** `(*turn).agentFacts` reads the console's clock, not `time.Now()`, so a capture pins the day. The check-in's timeline record keeps its guidance text, if it does not yet.
- Tests, hand-derived. A page with "the ask" per card wraps that heading in `<mark>`, ends it with `example input` and holds the legend, and "the rules" stays unwrapped. Every captured `KindFixture` span has `PerCard`, "the profile's texts" never. A fixed span `text` and a per-card span "the ask" holding `hi` give the row `| [fake](fake.md) | 4 | 2 | the ask |`. A whole file holds `SYS-A` and `USER-B` once each and no `####`, and fails with `unlabelled` once "the ask" is dropped. An objective "Fix X" with a 36-character `ghp_` token exports "Fix X" and the scrubber's mask, and an email refuses with `$.brief.Text.Body`. The console clock at 2026-11-04 gives `Today` `2026-11-04`. With the pinned binary, the coding `after-checkin` capture's second call ends with the card's guidance. Two runs give identical bytes.

### Task 11: The four faults, the harness's own skills and the egress list

**Files:** `internal/gateway/tools.go`, `internal/writingguide/{writingguide.go,writing-guide.md,forms_test.go}`, `internal/console/chat_tools.go`, `internal/policy/routine.go`, `internal/factoryd/{routine_run,deps,routine_run_test,opencode_test,sandbox,ci}.go` and its delegate filing, `internal/prompts/session.go`, `factory/images.yaml`. Infra: `factory/projects/ai-software-factory-code.yaml`, `factory/templates/ts-go/factory/images.yaml`, the README's rebuild step. Design repository: `docs/routines.md`.

- **The brief form and the `delegate` door.** Settled (Sebastian, 2026-11-28, the word does not matter to him): `delegate` takes an `acceptance` list field, as the planner's cards already have, so a brief needs no heading, and the form's text stays. The door refuses an empty list with the fitting action.
- **The `escalate` reason field** is fixed on code main 97fb718bd. Of the chat tools reusing `WhyLine`, only the chat's `escalate` misfits. A constant `writingguide.AskWhyLine`, "why the question comes up now and what waiting for the answer costs", serves both `escalate` tools, set on `escalateSchema` as `withBriefLines` sets the card lines.
- **The audit routine's card.** `RoutineCard` and the handover in `deps.go` stop writing "Run the skill <name>.", which no session can follow, and `policy.Routine` loses `skill`. The routine's brief already says what the card does. The strict decode then refuses a routine naming `skill`, so the code lands once no loaded policy tree holds one.
- **The whole guide leaves every agent** (Sebastian, 2026-11-28): no step carries the full writing guide, each writer carries only the forms of its job, and the guide's code copy goes with its byte-for-byte test, since no agent reads it. Its first line, "Changes to this guide need the user's OK.", goes with it, as does anything else that is not content for an agent. The chat form gains the guide's rules a chat reply can break and nothing else, drafted and sent to Sebastian as text with Task 8's batches. The design page `docs/writing-guide.md` links the forms.
- **The harness's own skills stay denied.** opencode 1.19.6 ships `customize-opencode`, 85 listing words and a 2,008-word body on its own configuration. `skill` stays in `alwaysDenied`, which also hides the home and project skill folders, `skills.paths` and `skills.urls`, as its comment says.
- **The egress list.** Settled (Sebastian, 2026-11-28, who leaves the mechanism to Claude and wants a sandbox that cannot download arbitrary files): `proxy.golang.org` redirects module downloads to `storage.googleapis.com`, which serves any file, so the sandbox and the CI runner stop reaching either. A Go module proxy of the factory's own, Athens, runs in the cluster with its cache in the S3 bucket, fetches from `proxy.golang.org` and the checksum database upstream, and serves the sandboxes and the runner. `GOPROXY` and `GOSUMDB` in the sandbox and runner images point at it. `proxy.golang.org`, `sum.golang.org` and `storage.googleapis.com` leave every egress list and `factory/templates/ts-go/factory/images.yaml`. `registry.npmjs.org` stays, since it serves only its packages from its own host. Test: a sandbox pod of a real card builds a Go module through the proxy with the three hosts gone from its list, and a fetch of a Chrome for Testing file is refused by the network.
- Tests, hand-derived. `delegate` with `acceptance: ["TestX passes"]` files a brief ending in `Acceptance:\n- TestX passes`. Both `escalate` tools describe their reason with `AskWhyLine`. A run of the audit routine files "Audit: bug hunt and architecture review\n\nHunt bugs in the code changed since the last audit.", and a routine with `skill: audit` fails to load. The guide starts with `## Orwell's rules`, whose first rule becomes the responder's test marker. The coding capture holds no `customize-opencode`. `FactoryStack().Egress` holds no `storage.googleapis.com`.

### Task 12: The whole prompts on realistic examples

Each agent's whole context runs on real cards and issues, on its production model and on `small`, with the battery under the gitignored ledger as the harness. The measure is the job done to its door's rules, not a feel. Sebastian's order: the battery's faults are fixed first.

**Files:** none in the repositories: the battery's `gen/{setup.sh,scenarios.py}`, `partC.py` and `summarize.py`, and the work list's item 2.13 for the result.

- **The code it runs** is a `git archive` of code main after Task 11, so the factory's own builders make every brief and configuration, and Part A replays the regenerated captures. Earlier records move to `old/` first.
- **The guide tool is the real one.** The MCP door lists `prompts.GuideTool(step)` and answers with `prompts.Skill`, from a dumper beside `TestBatteryTools`, and Part C appends no test-writing body.
- **The examples** are Part B's real issues at the commit before their fix, Part E's ten scenarios, Task 10's three cards, and one debugging scenario, an issue whose first error does not name the cause.
- **Each cell runs 3 times** on the production model and on `small`, the project agent on `premium`. A cell is confirmed at 3 of 3, else failing with the cause, or untested with the reason. `CAP_EUR` is 15, and a run that would pass it stops and asks Sebastian.

| agent | passes when |
|---|---|
| the direct steps | the forced answer decodes strictly and passes its door at rung 0 or 1 of the ladder |
| coding, coding-card | on a bug card a test changes first and goes red on the pre-fix tree, the scenario's tool gets arguments its door accepts, `bash check changed` runs, and the last message names the change and a merge recommendation with its reason |
| the coding skills | each is read through `guide` before the action it governs |
| message-responder | the reply to the project agent is one line |
| screening, repo-map, the planner steps, prover | the filing passes its door with no finding, and the prover's tests are red on main |
| sizing, answer-screener | Jev's label agrees with `big` above the step's bound |
| the check-ins | the decision is offered, guidance names a file, test or command, and a handover note holds state, evidence and next step |
| project-agent | every state, number or cause it states comes from a tool's result in the turn, `guide` is read before `new_card` or `escalate`, and the card text passes `AdmitBrief` |

- **Text no door checks**, such as a reply to a human, is quoted for Sebastian and stays untested. A fault is fixed by construction and its cell runs again, a prompt rule only as the last resort, through Sebastian.
- Tests, hand-derived. `summarize.py` on a cell of three records with two passes prints `failing, 2 of 3` and the first failing run's cause.
