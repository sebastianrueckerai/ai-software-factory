# Proposal: sizing shortcuts, session transparency and code reads

2026-12-09. Case: card #2621, task t-98f83187e99d. Times are UTC.

> Corrected on 2026-12-09 after the transcripts were read: see [analysis-card-2621-2026-12-09.md](analysis-card-2621-2026-12-09.md). The files read are known, the peak prompt was 148,000 tokens, and the filing failures were length refusals.

## Summary

Card #2621 spent 45 minutes in planning with no coding session. Three causes, by cost:

1. Sizing overruled the chat's `track: direct` and sent a bug fix through four planner sessions.
2. The criteria session's three filings failed before they reached factoryd. The time limit then ended the session. 15 minutes and 0.89 EUR produced nothing.
3. Each planner session read the same files again through `bash`. None called `outline` or `uses`.

Reading took about a fifth of the planner's time. Long reasoning calls and failed filings took the rest. I advise against one shared planner session, and against a research subagent for sessions now.

## 1. Sizing workflow and shortcuts

### Today (verified in code and data)

- A card is sized on its first attempt when it has no pull request, its process has a plan track and its source is the webhook or the API ([workflow.go:1913-1919](../ai-software-factory-code/internal/factoryd/workflow.go#L1913-L1919), [sizing.go:22](../ai-software-factory-code/internal/factoryd/sizing.go#L22)). An alert's card is not sized, so #2603 ran direct.
- The sizing reads only the issue text and has no tools ([sizing.yaml:9-12](../ai-software-factory-code/internal/prompts/profiles/sizing.yaml#L9-L12), [sizing.go:136](../ai-software-factory-code/internal/factoryd/sizing.go#L136)). The label model answers first. Under its bound, the class's chat model answers ([label.go:95-111](../ai-software-factory-code/internal/factoryd/label.go#L95-L111)).
- Every size but small goes to the planner ([sizing.go:152](../ai-software-factory-code/internal/factoryd/sizing.go#L152)). Small ends at 300 changed lines and medium at 600 ([plan.go:1577-1581](../ai-software-factory-code/internal/factoryd/plan.go#L1577-L1581), [policy.yaml:446](../ai-software-factory-infra/factory/policy.yaml#L446)).
- A writer's filed medium or large skips the sizing call. A filed small is sized again ([sizing.go:127-128](../ai-software-factory-code/internal/factoryd/sizing.go#L127-L128)).
- `process: spec` gives the plan track `integration: true` ([spec.yaml:7-11](../ai-software-factory-infra/factory/processes/spec.yaml#L7-L11)). The first plan then runs repo-map, spec, criteria and cards as four sessions ([planparts.go:52-72](../ai-software-factory-code/internal/factoryd/planparts.go#L52-L72)).
- `new_card` takes an optional `size` and a `track` ([chat_tools.go:1928-1930](../ai-software-factory-code/internal/console/chat_tools.go#L1928-L1930)).

For #2621 the chat sent `track: direct` and no size. The big model read 982 tokens, took 28.7 s and answered medium. #2601 came with `size: small` and stayed direct.

### Recommendation: one decision point for a card's size

1. **Whoever files the card decides its size.** `size` is required in `new_card` and `file_card`, because the project agent has read the code. An issue a human types without a size is sized by the sizing step, the only other place.
2. **Nothing sizes a filed card again.** [sizing.go:127](../ai-software-factory-code/internal/factoryd/sizing.go#L127) today sizes a filed small again. That second decision goes. Small and medium keep the filed track, and large goes to the planner.
3. **The one correction is a measurement.** The size trip ([supervise.go:311-318](../ai-software-factory-code/internal/factoryd/supervise.go#L311-L318)) fires once when the diff passes the changed-line bound of the card's size. The check-in then decides whether the card goes on or is replanned. It is not a second opinion on the size: it acts only on evidence that the work is bigger. No other check of the filer's size is added.

One decision is yours: a medium card on the direct track runs one session up to 600 lines and gets no blind proofs.

## 2. Transparency while a session runs

### Today (verified)

- The adapter forwards tool, step and text parts and no reasoning part ([opencode.go:514-528](../ai-software-factory-code/internal/factoryd/opencode.go#L514-L528)). The parser keeps the text and only the count of reasoning tokens ([opencode.go:1187-1192](../ai-software-factory-code/internal/factoryd/opencode.go#L1187-L1192), [opencode.go:1440-1446](../ai-software-factory-code/internal/factoryd/opencode.go#L1440-L1446)).
- The transcript holds each tool call with its arguments, cut at 512 bytes per string, and each command with the last 4 KiB of its output ([opencode.go:1267-1279](../ai-software-factory-code/internal/factoryd/opencode.go#L1267-L1279), [opencode.go:1319-1326](../ai-software-factory-code/internal/factoryd/opencode.go#L1319-L1326), [opencode.go:1370-1371](../ai-software-factory-code/internal/factoryd/opencode.go#L1370-L1371)).
- The session tab shows only model-call text, live through `session_said` ([board.go:3684-3712](../ai-software-factory-code/internal/console/board.go#L3684-L3712), [runner.go:1430](../ai-software-factory-code/internal/factoryd/runner.go#L1430), [console.js:396-410](../ai-software-factory-code/internal/console/static/console.js#L396-L410)).
- The chat reads the same transcript with `session`, `session_steps`, `session_step` and `session_search` ([chat_tools.go:1838-1854](../ai-software-factory-code/internal/console/chat_tools.go#L1838-L1854)). One reader, `eachStep`, parses it ([chat_sessions.go:207-225](../ai-software-factory-code/internal/console/chat_sessions.go#L207-L225)).
- The bucket deletes a transcript 180 days after its last write ([sessions-bucket.yaml:1-6](../ai-software-factory-infra/k8s/platform/cronjobs/sessions-bucket.yaml#L1-L6)).

### Proposal

1. Record reasoning. Forward reasoning parts and write them as `reasoning` on the `model_call` event, at most 64 KiB per call. The spec session wrote 28,248 reasoning tokens, about 110 KB (estimate, four bytes per token). Keep the 180 days.
2. Record a read's size. A `read` event has its path and range and no byte count.
3. Show steps on the session tab, read through `eachStep`. A tool call is the chat's folded row ([chat.js:169-176](../ai-software-factory-code/internal/console/static/chat.js#L169-L176)): name, duration, first result line. A reasoning block is a folded row: "thought 231 s, 9,058 tokens". The newest five steps are open. Older steps sit in one fold, loaded in pages of 100. An opened row loads the full step through the reader behind `session_step`.
4. Add a "now" line, written by code from tool starts and step starts on the bus: "thinking for 3 min 51 s, 116k tokens in context" or "running read: internal/console/chat.go".
5. Stream reasoning on the bus only, as the chat's `think` does ([chat.go:1344-1346](../ai-software-factory-code/internal/console/chat.go#L1344-L1346)).
6. Show the path above the log: "step 2 of 4: spec". The steps are known ([planparts.go:52-62](../ai-software-factory-code/internal/factoryd/planparts.go#L52-L62)).

Not verified: that opencode's event stream carries reasoning parts for this provider. Check one raw event before building.

## 3. Excessive code reads

### Sources

The numbers come from the gateway's audit table, LiteLLM's spend logs, the worker's trace spans in SigNoz ([telemetry.go:105-135](../ai-software-factory-code/cmd/agent-worker/telemetry.go#L105-L135)), `sessions.findings` and the chat's stored tool calls. I did not read the transcripts: the local S3 key gets 403 on the sessions bucket, and I did not take the cluster's key. The files the spec session read are therefore unknown.

### Measurements

Both planner sessions spent about 88% of their model time in eight long calls, not in reads.

| Session | Model calls | Peak prompt tokens | bash calls | read calls | outline calls | bash output KB | Reasoning tokens | Model s | Model s in calls of 20 s or more | Cost EUR | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| repo-map s-ee4b2b11fbac | 7 | 16,189 | 0 | 12 | 0 | 0 | 1,073 | 24 | 0 | 0.01 | map filed |
| spec s-ec2d5cadb11d | 23 | 148,933 | 17 | 17 | 0 | 97 | 28,248 | 882 | 784 | 0.86 | filed at the third try |
| criteria s-88ad9cffc61b | 23 | 123,166 | 17 | 13 | 0 | 112 | 23,132 | 854 | 752 | 0.89 | nothing filed |

- The peak context was 149k tokens, not 250k. The 231 s and 250 s are call durations.
- The spec session read for 3 min 4 s: 16 calls took the prompt from 4,491 to 112,383 tokens. It then reasoned and wrote for 12 minutes. Single calls wrote 9,058, 10,215 and 13,790 reasoning tokens at about 40 tokens per second.
- The same files were read three times. The chat made 40 `file` and 22 `grep` calls before it filed, six slices each of `internal/console/chat.go`, `static/chat.js` and `console.css`. The criteria session's 16 recorded commands run `wc`, `rg` and `sed` on the same files.
- The profile offers `outline` and `uses` ([planner-spec.yaml:10](../ai-software-factory-code/internal/prompts/profiles/planner-spec.yaml#L10)). No planner session called them, and none called `digest`. They ran `rg -A 30 | head -200` and `sed -n 1,260p` in `bash`.
- Five of the six planner filings failed in about 30 ms each and left no audit row. The gateway audits every answer that reaches factoryd ([tools.go:1682-1691](../ai-software-factory-code/internal/gateway/tools.go#L1682-L1691)), so I infer that the tool's input schema refused them first ([tools.go:1649-1658](../ai-software-factory-code/internal/gateway/tools.go#L1649-L1658)). Each failure cost a full rewrite: 31 s for the spec, 49 to 66 s for the criteria. The criteria session was on its fourth attempt when the trip `wall_clock` ended it. I infer the planner's `agent_time: 30m` ([policy.yaml:273](../ai-software-factory-infra/factory/policy.yaml#L273)). The plan draft kept nothing of it.

### Proposal

1. Take the display caps out of the filing (section 5, item 2). The refusal criteria 1 got was `promise ... contains 90 Unicode code points, more than 80`, and the model resent the same draft twice.
2. Remove `bash` from the planner profiles. The planner writes nothing. Its reads then go through `outline`, `uses`, `grep` and `read`, which return excerpts and take structured arguments.
3. Pass the read set on (section 4).
4. Keep one session per step. A shared session would carry about 270k tokens into the cards step and send them again on every call.
5. Add no research subagent yet. The chat's `research` loop drives the chat's reads, not a sandbox checkout ([research.go:21-44](../ai-software-factory-code/internal/console/research.go#L21-L44)), so sessions would need a second implementation. Sessions have `digest` on the small model ([policy.go:1348](../ai-software-factory-code/internal/policy/policy.go#L1348)) and did not call it.

## 4. Context passed between steps

Code derives what a step read. The model writes only what it concluded.

1. Chat to card. When `new_card` files, code collects the thread's `file` calls from the stored tool calls (path, from, to), merges ranges that overlap and writes them into the card as "Code the filer read". For #2621 that is 16 files.
2. Step to step. When a session ends, factoryd derives its read set from the transcript's `read`, `outline` and `grep` events: path, range and times read. Without `bash`, every read has that form.
3. Conclusions. The filed part is the conclusion, and `earlierParts` already passes it ([planparts.go:433-451](../ai-software-factory-code/internal/factoryd/planparts.go#L433-L451)). Add one bounded field to the spec part: `sites`, at most 12 entries of path, range and one line on what changes there.
4. The next context. `planGuide` ([plan.go:3066](../ai-software-factory-code/internal/factoryd/plan.go#L3066)) gets a block "Code already read": one line per range, most read first, at most 30 lines, no file content. The step fetches depth with `read`.
5. A restart. A session that the time limit ends resumes today from a list of its commands ([supervise.go:596-602](../ai-software-factory-code/internal/factoryd/supervise.go#L596-L602)). It then resumes from its read set and its last refused draft.

## 5. Order of work

1. One decision point for size: the filer decides, nothing sizes a filed card again. Files: [chat_tools.go](../ai-software-factory-code/internal/console/chat_tools.go), [sizing.go](../ai-software-factory-code/internal/factoryd/sizing.go). Measure: no `sizing` audit row for a chat-filed card, and the count of size trips that end in a replan.
2. Display limits leave the model's input. The 80- and 100-character caps on criteria and questions are limits of the card face: the renderer shortens for display and the full text is stored, so no filing loops on a length refusal. Criteria 1 of #2621 lost 14.8 minutes resending the same over-long draft three times. Files: [answers.go](../ai-software-factory-code/internal/answers/answers.go) and the face renderer. Measure: no `factory-tools_file_*` refusal for length.
3. No `bash` for the planner. Files: the five `planner-*.yaml` under [profiles](../ai-software-factory-code/internal/prompts/profiles). Measure: `outline` and `uses` spans above zero, and a planner session's peak prompt under 60k tokens.
4. Reasoning in the transcript, steps and the "now" line on the session tab. Files: [opencode.go](../ai-software-factory-code/internal/factoryd/opencode.go), [runner.go](../ai-software-factory-code/internal/factoryd/runner.go), [board.go](../ai-software-factory-code/internal/console/board.go), [drawer.html](../ai-software-factory-code/internal/console/templates/drawer.html), [console.js](../ai-software-factory-code/internal/console/static/console.js). Measure: during a call over 30 s the tab shows the line and the reasoning.
5. The read set from chat to card and from step to step. Files: [tool_checks.go](../ai-software-factory-code/internal/console/tool_checks.go), [planparts.go](../ai-software-factory-code/internal/factoryd/planparts.go), [plan.go](../ai-software-factory-code/internal/factoryd/plan.go). Measure: the uncached prompt tokens of a criteria session, 131,219 on this card, fall under half.
6. Measure again. If a step still reads over 80% of the listed ranges, put the content of the `sites` ranges in its context, capped at 400 lines. Decide on a research tool for sessions only then.
