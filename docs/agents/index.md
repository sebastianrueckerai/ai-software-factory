# The agent context map

One page per agent: the first model request verbatim, every part pinned to the builder that wrote it, the offered tools under their server's provenance. This index is computed from the same captures as the pages — sizes, hashes and counts, no verdicts.

## The self-check

- code SHA `0f809b7140e2e06783ed521d125ed549499bde22`; every permalink points there.
- policy `6d8b8ee49012`, the tree the captures read.
- harness `opencode 1.19.6`, the pinned opencode the loop captures drove.
- unlabelled spans: 0 — the tool exits non-zero on any unlabelled byte, so an index that shipped means none.
- 7 whole-request files from 3 cards.
- 30 pages. Regenerate at the code repository's root: `go run ./cmd/agentdoc -out <design repo>/docs/agents -flow <design repo>/docs/card-flow.md -policy <infra repo>/factory -opencode <pinned opencode>`; no LLM runs.

Fixture ids: `agentdoc-fixture` (coding, screening, repo-map, planner, prover, message-responder, checkin, case-checkin, model-review, security-audit, gate-supervisor, judgement, delta-planner, holdout-proposer, answer-screener, sizing, thin-issue, brief-writer, case-brief-writer, plan-namer, digest, image-look, follow-liveness); `t-chat-fixture-2026-11` (project-agent, research, compact, title, attachment-digest, read-digest, vision). Every capture is a fixture task, not live data.

## The inventory

The table counts each agent's first request: every word the model reads before its first answer. `tools` is the number of tools offered, and for the project agent also the rare tools that come on request through tool_schema. `words` is the total. `harness` is opencode's own text, which a direct call has none of. `forms` is the forms of the job. `job` is the two factory chunks, the step's paragraph and the card's facts. `tool text` is the descriptions of the offered tools. Each agent's page shows every part with the code that wrote it.

| agent | model | tools | words | harness | forms | job | tool text |
|---|---|---|---|---|---|---|---|
| [coding](coding.md) | `small` | 21 | 1834 | 715 | 0 | 612 | 507 |
| [screening](screening.md) | `small` | 6 | 717 | 252 | 0 | 333 | 132 |
| [repo-map](repo-map.md) | `small` | 6 | 737 | 353 | 0 | 313 | 71 |
| [planner](planner.md) | `big` | 12 | 1370 | 434 | 0 | 319 | 617 |
| [prover](prover.md) | `big` | 8 | 1012 | 487 | 0 | 421 | 104 |
| [message-responder](message-responder.md) | `small` | 21 | 2928 | 715 | 1044 | 662 | 507 |
| [checkin](checkin.md) | `big` | 10 | 513 | 0 | 0 | 249 | 264 |
| [case-checkin](case-checkin.md) | `big` | 10 | 657 | 0 | 71 | 202 | 384 |
| [model-review](model-review.md) | `big` | 1 | 585 | 0 | 202 | 171 | 212 |
| [security-audit](security-audit.md) | `big` | 1 | 264 | 0 | 0 | 38 | 226 |
| [gate-supervisor](gate-supervisor.md) | `big` | 1 | 339 | 0 | 71 | 148 | 120 |
| [judgement](judgement.md) | `big` | 1 | 83 | 0 | 0 | 60 | 23 |
| [delta-planner](delta-planner.md) | `big` | 1 | 202 | 0 | 0 | 116 | 86 |
| [holdout-proposer](holdout-proposer.md) | `big` | 1 | 173 | 0 | 0 | 125 | 48 |
| [answer-screener](answer-screener.md) | `big` | 1 | 169 | 0 | 0 | 147 | 22 |
| [sizing](sizing.md) | `big` | 1 | 95 | 0 | 0 | 86 | 9 |
| [thin-issue](thin-issue.md) | `big` | 1 | 111 | 0 | 0 | 87 | 24 |
| [brief-writer](brief-writer.md) | `big` | 1 | 215 | 0 | 0 | 128 | 87 |
| [case-brief-writer](case-brief-writer.md) | `big` | 1 | 162 | 0 | 0 | 108 | 54 |
| [plan-namer](plan-namer.md) | `small` | 1 | 38 | 0 | 0 | 13 | 25 |
| [digest](digest.md) | `small` | 0 | 0 | 0 | 0 | 0 | 0 |
| [image-look](image-look.md) | `vision` | 0 | 0 | 0 | 0 | 0 | 0 |
| [follow-liveness](follow-liveness.md) | `small` | 1 | 16 | 0 | 0 | 6 | 10 |
| [project-agent](project-agent.md) | `premium` | 45 + 23 on request | 2958 | 0 | 1044 | 204 | 1710 |
| [research](research.md) | `big` | 6 | 328 | 0 | 0 | 139 | 189 |
| [compact](compact.md) | `small` | 0 | 90 | 0 | 0 | 90 | 0 |
| [title](title.md) | `small` | 0 | 33 | 0 | 0 | 33 | 0 |
| [attachment-digest](attachment-digest.md) | `small` | 0 | 0 | 0 | 0 | 0 | 0 |
| [read-digest](read-digest.md) | `small` | 0 | 0 | 0 | 0 | 0 | 0 |
| [vision](vision.md) | `vision` | 0 | 0 | 0 | 0 | 0 | 0 |

