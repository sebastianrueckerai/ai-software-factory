# The agent context map

One page per agent: the first model request verbatim, every part pinned to the builder that wrote it, the offered tools under their server's provenance. This index is computed from the same captures as the pages — sizes, hashes and counts, no verdicts.

## The self-check

- code SHA `c8cd5560000964e94f9aaf1f0a190cf3f9c6fd60`; every permalink points there.
- policy `38e7da2a88e9`, the tree the captures read.
- harness `opencode 1.19.6`, the pinned opencode the loop captures drove.
- unlabelled spans: 0 — the tool exits non-zero on any unlabelled byte, so an index that shipped means none.
- 7 whole-request files from 3 cards.
- 38 pages. Regenerate at the code repository's root: `go run ./cmd/agentdoc -out <design repo>/docs/agents -flow <design repo>/docs/card-flow.md -policy <infra repo>/factory -opencode <pinned opencode>`; no LLM runs.

Fixture ids: `agentdoc-fixture` (coding, screening, planner, prover, message-responder, checkin, case-checkin, architect, architect-audit, model-review, security-audit, gate-supervisor, judgement, delta-planner, holdout-proposer, proof-judgment, answer-screener, track, thin-issue, asked-question, several-asks, card-editor, field-repair, intent-check, plan-namer, digest, image-look, follow-liveness); `t-chat-fixture-2026-11` (project-agent, tell-read, plan-question, case-last-call, research, compact, title, attachment-digest, read-digest, vision). Every capture is a fixture task, not live data.

## The inventory

The table counts each agent's first request: every word the model reads before its first answer. `tools` is the number of tools offered, and for the project agent also the rare tools that come on request through tool_schema. `words` is the total. `harness` is opencode's own text, which a direct call has none of. `forms` is the forms of the job. `job` is the two factory chunks, the step's paragraph and the card's facts. `tool text` is the descriptions of the offered tools. Each agent's page shows every part with the code that wrote it.

| agent | model | tools | words | harness | forms | job | tool text |
|---|---|---|---|---|---|---|---|
| [coding](coding.md) | `small` | 25 | 2686 | 715 | 0 | 853 | 1118 |
| [screening](screening.md) | `small` | 6 | 755 | 252 | 0 | 370 | 133 |
| [planner](planner.md) | `big` | 21 | 1786 | 341 | 0 | 340 | 1105 |
| [prover](prover.md) | `big` | 9 | 1231 | 487 | 0 | 496 | 248 |
| [message-responder](message-responder.md) | `small` | 25 | 3780 | 715 | 1044 | 903 | 1118 |
| [checkin](checkin.md) | `big` | 10 | 855 | 0 | 0 | 455 | 400 |
| [case-checkin](case-checkin.md) | `big` | 10 | 1101 | 0 | 71 | 471 | 559 |
| [architect](architect.md) | `premium` | 7 | 596 | 0 | 0 | 316 | 280 |
| [architect-audit](architect-audit.md) | `premium` | 7 | 453 | 0 | 0 | 235 | 218 |
| [model-review](model-review.md) | `big` | 1 | 682 | 0 | 202 | 171 | 309 |
| [security-audit](security-audit.md) | `big` | 1 | 264 | 0 | 0 | 38 | 226 |
| [gate-supervisor](gate-supervisor.md) | `big` | 1 | 433 | 0 | 71 | 242 | 120 |
| [judgement](judgement.md) | `big` | 1 | 88 | 0 | 0 | 65 | 23 |
| [delta-planner](delta-planner.md) | `big` | 1 | 258 | 0 | 0 | 143 | 115 |
| [holdout-proposer](holdout-proposer.md) | `big` | 1 | 195 | 0 | 0 | 142 | 53 |
| [proof-judgment](proof-judgment.md) | `big` | 1 | 453 | 0 | 0 | 345 | 108 |
| [answer-screener](answer-screener.md) | `big` | 1 | 169 | 0 | 0 | 147 | 22 |
| [track](track.md) | `big` | 1 | 102 | 0 | 0 | 93 | 9 |
| [thin-issue](thin-issue.md) | `big` | 1 | 111 | 0 | 0 | 87 | 24 |
| [asked-question](asked-question.md) | `small` | 1 | 50 | 0 | 0 | 32 | 18 |
| [several-asks](several-asks.md) | `small` | 1 | 67 | 0 | 0 | 44 | 23 |
| [card-editor](card-editor.md) | `big` | 1 | 1328 | 0 | 1222 | 13 | 93 |
| [field-repair](field-repair.md) | `small` | 1 | 68 | 0 | 0 | 52 | 16 |
| [intent-check](intent-check.md) | `big` | 1 | 107 | 0 | 0 | 52 | 55 |
| [plan-namer](plan-namer.md) | `small` | 1 | 38 | 0 | 0 | 13 | 25 |
| [digest](digest.md) | `small` | 0 | 0 | 0 | 0 | 0 | 0 |
| [image-look](image-look.md) | `vision` | 0 | 0 | 0 | 0 | 0 | 0 |
| [follow-liveness](follow-liveness.md) | `small` | 1 | 16 | 0 | 0 | 6 | 10 |
| [project-agent](project-agent.md) | `premium` | 45 + 26 on request | 3187 | 0 | 1044 | 235 | 1908 |
| [tell-read](tell-read.md) | `premium` | 11 | 1563 | 0 | 1044 | 235 | 284 |
| [plan-question](plan-question.md) | `big` | 11 | 1706 | 0 | 1044 | 235 | 427 |
| [case-last-call](case-last-call.md) | `big` | 2 | 1810 | 0 | 1044 | 235 | 531 |
| [research](research.md) | `big` | 6 | 335 | 0 | 0 | 142 | 193 |
| [compact](compact.md) | `small` | 0 | 90 | 0 | 0 | 90 | 0 |
| [title](title.md) | `small` | 0 | 33 | 0 | 0 | 33 | 0 |
| [attachment-digest](attachment-digest.md) | `small` | 0 | 0 | 0 | 0 | 0 | 0 |
| [read-digest](read-digest.md) | `small` | 0 | 0 | 0 | 0 | 0 | 0 |
| [vision](vision.md) | `vision` | 0 | 0 | 0 | 0 | 0 | 0 |