## Fixed text and example input

Fixed text is the same bytes in every run under one code SHA, policy and harness: the forms, the chunks, the paragraphs, the tool texts, the sandbox facts line, and the environment block, whose model line names whatever the gateway's model map serves behind the alias. Example input is rendered from the card or drawn per run: the facts, the brief, the issue, the findings, `AGENTS.md`, the transcript, the map. The bytes are the spans' text, not the wire's raw body, each counted once: a part inside another counts as its own, and the outer part keeps the rest.

| agent | fixed bytes | example bytes | example parts |
|---|---|---|---|
| [coding](coding.md) | 16613 | 4603 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers, the findings, the line on how the session before ended, AGENTS.md |
| [screening](screening.md) | 6029 | 3718 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers |
| [repo-map](repo-map.md) | 6011 | 4134 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers, the repository map, AGENTS.md |
| [planner](planner.md) | 13872 | 3718 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers |
| [prover](prover.md) | 9031 | 3718 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers |
| [message-responder](message-responder.md) | 22674 | 4396 | what the bounds left out, the repository line, the session's facts, the author's standing, the card's brief, the issue link, the author's answers, AGENTS.md, the scripted tool call, the scripted tool result, the speaker, the writer's message |
| [checkin](checkin.md) | 4964 | 734 | the statement, the answer deadline, the parent session's tail |
| [case-checkin](case-checkin.md) | 6410 | 1631 | the statement, the card's life, the calls left and the answer's due time |
| [model-review](model-review.md) | 4687 | 792 | the review's facts, the task brief, the diff, the concurrency summary, the gates' results |
| [security-audit](security-audit.md) | 2254 | 308 | the audit's facts, the diff, the concurrency summary |
| [gate-supervisor](gate-supervisor.md) | 2351 | 428 | the diagnosis bundle |
| [judgement](judgement.md) | 696 | 192 | the criterion's prompt, the artifact |
| [delta-planner](delta-planner.md) | 2178 | 606 | the delta call's facts, the spec |
| [holdout-proposer](holdout-proposer.md) | 1504 | 310 | the hold-out call's facts, the spec |
| [answer-screener](answer-screener.md) | 1217 | 193 | the screening call's facts, the answer between markers |
| [sizing](sizing.md) | 732 | 98 | the card's issue |
| [thin-issue](thin-issue.md) | 783 | 98 | the card's issue |
| [brief-writer](brief-writer.md) | 1473 | 810 | the request's facts, the card's life |
| [case-brief-writer](case-brief-writer.md) | 1155 | 898 | the case's facts, the card's life |
| [plan-namer](plan-namer.md) | 420 | 237 | the plan's facts |
| [digest](digest.md) | 22 | 168 | the file's text |
| [image-look](image-look.md) | 20 | 122 | the image |
| [follow-liveness](follow-liveness.md) | 286 | 12 | the liveness input |
| [project-agent](project-agent.md) | 28880 | 393 | project, human and autonomy, the project now, board status, the human's message |
| [research](research.md) | 3496 | 67 | the agent's question |
| [compact](compact.md) | 518 | 124 | the folded turns |
| [title](title.md) | 178 | 35 | the thread's first message |
| [attachment-digest](attachment-digest.md) | 26 | 99 | the document |
| [read-digest](read-digest.md) | 22 | 86 | the page |
| [vision](vision.md) | 0 | 153 | the agent's ask, the image |