## Fixed text and example input

Fixed text is the same bytes in every run under one code SHA, policy and harness: the forms, the chunks, the paragraphs, the tool texts, the sandbox facts line, and the environment block, whose model line names whatever the gateway's model map serves behind the alias. Example input is rendered from the card or drawn per run: the facts, the brief, the issue, the findings, `AGENTS.md`, the transcript, the map. The bytes are the spans' text, not the wire's raw body, each counted once: a part inside another counts as its own, and the outer part keeps the rest.

| agent | fixed bytes | example bytes | example parts |
|---|---|---|---|
| [coding](coding.md) | 23170 | 4613 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers, the findings, the line on how the session before ended, AGENTS.md |
| [screening](screening.md) | 6172 | 3718 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers |
| [planner](planner.md) | 18047 | 3718 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers |
| [prover](prover.md) | 10464 | 3718 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers |
| [message-responder](message-responder.md) | 29235 | 4442 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers, AGENTS.md, the scripted tool call, the scripted tool result, the speaker, the writer's message |
| [checkin](checkin.md) | 6886 | 511 | the statement, the answer deadline, the parent session's tail |
| [case-checkin](case-checkin.md) | 9158 | 1651 | the statement, the card's life, the calls left and the answer's due time |
| [architect](architect.md) | 6062 | 2213 | the case's material, the calls left and the answer's due time |
| [architect-audit](architect-audit.md) | 4378 | 4825 | the plan's material, the calls left and the answer's due time |
| [model-review](model-review.md) | 5528 | 792 | the review's facts, the task brief, the diff, the concurrency summary, the gates' results |
| [security-audit](security-audit.md) | 2254 | 308 | the audit's facts, the diff, the concurrency summary |
| [gate-supervisor](gate-supervisor.md) | 2846 | 917 | the diagnosis bundle |
| [judgement](judgement.md) | 728 | 215 | the criterion's prompt, the artifact |
| [delta-planner](delta-planner.md) | 2416 | 623 | the delta call's facts, the spec |
| [holdout-proposer](holdout-proposer.md) | 1624 | 384 | the hold-out call's facts, the spec |
| [proof-judgment](proof-judgment.md) | 3224 | 1120 | the judgment's facts |
| [answer-screener](answer-screener.md) | 1217 | 193 | the screening call's facts, the answer between markers |
| [track](track.md) | 778 | 98 | the card's issue |
| [thin-issue](thin-issue.md) | 783 | 98 | the card's issue |
| [asked-question](asked-question.md) | 485 | 56 | the human's text |
| [several-asks](several-asks.md) | 541 | 56 | the human's text |
| [card-editor](card-editor.md) | 7583 | 1648 | the case's facts |
| [field-repair](field-repair.md) | 572 | 199 | the field, its text and its faults |
| [intent-check](intent-check.md) | 869 | 483 | the human's words, the spec now and the change |
| [plan-namer](plan-namer.md) | 420 | 237 | the plan's facts |
| [digest](digest.md) | 22 | 35779 | the file's text |
| [image-look](image-look.md) | 20 | 122 | the image |
| [follow-liveness](follow-liveness.md) | 286 | 12 | the liveness input |
| [project-agent](project-agent.md) | 30450 | 401 | project, human and autonomy, the human's message, the project now, board status |
| [tell-read](tell-read.md) | 11464 | 458 | project, human and autonomy, the project now, board status, the wake's tell |
| [plan-question](plan-question.md) | 13255 | 485 | project, human and autonomy, the project now, board status, the wake's text |
| [case-last-call](case-last-call.md) | 13988 | 274 | project, human and autonomy, the turn's trace, each line cut at 400 bytes, 24 KiB in all, the wake's text |
| [research](research.md) | 3515 | 67 | the agent's question |
| [compact](compact.md) | 518 | 124 | the folded turns |
| [title](title.md) | 178 | 35 | the thread's first message |
| [attachment-digest](attachment-digest.md) | 26 | 99 | the document |
| [read-digest](read-digest.md) | 22 | 86 | the page |
| [vision](vision.md) | 0 | 153 | the agent's ask, the image |