## The agents in one line each

- [coding](coding.md): Writes the card's code in the sandbox and commits it. No other agent in the factory writes code.
- [screening](screening.md): Reads a fresh issue before any code exists and answers clear or suspect as JSON. Only work it understands becomes a card.
- [repo-map](repo-map.md): Reads the repository once per commit on the small alias and files a map of its directories, conventions and check command through the file_map tool. The planner reads that map instead of the repository.
- [planner](planner.md): Files a plan in steps, each through its own tool: a spec, the criteria and the cards of a first plan, the cards of a later round, or a replan with the cards that come off main. The page shows the replan step, the largest.
- [prover](prover.md): Writes one test per criterion on main before the cards build the feature, and files them through the file_proofs tool. The builder sees a test only after it has run once at the gate.
- [message-responder](message-responder.md): Answers a writer's message pushed into a running session. The message becomes the loop's next turn.
- [checkin](checkin.md): Reads a session that stopped at a checkpoint short of done and answers one of continue, message, handover, human or replan.
- [case-checkin](case-checkin.md): Judges a case the factory's code could not settle, on the card's facts and the evidence it reads itself, and acts on it or hands it up with a recommendation.
- [model-review](model-review.md): Reads the change's diff with the card's objective and the opened proofs' original code, and answers a verdict with findings.
- [security-audit](security-audit.md): Checks the change against the security checklist. No other agent makes this reading.
- [gate-supervisor](gate-supervisor.md): Reads the verdicts and answers approve or escalate. Nothing merges past this agent unjudged.
- [judgement](judgement.md): Reads the artifact a blind test wrote and answers met or unmet with the criterion's pinned prompt. It never sees the diff.
- [delta-planner](delta-planner.md): Plans the delta work between one review and the next.
- [holdout-proposer](holdout-proposer.md): Proposes the hold-out criteria the finished work is judged by. The session that writes the work does not see them.
- [answer-screener](answer-screener.md): Screens a late answer from the issue's author before it changes the card.
- [sizing](sizing.md): Reads a clear issue and sizes the card small, medium or large before the first session starts.
- [thin-issue](thin-issue.md): Reads a fault report before the first session starts and says whether it gives anything to reproduce. A thin one's author is asked first.
- [brief-writer](brief-writer.md): Writes the brief of a resource request or a plan approval, the requests no case carries.
- [case-brief-writer](case-brief-writer.md): Reads a Needs-you case from its record and writes the background and the grounds of the recommendation for a human who opens it cold.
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

The 6 loop pages are one session shape on the same trunk: the harness system prompt around the repository's AGENTS.md, the brief builders, the offered tools. What every page carries byte for byte, sized from the first loop page's capture:

- the author's answers — 2692 bytes
- the author's standing — 520 bytes
- the brief's closing marker — 19 bytes
- the brief's opening marker — 20 bytes
- the card's brief — 108 bytes
- the issue link — 47 bytes
- the poster heading — 36 bytes
- the repository line — 43 bytes
- the sandbox facts — 391 bytes
- tool factory-tools_manual — 228 bytes
- tool glob — 689 bytes
- tool grep — 725 bytes
- tool read — 830 bytes
- what the bounds left out — 141 bytes

What the pages do not share, each carries as its own: the mode's guide, the class's sandbox facts and tool list, the harness preamble's model line and sandbox path.

## The duplication matrix

Blocks several agents carry byte for byte, by content hash:

| block | bytes | carried by |
|---|---|---|
| `02386dcc5de3` | 456 | [project-agent](project-agent.md) — tool grep; [research](research.md) — tool grep |
| `06f4764a6e6f` · `factoryd.joinFiles` | 206 | [model-review](model-review.md) — the diff; [security-audit](security-audit.md) — the diff |
| `07f6c5b3d82f` · `opencode 1.19.6` | 421 | [coding](coding.md) — tool uses; [planner](planner.md) — tool uses; [message-responder](message-responder.md) — tool uses |
| `08d9d8e33a87` | 122 | [image-look](image-look.md) — the image; [vision](vision.md) — the image |
| `0cd58ce091be` | 440 | [checkin](checkin.md) — tool grep; [case-checkin](case-checkin.md) — tool grep |
| `1b6554d12714` · `briefText` | 36 | [coding](coding.md) — the poster heading; [screening](screening.md) — the poster heading; [repo-map](repo-map.md) — the poster heading; [planner](planner.md) — the poster heading; [prover](prover.md) — the poster heading; [message-responder](message-responder.md) — the poster heading |
| `223220ca36ce` · `briefText` | 47 | [coding](coding.md) — the issue link; [screening](screening.md) — the issue link; [repo-map](repo-map.md) — the issue link; [planner](planner.md) — the issue link; [prover](prover.md) — the issue link; [message-responder](message-responder.md) — the issue link |
| `22cfe27d79b0` · `opencode 1.19.6` | 568 | [coding](coding.md) — tool write; [prover](prover.md) — tool write; [message-responder](message-responder.md) — tool write |
| `2350e860e6f5` · `opencode 1.19.6` | 725 | [coding](coding.md) — tool grep; [screening](screening.md) — tool grep; [repo-map](repo-map.md) — tool grep; [planner](planner.md) — tool grep; [prover](prover.md) — tool grep; [message-responder](message-responder.md) — tool grep |
| `267483e49ea9` · `opencode 1.19.6` | 689 | [coding](coding.md) — tool glob; [screening](screening.md) — tool glob; [repo-map](repo-map.md) — tool glob; [planner](planner.md) — tool glob; [prover](prover.md) — tool glob; [message-responder](message-responder.md) — tool glob |
| `2727e60e944f` · `briefText` | 19 | [coding](coding.md) — the brief's closing marker; [screening](screening.md) — the brief's closing marker; [repo-map](repo-map.md) — the brief's closing marker; [planner](planner.md) — the brief's closing marker; [prover](prover.md) — the brief's closing marker; [message-responder](message-responder.md) — the brief's closing marker |
| `280892ed6d59` · `briefText` | 43 | [coding](coding.md) — the repository line; [screening](screening.md) — the repository line; [repo-map](repo-map.md) — the repository line; [planner](planner.md) — the repository line; [prover](prover.md) — the repository line; [message-responder](message-responder.md) — the repository line |
| `2830c46d1803` · `SessionFacts.Line` | 167 | [screening](screening.md) — the session's facts; [repo-map](repo-map.md) — the session's facts; [planner](planner.md) — the session's facts; [prover](prover.md) — the session's facts |
| `2f37c470537c` · `briefText` | 141 | [coding](coding.md) — what the bounds left out; [screening](screening.md) — what the bounds left out; [repo-map](repo-map.md) — what the bounds left out; [planner](planner.md) — what the bounds left out; [prover](prover.md) — what the bounds left out; [message-responder](message-responder.md) — what the bounds left out |
| `30a0924a3360` · `factoryd.concurrencyBlock` | 6 | [model-review](model-review.md) — the concurrency summary; [security-audit](security-audit.md) — the concurrency summary |
| `3671810eef7d` · `prompts.Build` | 2777 | [coding](coding.md) — the profile's texts; [message-responder](message-responder.md) — the profile's texts |
| `39354e5d2a21` · `opencode 1.19.6` | 576 | [coding](coding.md) — tool outline; [repo-map](repo-map.md) — tool outline; [planner](planner.md) — tool outline; [message-responder](message-responder.md) — tool outline |
| `3c395791f026` | 279 | [checkin](checkin.md) — tool card_step; [case-checkin](case-checkin.md) — tool card_step |
| `3d2434857657` · `factoryd.Spec` | 84 | [delta-planner](delta-planner.md) — the spec; [holdout-proposer](holdout-proposer.md) — the spec |
| `3f491e957e68` · `opencode 1.19.6` | 845 | [coding](coding.md) — tool todowrite; [message-responder](message-responder.md) — tool todowrite |
| `4ad701caa7e0` · `gateway.Server.toolServer` | 403 | [coding](coding.md) — tool factory-tools_web_search; [planner](planner.md) — tool factory-tools_web_search; [message-responder](message-responder.md) — tool factory-tools_web_search |
| `4df505a6c248` · `opencode 1.19.6` | 950 | [coding](coding.md) — tool bash; [planner](planner.md) — tool bash; [prover](prover.md) — tool bash; [message-responder](message-responder.md) — tool bash |
| `4edbbef80043` · `gateway.Server.toolServer` | 917 | [coding](coding.md) — tool factory-tools_escalate; [message-responder](message-responder.md) — tool factory-tools_escalate |
| `52cd0edef707` | 299 | [checkin](checkin.md) — tool read_file; [case-checkin](case-checkin.md) — tool read_file |
| `536cbe7745ce` · `gateway.Server.toolServer` | 527 | [coding](coding.md) — tool factory-tools_digest; [planner](planner.md) — tool factory-tools_digest; [message-responder](message-responder.md) — tool factory-tools_digest |
| `53fe1caab8ce` · `gateway.Server.toolServer` | 228 | [coding](coding.md) — tool factory-tools_manual; [screening](screening.md) — tool factory-tools_manual; [repo-map](repo-map.md) — tool factory-tools_manual; [planner](planner.md) — tool factory-tools_manual; [prover](prover.md) — tool factory-tools_manual; [message-responder](message-responder.md) — tool factory-tools_manual |
| `5a982e669649` · `briefText` | 520 | [coding](coding.md) — the author's standing; [screening](screening.md) — the author's standing; [repo-map](repo-map.md) — the author's standing; [planner](planner.md) — the author's standing; [prover](prover.md) — the author's standing; [message-responder](message-responder.md) — the author's standing |
| `5b79bfa7f1d9` | 682 | [project-agent](project-agent.md) — tool read_doc; [research](research.md) — tool read_doc |
| `6635423d8d8b` · `factoryd.CardDigest.Render` | 253 | [brief-writer](brief-writer.md) — the card's life; [case-brief-writer](case-brief-writer.md) — the card's life |
| `66afb2706c0e` · `gateway.Server.toolServer` | 535 | [coding](coding.md) — tool factory-tools_guide; [message-responder](message-responder.md) — tool factory-tools_guide |
| `6aca1a80015a` | 287 | [checkin](checkin.md) — tool transcript_search; [case-checkin](case-checkin.md) — tool transcript_search |
| `6b04d4ae8e17` · `factoryd.issueInput` | 98 | [sizing](sizing.md) — the card's issue; [thin-issue](thin-issue.md) — the card's issue |
| `6edbc64a5dee` · `CardBrief.AgentText` | 108 | [coding](coding.md) — the card's brief; [screening](screening.md) — the card's brief; [repo-map](repo-map.md) — the card's brief; [planner](planner.md) — the card's brief; [prover](prover.md) — the card's brief; [message-responder](message-responder.md) — the card's brief |
| `716793e2334b` | 332 | [project-agent](project-agent.md) — tool web_scrape; [research](research.md) — tool web_scrape |
| `71b872fa8be6` · `opencode 1.19.6` | 919 | [coding](coding.md) — tool edit; [prover](prover.md) — tool edit; [message-responder](message-responder.md) — tool edit |
| `773c86efbaf6` · `gateway.Server.toolServer` | 506 | [coding](coding.md) — tool factory-tools_request_cut; [message-responder](message-responder.md) — tool factory-tools_request_cut |
| `7a5c574288f7` | 573 | [project-agent](project-agent.md) — tool file; [research](research.md) — tool file |
| `7d682fa4f789` · `opencode 1.19.6` | 301 | [coding](coding.md) — the harness's environment; [repo-map](repo-map.md) — the harness's environment; [message-responder](message-responder.md) — the harness's environment |
| `7f324fa86796` | 2692 | [coding](coding.md) — the author's answers; [screening](screening.md) — the author's answers; [repo-map](repo-map.md) — the author's answers; [planner](planner.md) — the author's answers; [prover](prover.md) — the author's answers; [message-responder](message-responder.md) — the author's answers |
| `81f32966a04b` · `gateway.Server.toolServer` | 331 | [coding](coding.md) — tool factory-tools_web_scrape; [planner](planner.md) — tool factory-tools_web_scrape; [message-responder](message-responder.md) — tool factory-tools_web_scrape |
| `863c0c439e89` · `gateway.Server.toolServer` | 648 | [coding](coding.md) — tool factory-tools_analyze_image; [screening](screening.md) — tool factory-tools_analyze_image; [planner](planner.md) — tool factory-tools_analyze_image; [message-responder](message-responder.md) — tool factory-tools_analyze_image |
| `9334deccfab1` | 496 | [checkin](checkin.md) — tool cluster_facts; [case-checkin](case-checkin.md) — tool cluster_facts |
| `938696d9124c` · `opencode 1.19.6` | 258 | [planner](planner.md) — the harness's environment; [prover](prover.md) — the harness's environment |
| `95745f97ac9f` · `SandboxFacts` | 391 | [coding](coding.md) — the sandbox facts; [screening](screening.md) — the sandbox facts; [repo-map](repo-map.md) — the sandbox facts; [planner](planner.md) — the sandbox facts; [prover](prover.md) — the sandbox facts; [message-responder](message-responder.md) — the sandbox facts |
| `98db1bf83ef3` · `gateway.Server.toolServer` | 849 | [coding](coding.md) — tool factory-tools_delegate; [message-responder](message-responder.md) — tool factory-tools_delegate |
| `9fcdccac54c7` · `opencode 1.19.6` | 304 | [coding](coding.md) — tool check; [message-responder](message-responder.md) — tool check |
| `a08fbc9d3fbd` · `briefText` | 20 | [coding](coding.md) — the brief's opening marker; [screening](screening.md) — the brief's opening marker; [repo-map](repo-map.md) — the brief's opening marker; [planner](planner.md) — the brief's opening marker; [prover](prover.md) — the brief's opening marker; [message-responder](message-responder.md) — the brief's opening marker |
| `a709ea32df7f` | 229 | [checkin](checkin.md) — tool card_facts; [case-checkin](case-checkin.md) — tool card_facts |
| `b08a8bb42600` · `AGENTS.md` | 245 | [coding](coding.md) — AGENTS.md; [repo-map](repo-map.md) — AGENTS.md; [message-responder](message-responder.md) — AGENTS.md |
| `b31ce88d7131` · `SessionFacts.Line` | 291 | [coding](coding.md) — the session's facts; [message-responder](message-responder.md) — the session's facts |
| `b4c61a4e5ada` | 253 | [checkin](checkin.md) — tool transcript_read; [case-checkin](case-checkin.md) — tool transcript_read |
| `b68a8df3abc0` · `gateway.Server.toolServer` | 581 | [coding](coding.md) — tool factory-tools_request_info; [message-responder](message-responder.md) — tool factory-tools_request_info |
| `c236c411f2b2` · `gateway.Server.toolServer` | 484 | [coding](coding.md) — tool factory-tools_request_tool; [message-responder](message-responder.md) — tool factory-tools_request_tool |
| `cb943688b5d4` · `toolsLine` | 76 | [screening](screening.md) — the tools line; [repo-map](repo-map.md) — the tools line |
| `dcc3a724fb08` | 319 | [project-agent](project-agent.md) — tool tree; [research](research.md) — tool tree |
| `dcf7fe72b2ca` · `opencode 1.19.6` | 830 | [coding](coding.md) — tool read; [screening](screening.md) — tool read; [repo-map](repo-map.md) — tool read; [planner](planner.md) — tool read; [prover](prover.md) — tool read; [message-responder](message-responder.md) — tool read |
| `e04299b358fb` | 132 | [checkin](checkin.md) — tool gates; [case-checkin](case-checkin.md) — tool gates |
| `e2c98d410c58` · `codingFacts` | 156 | [coding](coding.md) — the guide; [message-responder](message-responder.md) — the guide |
| `e32e47cfb17a` · `toolsLine` | 77 | [coding](coding.md) — the tools line; [planner](planner.md) — the tools line; [prover](prover.md) — the tools line; [message-responder](message-responder.md) — the tools line |
| `e3dec7e1b527` | 358 | [project-agent](project-agent.md) — tool web_search; [research](research.md) — tool web_search |
| `f38fce964f73` | 31 | [project-agent](project-agent.md) — the human's message; [vision](vision.md) — the agent's ask |