## The agents in one line each

- [coding](coding.md): Writes the card's code in the sandbox and commits it. No other agent in the factory writes code.
- [screening](screening.md): Reads a fresh issue before any code exists and answers clear or suspect as JSON. Only work it understands becomes a card.
- [planner](planner.md): Files a plan in steps: a spec with its stages, the criteria and the cards of the first stage or of a later stage at its turn, or a replan with the cards that come off main. Each step stores the spec's fields, one stage, one criterion or one card a call in a draft that factoryd keeps, and hands the draft in through its own tool; a replan's draft starts as a copy of the plan. The page shows the replan step, the largest.
- [prover](prover.md): Writes on main, before the cards build the feature, one test per extra promise a human kept and per judgement or human criterion, the test that writes its artifact, and names each test's file through the file_proofs tool; the sandbox sends the files. The builder sees a test only after it has run once at the gate. A test criterion's test is the card's that carries it.
- [message-responder](message-responder.md): Answers a writer's message pushed into a running session. The message becomes the loop's next turn.
- [checkin](checkin.md): Reads a session that stopped at a checkpoint short of done and answers one of continue, message, handover, human or replan.
- [case-checkin](case-checkin.md): Judges a case the factory's code could not settle, on the card's facts and the evidence it reads itself, and acts on it or hands it up with a recommendation.
- [model-review](model-review.md): Reads the change's diff with the card's objective and the opened proofs' original code, and answers a verdict with findings.
- [security-audit](security-audit.md): Checks the change against the security checklist. No other agent makes this reading.
- [gate-supervisor](gate-supervisor.md): Reads the verdicts and answers approve or escalate. Nothing merges past this agent unjudged.
- [judgement](judgement.md): Reads the artifact a blind test wrote and answers met or unmet with the criterion's pinned prompt. It never sees the diff.
- [delta-planner](delta-planner.md): Plans the delta work between one review and the next.
- [holdout-proposer](holdout-proposer.md): Proposes the hold-out criteria the finished work is judged by. The session that writes the work does not see them.
- [proof-judgment](proof-judgment.md): Judges, once the prover's tests are stored, whether the plan's cards can make each test pass. A criterion they cannot meet goes back to the planner, a hold-out to the project agent.
- [answer-screener](answer-screener.md): Screens a late answer from the issue's author before it changes the card.
- [track](track.md): Reads a clear issue that its filer filed with no track and decides direct or plan before the first session starts.
- [thin-issue](thin-issue.md): Reads a fault report before the first session starts and says whether it gives anything to reproduce. A thin one's author is asked first.
- [asked-question](asked-question.md): Reads one message of a human and says whether it asks a question. The chat keeps an open question until a reply answers it.
- [several-asks](several-asks.md): Reads the title of an ask to a human and says whether it asks for more than one thing. Such an ask is sent back to its writer.
- [card-editor](card-editor.md): Writes the text of a card that needs a human: a headline, a summary, one sentence for each choice that says what the choice causes, and the detail. It reads the case's facts and the text of each step before it.
- [field-repair](field-repair.md): Writes one refused text of a typed answer again, such as a card's headline past its cap, from that text and its faults alone. One cheap call, asked again while the text does not hold.
- [intent-check](intent-check.md): Reads a plan revision that changes the spec beside the human's own words and says whether the change stays inside what was asked. Any other answer asks the human.
- [plan-namer](plan-namer.md): Names a plan in a few words when its first revision files. One cheap call, asked again while the name does not hold.
- [digest](digest.md): Summarises one file a session names under the session's ask, for its digest tool. One cheap call, and no system prompt.
- [image-look](image-look.md): Looks at one image a session names, a workspace file or an image on the card, and answers the session's ask in words.
- [follow-liveness](follow-liveness.md): Asks the small model for one word after a move rolls out, to prove the model route still answers. No one reads the answer.
- [project-agent](project-agent.md): The always-on chat about the repository, with the project's tools. Its escalations file cards the factory then works.
- [research](research.md): Researches one question for the project agent through the chat's reads and the web, and hands back a report with its sources.
- [compact](compact.md): Summarises a chat thread's older turns when the thread grows long. One cheap call.
- [title](title.md): Names a chat thread from its first message. One cheap call.
- [attachment-digest](attachment-digest.md): Summarises a document the human attached, for the project agent. One cheap call, and no system prompt.
- [read-digest](read-digest.md): Summarises one big read of the chat, a file, a document or a web page, under the project agent's ask. One cheap call, and no system prompt.
- [vision](vision.md): Describes an image a human attached, in words the text-only agents read.

## The one loop

The 5 loop pages are one session shape on the same trunk: the harness system prompt around the repository's AGENTS.md, the brief builders, the offered tools. What every page carries byte for byte, sized from the first loop page's capture:

- the author's answers — 2692 bytes
- the author's standing — 520 bytes
- the brief's closing marker — 19 bytes
- the brief's opening marker — 20 bytes
- the card's brief — 108 bytes
- the issue link — 47 bytes
- the poster heading — 36 bytes
- the repository line — 43 bytes
- the sandbox facts — 391 bytes
- tool glob — 689 bytes
- tool grep — 725 bytes
- tool read — 830 bytes
- what the bounds left out — 141 bytes

What the pages do not share, each carries as its own: the mode's guide, the class's sandbox facts and tool list, the harness preamble's model line and sandbox path.

## The duplication matrix

Blocks several agents carry byte for byte, by content hash:

| block | bytes | carried by |
|---|---|---|
| `020a1fa7181f` | 270 | [checkin](checkin.md) — tool card_step; [case-checkin](case-checkin.md) — tool card_step |
| `02386dcc5de3` | 456 | [project-agent](project-agent.md) — tool grep; [research](research.md) — tool grep |
| `059177b13e23` · `gateway.Server.toolServer` | 2494 | [coding](coding.md) — tool factory-tools_answer_finding; [message-responder](message-responder.md) — tool factory-tools_answer_finding |
| `06f4764a6e6f` · `factoryd.JoinFiles` | 206 | [model-review](model-review.md) — the diff; [security-audit](security-audit.md) — the diff |
| `07f6c5b3d82f` · `opencode 1.19.6` | 421 | [coding](coding.md) — tool uses; [planner](planner.md) — tool uses; [message-responder](message-responder.md) — tool uses |
| `08d9d8e33a87` | 122 | [image-look](image-look.md) — the image; [vision](vision.md) — the image |
| `0cb237df958d` · `(*turn).offered` | 379 | [project-agent](project-agent.md) — tool session; [tell-read](tell-read.md) — tool session; [plan-question](plan-question.md) — tool session |
| `0cd58ce091be` | 440 | [checkin](checkin.md) — tool grep; [case-checkin](case-checkin.md) — tool grep |
| `0f3290d5d0c8` · `(*turn).offered` | 343 | [project-agent](project-agent.md) — tool pr; [tell-read](tell-read.md) — tool pr |
| `1154e2d170a4` · `factoryd.(*gates).TextFact` | 56 | [asked-question](asked-question.md) — the human's text; [several-asks](several-asks.md) — the human's text |
| `1b6554d12714` · `BriefText` | 36 | [coding](coding.md) — the poster heading; [screening](screening.md) — the poster heading; [planner](planner.md) — the poster heading; [prover](prover.md) — the poster heading; [message-responder](message-responder.md) — the poster heading |
| `1d288ea104fd` · `(*turn).offered` | 582 | [project-agent](project-agent.md) — tool session_step; [plan-question](plan-question.md) — tool session_step |
| `223220ca36ce` · `BriefText` | 47 | [coding](coding.md) — the issue link; [screening](screening.md) — the issue link; [planner](planner.md) — the issue link; [prover](prover.md) — the issue link; [message-responder](message-responder.md) — the issue link |
| `22cfe27d79b0` · `opencode 1.19.6` | 568 | [coding](coding.md) — tool write; [prover](prover.md) — tool write; [message-responder](message-responder.md) — tool write |
| `2350e860e6f5` · `opencode 1.19.6` | 725 | [coding](coding.md) — tool grep; [screening](screening.md) — tool grep; [planner](planner.md) — tool grep; [prover](prover.md) — tool grep; [message-responder](message-responder.md) — tool grep |
| `267483e49ea9` · `opencode 1.19.6` | 689 | [coding](coding.md) — tool glob; [screening](screening.md) — tool glob; [planner](planner.md) — tool glob; [prover](prover.md) — tool glob; [message-responder](message-responder.md) — tool glob |
| `2727e60e944f` · `BriefText` | 19 | [coding](coding.md) — the brief's closing marker; [screening](screening.md) — the brief's closing marker; [planner](planner.md) — the brief's closing marker; [prover](prover.md) — the brief's closing marker; [message-responder](message-responder.md) — the brief's closing marker |
| `280892ed6d59` · `BriefText` | 43 | [coding](coding.md) — the repository line; [screening](screening.md) — the repository line; [planner](planner.md) — the repository line; [prover](prover.md) — the repository line; [message-responder](message-responder.md) — the repository line |
| `2830c46d1803` · `SessionFacts.Line` | 167 | [screening](screening.md) — the session's facts; [planner](planner.md) — the session's facts; [prover](prover.md) — the session's facts |
| `2f37c470537c` · `BriefText` | 141 | [coding](coding.md) — what the bounds left out; [screening](screening.md) — what the bounds left out; [planner](planner.md) — what the bounds left out; [prover](prover.md) — what the bounds left out; [message-responder](message-responder.md) — what the bounds left out |
| `2f44786e9c0c` · `prompts.Build` | 6966 | [project-agent](project-agent.md) — the profile's texts; [tell-read](tell-read.md) — the profile's texts; [plan-question](plan-question.md) — the profile's texts; [case-last-call](case-last-call.md) — the profile's texts |
| `30a0924a3360` · `factoryd.ConcurrencyBlock` | 6 | [model-review](model-review.md) — the concurrency summary; [security-audit](security-audit.md) — the concurrency summary |
| `3767e4fa1211` | 250 | [architect](architect.md) — tool read_file; [architect-audit](architect-audit.md) — tool read_file |
| `39354e5d2a21` · `opencode 1.19.6` | 576 | [coding](coding.md) — tool outline; [planner](planner.md) — tool outline; [message-responder](message-responder.md) — tool outline |
| `3985c45ccf89` · `factoryd.Spec` | 116 | [delta-planner](delta-planner.md) — the spec; [holdout-proposer](holdout-proposer.md) — the spec |
| `3f491e957e68` · `opencode 1.19.6` | 845 | [coding](coding.md) — tool todowrite; [message-responder](message-responder.md) — tool todowrite |
| `4338ca5edbc0` · `SessionFacts.Line` | 337 | [coding](coding.md) — the session's facts; [message-responder](message-responder.md) — the session's facts |
| `47564ee05d9c` · `imagesFact` | 56 | [project-agent](project-agent.md) — sandbox images; [tell-read](tell-read.md) — sandbox images; [plan-question](plan-question.md) — sandbox images |
| `4ad701caa7e0` · `gateway.Server.toolServer` | 403 | [coding](coding.md) — tool factory-tools_web_search; [planner](planner.md) — tool factory-tools_web_search; [message-responder](message-responder.md) — tool factory-tools_web_search |
| `4b836f58da4e` | 231 | [checkin](checkin.md) — tool card_facts; [case-checkin](case-checkin.md) — tool card_facts |
| `4dc5d2f4197d` · `factoryd.DueOwnLine` | 47 | [case-checkin](case-checkin.md) — the calls left and the answer's due time; [architect](architect.md) — the calls left and the answer's due time; [architect-audit](architect-audit.md) — the calls left and the answer's due time |
| `4df505a6c248` · `opencode 1.19.6` | 950 | [coding](coding.md) — tool bash; [prover](prover.md) — tool bash; [message-responder](message-responder.md) — tool bash |
| `52cd0edef707` | 299 | [checkin](checkin.md) — tool read_file; [case-checkin](case-checkin.md) — tool read_file |
| `536cbe7745ce` · `gateway.Server.toolServer` | 527 | [coding](coding.md) — tool factory-tools_digest; [planner](planner.md) — tool factory-tools_digest; [message-responder](message-responder.md) — tool factory-tools_digest |
| `53be455be45c` | 242 | [architect](architect.md) — tool decision; [architect-audit](architect-audit.md) — tool decision |
| `56969d7d6adf` | 657 | [architect](architect.md) — tool code_stats; [architect-audit](architect-audit.md) — tool code_stats |
| `5a982e669649` · `BriefText` | 520 | [coding](coding.md) — the author's standing; [screening](screening.md) — the author's standing; [planner](planner.md) — the author's standing; [prover](prover.md) — the author's standing; [message-responder](message-responder.md) — the author's standing |
| `5b79bfa7f1d9` | 682 | [project-agent](project-agent.md) — tool read_doc; [research](research.md) — tool read_doc |
| `68939addd5c1` · `opencode 1.19.6` | 306 | [coding](coding.md) — tool check; [message-responder](message-responder.md) — tool check |
| `6b04d4ae8e17` · `factoryd.IssueInput` | 98 | [track](track.md) — the card's issue; [thin-issue](thin-issue.md) — the card's issue |
| `6b1250abc997` · `(*turn).offered` | 390 | [project-agent](project-agent.md) — tool inbox; [tell-read](tell-read.md) — tool inbox |
| `6d204a50507d` | 354 | [project-agent](project-agent.md) — tool web_scrape; [research](research.md) — tool web_scrape |
| `6edbc64a5dee` · `CardBrief.AgentText` | 108 | [coding](coding.md) — the card's brief; [screening](screening.md) — the card's brief; [planner](planner.md) — the card's brief; [prover](prover.md) — the card's brief; [message-responder](message-responder.md) — the card's brief |
| `6fd400fc6e13` | 220 | [architect](architect.md) — tool list_dir; [architect-audit](architect-audit.md) — tool list_dir |
| `71b872fa8be6` · `opencode 1.19.6` | 919 | [coding](coding.md) — tool edit; [prover](prover.md) — tool edit; [message-responder](message-responder.md) — tool edit |
| `74e3694c2f49` · `agentNow` | 300 | [project-agent](project-agent.md) — the project now; [tell-read](tell-read.md) — the project now; [plan-question](plan-question.md) — the project now |
| `79a8df9e10ad` | 118 | [checkin](checkin.md) — tool gates; [case-checkin](case-checkin.md) — tool gates |
| `7a5c574288f7` | 573 | [project-agent](project-agent.md) — tool file; [research](research.md) — tool file |
| `7d682fa4f789` · `opencode 1.19.6` | 301 | [coding](coding.md) — the harness's environment; [message-responder](message-responder.md) — the harness's environment |
| `7e83e2232757` | 196 | [architect](architect.md) — tool plan; [architect-audit](architect-audit.md) — tool plan |
| `7ed7061cf6be` · `gateway.Server.toolServer` | 625 | [coding](coding.md) — tool factory-tools_ci_log; [message-responder](message-responder.md) — tool factory-tools_ci_log |
| `7f324fa86796` | 2692 | [coding](coding.md) — the author's answers; [screening](screening.md) — the author's answers; [planner](planner.md) — the author's answers; [prover](prover.md) — the author's answers; [message-responder](message-responder.md) — the author's answers |
| `81f32966a04b` · `gateway.Server.toolServer` | 331 | [coding](coding.md) — tool factory-tools_web_scrape; [planner](planner.md) — tool factory-tools_web_scrape; [message-responder](message-responder.md) — tool factory-tools_web_scrape |
| `8404297a8ab8` · `(*turn).offered` | 498 | [project-agent](project-agent.md) — tool session_steps; [plan-question](plan-question.md) — tool session_steps |
| `863c0c439e89` · `gateway.Server.toolServer` | 648 | [coding](coding.md) — tool factory-tools_analyze_image; [screening](screening.md) — tool factory-tools_analyze_image; [planner](planner.md) — tool factory-tools_analyze_image; [message-responder](message-responder.md) — tool factory-tools_analyze_image |
| `8aa9e62524c0` · `gateway.Server.toolServer` | 267 | [screening](screening.md) — tool factory-tools_manual; [prover](prover.md) — tool factory-tools_manual |
| `8d0d09d3761e` · `(*turn).offered` | 380 | [project-agent](project-agent.md) — tool history; [tell-read](tell-read.md) — tool history; [plan-question](plan-question.md) — tool history |
| `91d90613d0ab` · `agentIdentity` | 126 | [project-agent](project-agent.md) — project, human and autonomy; [tell-read](tell-read.md) — project, human and autonomy; [plan-question](plan-question.md) — project, human and autonomy; [case-last-call](case-last-call.md) — project, human and autonomy |
| `9334deccfab1` | 496 | [checkin](checkin.md) — tool cluster_facts; [case-checkin](case-checkin.md) — tool cluster_facts |
| `938696d9124c` · `opencode 1.19.6` | 258 | [planner](planner.md) — the harness's environment; [prover](prover.md) — the harness's environment |
| `940d59455b59` · `gateway.Server.toolServer` | 513 | [coding](coding.md) — tool factory-tools_store_images; [message-responder](message-responder.md) — tool factory-tools_store_images |
| `95745f97ac9f` · `SandboxFacts` | 391 | [coding](coding.md) — the sandbox facts; [screening](screening.md) — the sandbox facts; [planner](planner.md) — the sandbox facts; [prover](prover.md) — the sandbox facts; [message-responder](message-responder.md) — the sandbox facts |
| `95e6fa7ea1cf` · `(*turn).offered` | 355 | [project-agent](project-agent.md) — tool plan; [plan-question](plan-question.md) — tool plan |
| `97c63d025620` · `gateway.Server.toolServer` | 583 | [coding](coding.md) — tool factory-tools_request_close; [message-responder](message-responder.md) — tool factory-tools_request_close |
| `a08fbc9d3fbd` · `BriefText` | 20 | [coding](coding.md) — the brief's opening marker; [screening](screening.md) — the brief's opening marker; [planner](planner.md) — the brief's opening marker; [prover](prover.md) — the brief's opening marker; [message-responder](message-responder.md) — the brief's opening marker |
| `a2eead8de887` | 246 | [checkin](checkin.md) — tool transcript_read; [case-checkin](case-checkin.md) — tool transcript_read |
| `a83befa8f224` · `(*turn).snapshot` | 192 | [project-agent](project-agent.md) — board status; [tell-read](tell-read.md) — board status; [plan-question](plan-question.md) — board status |
| `aa816068db3d` · `prompts.Build` | 4213 | [coding](coding.md) — the profile's texts; [message-responder](message-responder.md) — the profile's texts |
| `b08a8bb42600` · `AGENTS.md` | 245 | [coding](coding.md) — AGENTS.md; [message-responder](message-responder.md) — AGENTS.md |
| `b12c62296c06` · `(*turn).offered` | 441 | [project-agent](project-agent.md) — tool session_search; [plan-question](plan-question.md) — tool session_search |
| `bd8411b368e7` · `gateway.Server.toolServer` | 573 | [coding](coding.md) — tool factory-tools_request_info; [message-responder](message-responder.md) — tool factory-tools_request_info |
| `be15a5182ac0` · `(*turn).offered` | 343 | [project-agent](project-agent.md) — tool card_step; [plan-question](plan-question.md) — tool card_step |
| `c17c7251b1ac` | 280 | [checkin](checkin.md) — tool transcript_search; [case-checkin](case-checkin.md) — tool transcript_search |
| `c71a45397eec` · `gateway.Server.toolServer` | 876 | [coding](coding.md) — tool factory-tools_delegate; [message-responder](message-responder.md) — tool factory-tools_delegate |
| `c76be33b7e2d` · `gateway.Server.toolServer` | 523 | [coding](coding.md) — tool factory-tools_request_tool; [message-responder](message-responder.md) — tool factory-tools_request_tool |
| `c94b39f65d7e` · `(*turn).offered` | 210 | [project-agent](project-agent.md) — tool board_digest; [tell-read](tell-read.md) — tool board_digest |
| `d309f14ed39e` | 617 | [architect](architect.md) — tool inspect; [architect-audit](architect-audit.md) — tool inspect |
| `d587ce35214a` · `(*turn).offered` | 282 | [project-agent](project-agent.md) — tool find_cards; [tell-read](tell-read.md) — tool find_cards |
| `dcc3a724fb08` | 319 | [project-agent](project-agent.md) — tool tree; [research](research.md) — tool tree |
| `dcf7fe72b2ca` · `opencode 1.19.6` | 830 | [coding](coding.md) — tool read; [screening](screening.md) — tool read; [planner](planner.md) — tool read; [prover](prover.md) — tool read; [message-responder](message-responder.md) — tool read |
| `dea8bdfa5db5` · `gateway.Server.toolServer` | 995 | [coding](coding.md) — tool factory-tools_escalate; [prover](prover.md) — tool factory-tools_escalate; [message-responder](message-responder.md) — tool factory-tools_escalate |
| `e2c98d410c58` · `CodingFacts` | 156 | [coding](coding.md) — the guide; [message-responder](message-responder.md) — the guide |
| `e32e47cfb17a` · `ToolsLine` | 77 | [coding](coding.md) — the tools line; [planner](planner.md) — the tools line; [prover](prover.md) — the tools line; [message-responder](message-responder.md) — the tools line |
| `e3dec7e1b527` | 358 | [project-agent](project-agent.md) — tool web_search; [research](research.md) — tool web_search |
| `e8aa08956c3f` · `gateway.Server.toolServer` | 1017 | [coding](coding.md) — tool factory-tools_file_repro; [message-responder](message-responder.md) — tool factory-tools_file_repro |
| `ee015ae00301` · `gateway.Server.toolServer` | 525 | [coding](coding.md) — tool factory-tools_request_cut; [message-responder](message-responder.md) — tool factory-tools_request_cut |
| `f16b15f48877` · `(*turn).offered` | 496 | [project-agent](project-agent.md) — tool costs; [tell-read](tell-read.md) — tool costs |
| `f38fce964f73` | 31 | [project-agent](project-agent.md) — the human's message; [vision](vision.md) — the agent's ask |
| `f3b10df84b59` · `factoryd.CaseTurnLine` | 64 | [plan-question](plan-question.md) — the turn's time; [case-last-call](case-last-call.md) — the turn's time |
| `f411a81ef49c` · `gateway.Server.toolServer` | 495 | [coding](coding.md) — tool factory-tools_manual; [message-responder](message-responder.md) — tool factory-tools_manual |
| `f42639da90ef` · `(*turn).offered` | 311 | [project-agent](project-agent.md) — tool card; [tell-read](tell-read.md) — tool card; [plan-question](plan-question.md) — tool card |
| `fb234dbb5ca7` · `(*turn).offered` | 620 | [project-agent](project-agent.md) — tool read_reply; [tell-read](tell-read.md) — tool read_reply; [plan-question](plan-question.md) — tool read_reply |