## The factory at a glance

```mermaid
graph LR
  signals["signals: issues, telemetry, alerts"]
  subgraph intake["intake"]
    screening["screening"]
    thin-issue["thin-issue"]
    sizing["sizing"]
    answer-screener["answer-screener"]
  end
  subgraph planning["planning"]
    repo-map["repo-map"]
    planner["planner"]
    prover["prover"]
    delta-planner["delta-planner"]
    plan-namer["plan-namer"]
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
    gate-supervisor["gate-supervisor"]
  end
  subgraph the-human["the human's page"]
    brief-writer["brief-writer"]
    case-checkin["case-checkin"]
    case-brief-writer["case-brief-writer"]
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
  end
  deploy["merge and deploy"]
  follow-liveness["follow-liveness"]
  telemetry["telemetry"]

  signals --> screening --> thin-issue --> sizing --> repo-map --> planner --> coding
  signals -.-> answer-screener
  planner --> prover
  planner -.-> plan-namer
  holdout-proposer -.-> prover
  coding -.-> opencode-title
  coding -.-> digest
  coding -.-> image-look
  message-responder --> coding
  coding --> checkin
  checkin -.-> coding
  checkin -.-> case-checkin
  case-checkin -.->|hands up| case-brief-writer
  model-review --> gate-supervisor
  security-audit --> gate-supervisor
  judgement --> gate-supervisor
  review-behaviours -.-> model-review
  model-review -.-> delta-planner
  delta-planner -.-> coding
  gate-supervisor -->|approve| deploy
  gate-supervisor -->|escalate| case-brief-writer --> human
  brief-writer --> human
  deploy --> telemetry --> signals
  deploy -.-> follow-liveness
  project-agent -.-> research
  project-agent -.-> attachment-digest
  project-agent -.-> read-digest
```