## The factory at a glance

```mermaid
graph LR
  signals["signals: issues, telemetry, alerts"]
  subgraph intake["intake"]
    screening["screening"]
    thin-issue["thin-issue"]
    asked-question["asked-question"]
    several-asks["several-asks"]
    track["track"]
    answer-screener["answer-screener"]
  end
  subgraph planning["planning"]
    planner["planner"]
    prover["prover"]
    delta-planner["delta-planner"]
    plan-namer["plan-namer"]
    intent-check["intent-check"]
  end
  subgraph the-session["the session"]
    coding["coding"]
    message-responder["message-responder"]
    checkin["checkin"]
    opencode-title["opencode-title"]
    digest["digest"]
    image-look["image-look"]
  end
  subgraph verification["verification"]
    judgement["judgement"]
    review-behaviours["review-behaviours"]
    model-review["model-review"]
    security-audit["security-audit"]
    holdout-proposer["holdout-proposer"]
    proof-judgment["proof-judgment"]
    gate-supervisor["gate-supervisor"]
  end
  subgraph the-human["the human's page"]
    case-checkin["case-checkin"]
    architect["architect"]
    architect-audit["architect-audit"]
    card-editor["card-editor"]
    human["the human"]
  end
  subgraph console["console"]
    project-agent["project-agent"]
    research["research"]
    attachment-digest["attachment-digest"]
    read-digest["read-digest"]
    title["title"]
    compact["compact"]
    vision["vision"]
    tell-read["tell-read"]
    plan-question["plan-question"]
    case-last-call["case-last-call"]
  end
  deploy["merge and deploy"]
  follow-liveness["follow-liveness"]
  field-repair["field-repair"]
  telemetry["telemetry"]

  signals --> screening --> thin-issue --> track --> planner --> coding
  signals -.-> answer-screener
  planner --> prover
  planner -.-> plan-namer
  planner -.-> intent-check
  holdout-proposer -.-> prover
  prover --> proof-judgment
  proof-judgment -.-> planner
  coding -.-> opencode-title
  coding -.-> digest
  coding -.-> image-look
  message-responder --> coding
  coding --> checkin
  checkin -.-> coding
  checkin -.-> case-checkin
  case-checkin -.->|hands up| card-editor
  model-review --> gate-supervisor
  security-audit --> gate-supervisor
  judgement --> gate-supervisor
  review-behaviours -.-> model-review
  model-review -.-> delta-planner
  delta-planner -.-> coding
  gate-supervisor -->|approve| deploy
  gate-supervisor -->|escalate| card-editor --> human
  card-editor -.-> field-repair
  deploy --> telemetry --> signals
  deploy -.-> follow-liveness
  project-agent -.-> research
  project-agent -.-> attachment-digest
  project-agent -.-> read-digest
  project-agent -.-> tell-read
  project-agent -.-> plan-question
  project-agent -.-> case-last-call
```
