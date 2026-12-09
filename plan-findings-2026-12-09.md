# Fix plan for the findings of 2026-12-08

[The findings file][findings] holds 23 entries, not 16: 7 numbered under "Open" (O1 to O7 here) and 16 under "Found during the night" (N1 to N16, in the file's order). This plan covers all 23.

- 15 need a fix, in 14 pull requests. O4 and N11 are one fault. No other two share a root cause.
- 8 need no code. Two are closed on main (O2, O3). Two are wrong as written (O5, N9). One is not a factory fault (O7). The factory already corrects one (O6). Two are yours to decide, and my default is no change (N1, N2).
- O1, N7 and N8 are true but name the wrong cause.
- Section 2 holds one new fault: the webhook for a moved head never reaches its handler.
- Order: the one-line fixes go first, then the three faults that stop a pull request today (the fold, the checks gate, the upstream copy).

Line numbers are those of the code repository's `origin/main` at 0f9aa89d and of the infra repository's at 3ae0ba2. "Verified" means read in the code or queried live. No test ran.

## 1. The store copies only for a card's head (O4, N11)

**Verified cause.** `CopyUpstreamImages` uses its task only for the base commit and the repository that holds the head ([activities.go:2371-2389][act]). Its only caller is the card's workflow: `copyUpstream` ([workflow.go:4346][wf]), called at [workflow.go:3299, 3307][wf] and [workflow_stages.go:772, 1411][st]. A human's pull request gets no copy, so its `changes` job waits 1800 s in [store-holds.sh:15][sh] and fails.

**Your question in O4.** Yes, any open pull request may trigger the copy, with no review first. The pod runs no file of the head ([upstream_pod.go:142][up]), refuses a line outside the egress allowlist ([upstream_pod.go:739][up]), and its token has `write:package` alone ([upstream_pod.go:229][up]). Not verified: the repository's list of collaborators.

**Shared place.** One pass over the open pull requests of each project repository. The card's own call goes.

**Fix.**
- [activities.go][act]: the activity becomes `copyUpstreamHead(repo, holder, base, head)`. A new pass lists `OpenPullRequests` ([forgejo.go:1402][fj]) and copies each head once. It keeps the copied heads in memory, under a `shortcut:` comment: a restart looks at the open heads again.
- A line the copy cannot make becomes a failed commit status `factory/upstream` on the head ([forgejo.go:1495][fj]). The checks gate and a human both read it.
- [cmd/factoryd/main.go][main]: one `passes.Run` line.
- [workflow.go][wf]: a workflow version, so a new run makes no copy call. Deleted when no run of the old version is open: `copyUpstream`, its four calls, `copiedHeads`, the activity's registration ([activities.go:114][act], [workflow.go:141][wf], [gatewatch.go:101][gw]) and its timeout ([policy.go:879][pol]).
- Tests: the copy tests of [activities_test.go][actt] and [workflow_test.go][wft] move to the pass, and one new test gives a head with no task its copy.

**Skipped.** A durable record of copied heads. **Risk.** A card's uncopyable line arrives as a red status and no longer as a finding of its own.

**Live proof.** Open a pull request by hand that adds one line to `upstream-files.txt`. An `upstream-copy` pod runs within a minute, and `changes` goes green with no hand upload.

## 2. A waiting card does not follow its pull request (N15)

**Verified cause.**
- `WaitChecks(taskID, sha)` polls the commit it was given ([activities.go:3028-3082][act]). A head with no status gives an empty state ([activities.go:3326][act]), so it polls to its bound and the card fails ([workflow_stages.go:730][st]). Nothing reads the pull request's head.
- New: the handler for a moved head is dead code. Forgejo sends `X-Forgejo-Event-Type: pull_request_sync` with the action `synchronized` (46 deliveries in Forgejo's `hook_task`). The intake's switch has no such case ([intake.go:177-197][in]), and the handler compares with `synchronize` ([intake.go:1693][in]). The test posts a pair Forgejo never sends ([intake_test.go:1589, 1606][int]), so `withdrawMovedHead` never ran live.
- Not verified: why Forgejo made no run for #2625.

**Shared place.** The checks branch of `runStage` ([workflow_stages.go:677-746][st]), the only workflow caller of `WaitChecks`. A re-fire exists: `RerunChecks` puts an empty commit on the branch ([activities.go:3268][act]). `movedPast` ([workflow_stages.go:1453][st]) is the one place that decides what a new head needs.

**Fix.**
- [activities.go][act]: `WaitChecks` returns `ChecksNoRun` when the head has no status after 5 minutes, and `ChecksMoved` with the new head when the pull request's head differs from `sha`.
- [workflow.go:643-660][wf]: the two states and a `Head` field on `ChecksResult`.
- [workflow_stages.go][st]: on no run, `RerunChecks` once per head. On a moved head, `movedPast`, then the stage again. Both behind a workflow version.
- [intake.go][in]: the switch takes `pull_request_sync`, and line 1693 compares with `synchronized`. [intake_test.go][int] posts what Forgejo sends.
- Tests: one in [activities_test.go][actt] for both states, one in [workflow_test.go][wft].

**Skipped.** Close and reopen as a re-fire: the heal pass withdraws a card whose pull request the bot closed ([intake.go:1673][in]). **Risk.** On a roll branch the empty commit sits on the roll's commit, and `ownCommit` ([rolltask.go:2055][rt]) expects the cut as the only parent. Read [rolltask.go:1640-1700][rt] first. `withdrawMovedHead` also runs live for the first time.

**Live proof.** A head with no run shows a `checks_rerun` step after 5 minutes. After "Update branch" in Forgejo the card goes on with the new head.

## 3. A fold misses the merge (N16)

**Verified cause.** `Roller.fold` signals `roll_folded` ([rolltask.go:1607-1618][rt]). The workflow reads it at the top of the roll loop ([workflow.go:2897][wf]) and in the human's approval wait ([workflow.go:3460][wf]). The auto-merge path never reads it ([workflow.go:3371-3396, 3675][wf]). Live: the fold came at 14:15:58 during the checks, and #2627 merged at 14:23:52 with head c371bbe6. `SettleRollRequests` then dropped the row ([rolltask.go:267][rt]).

**Shared place.** `mergeAtTurn` ([workflow.go:3675][wf]). Both merge paths go through it ([workflow.go:3387, 3522][wf]).

**Fix.** [workflow.go][wf]: before the `Merge` activity, `if t.rolling && t.drainFolds()` returns `verdict{reason: "newer images folded in"}` as decided, behind a workflow version. The roll loop then cuts again ([workflow.go:2903][wf]). One test in [workflow_roll_test.go][wfr] beside line 135: a fold during the checks on the merge rule auto. The read at 3460 stays, because it ends a human's wait early.

**Skipped.** A refusal in the merge gate, which would decide the same question twice. **Risk.** A fold in the seconds between this read and the merge still waits for the next roll.

**Live proof.** A roll card that gets "Folded into this roll" during its checks shows a second roll commit. Its `roll_requests` row ends `merged` with `committed` true.

## 4. An invariant waits for main's whole run (N13)

**Verified cause.** `HeadChecks` judges the combined status of every context on the head ([activities.go:3091-3109][act]). Main's head also carries the image jobs and `factory/roll`. The invariant readers are [verdict.go:2330][vd], [proofsatmain.go:399][pam] and [criteria.go:657][cr].

**Shared place.** `HeadChecks`. The project already names the context: `chain.test_context: "ci / check (push)"` ([ai-software-factory-code.yaml:66][proj], read at [chainpoll.go:1263][cp]).

**Fix.** [activities.go][act]: when the head carries the project's `TestContext`, `HeadChecks` judges by that status alone. About 8 lines. One test in [activities_test.go][actt]: the check green, an image job pending.

**Skipped.** Template projects have no `test_context` and keep the whole run. **Risk.** A red image job no longer fails an invariant, which is right for a Go test. Inferred from the context's name: a pull request's head carries no `(push)` context, so the fourth caller ([casefacts.go:528][cf]) keeps today's result.

**Live proof.** A plan's invariant settles minutes after `ci / check (push)` is green, while the image jobs run.

## 5. The approval wait ignores "Check the work again" (N8)

**Verified cause.** The finding's first half is wrong: the face offered the answer. `ActReverify.Applies` allows it on a merge approval ([factoryd/actions.go:276-288][fa]), and the face's More list comes from that table ([faces.go:529-536][fc]). `Act` resolved case 11786 and sent `case_resolved` ([act.go:377, 488][actgo]). `awaitApproval` does not select on that signal ([workflow.go:3437-3449][wf]), so nothing ran, and the heal pass opened the ask again.

**Shared place.** `awaitApproval`. The button and the chat tool already meet in `answerCase` ([console/actions.go:1512][ca]) and `Runner.Act` ([act.go:185][actgo]), which read the one `Applies` row. A face check at the press would decide the same question twice.

**Fix.** [workflow.go][wf]: `awaitApproval` selects on `SignalCaseResolved`, and on `ActReverify` it returns `verdict{recheck: true}`, behind a workflow version. The branch at [workflow_stages.go:1377][st] then runs the gates from the first stage. One test in [workflow_cases_test.go][wfc]: the review runs twice and a new approval request follows. This also gives the finding's second half: the button the face shows runs the review again.

**Skipped.** Any change to the face or the console. **Risk.** Inferred, not run: `t.verify` runs the review again on the same head.

**Live proof.** On an approval case with `review_not_run`, press "Check the work again". The timeline shows a second review and a new `approval_requested`, and no `answer_changed_nothing` flag.

## 6. A timer belongs to a card only when it waits for the card (N10)

**Verified cause.** The tool refuses `task_id` on a `time` timer ([watches.go:104-105][cw]). `card` and `time` differ in nothing else ([wakes.go:397][wk]). `AddChatTimer` is a plain INSERT ([chat.go:857-869][chat]) with no unique index, and the card's end deletes only rows with a `task_id` ([chat.go:927][chat]). #2604 did not change this. Live since 2026-12-04: 129 `time` timers, 3 `card` timers, 41 refusals at the cap of 16, and 134 refusals for a note over 200 characters. Timer 796 about #2605 still stands.

**Shared place.** `turn.setTimer` ([watches.go:85][cw]), the only caller of `AddChatTimer`.

**Fix.**
- [watches.go][cw]: any timer with a `task_id` is bound to that card. The refusal at 104-105 and the `WaitsCard` cases go. The result names the timer it replaced.
- [chat.go][chat]: `WaitsCard` goes (786-793). `AddChatTimer` writes with `ON CONFLICT ... DO UPDATE`.
- One migration: `card` rows become `time`, the CHECK allows `time` and `human`, duplicates go, and a unique index covers `(repository, login, conversation, task_id)` where `task_id` is set.
- [chat_tools.go:2445-2451][ct]: the enum loses `card`, `task_id` says what binding does, and the note gets `maxLength: 200`.
- [docs/manual/console.md:616-626][man], tests in [watches_test.go][cwt] and the store test, and the fake at [chat_test.go:386][cht].

**Skipped.** A tool that ends a timer, and a list of standing timers. **Risk.** The agent can still leave `task_id` out. No code can measure "about a card" from a note, and the regex for it was removed on purpose in 14a7055ce.

**Live proof.** `select task_id, count(*) from chat_timers group by 1` shows at most one row per thread and card, and no row whose card is done.

## 7. A queued card cannot look at its image (N12)

**Verified cause.** The thin-issue step reads the images while the card is queued ([thin.go:93][thin]). `TakesHold` lets a card before its session take a hold only for the label purposes ([holds.go:720][holds], [policy.go:1190][pol]), and `vision` is not one. The audit row reads `refused_task_status`. The failed look then stands for one hour ([image_look.go:291, 418][il]), and every session of #2621 ran within that hour.

**Shared place.** `policy.TakesHold`, called at [holds.go:738][holds].

**Fix.** [holds.go:720][holds]: a card before its session also takes `PurposeVision`. The comment at 700-709 and the refusal text at 739 say so. `TestTakesHold` in [policy_test.go][polt] gets one row `{"queued", "", "vision/vision", true}`.

**Skipped.** The one-hour hold of a failed look. **Risk.** A queued card spends on one vision call before its session, as sizing does. Inferred: the hold's reference is `vision/<alias>`.

**Live proof.** File a card with an image. Its `image_described` step has `text`, and the first session's brief quotes it.

## 8. A cut or slow gate answer ends the ladder badly (N7)

**Verified cause.** Half of the finding's fix exists: 16,384 tokens of headroom ([cmd/factoryd/main.go:1349][main]), cut detection ([answer.go:249][ans]) and a second call on the same model with `reasoning_effort: low` ([answer.go:148][ans]). SpendLogs confirm `reasoning_tokens: 18431`. Since 2026-11-25, 43 of 143 such `big` calls were cut. Two faults remain.
- A timeout ends the ladder ([answer.go:153, 166-171][ans]). At 48 tokens a second a cut takes 384 s, so the 6-minute limit came first. The finding's "a longer time limit does not help" is wrong: since infra 3ae0ba2 the cut returns, and the low call answers in 12 s.
- After a cut, `reply.retry` tells the model "your answer breaks the tool's schema" ([answer.go:295-308][ans]), though the model gave no answer. 27 of 43 cuts were followed by a `premium` call within 6 minutes. Inferred: this message causes the climb.

**Shared place.** `SupervisorModel.answer` ([answer.go:111][ans]). Every typed gate answer goes through it. The gateway's model map is the wrong place, because `big` also serves coding sessions.

**Fix.** [answer.go][ans]: a first call that ends in its timeout takes the low call, as a cut does. `reply.retry` returns no message for a cut. Tests at [answer_test.go:429][anst] and [supervisor_test.go:375][supt]. About 15 lines.

**Skipped.** Why `big` reasons 18,000 tokens on 30 % of gate calls: SpendLogs store no messages. Gate calls that start at low depth would end it, and that is your decision. **Risk.** A timeout costs one more short call inside the activity's bound.

**Live proof.** In `audit`, the `premium` review and brief calls that follow a cut within 6 minutes go down from 27 of 43. No `model_review` event says "did not answer within".

## 9. A session cannot end with "nothing to change" (N4)

**Verified cause.** On #2603 the session wrote "transient upstream, not a gateway fault" at 04:09 UTC. The repetition trip came at 04:28, and its check-in judged "it only wanders now". The check-in's decisions are `continue`, `handover`, `replan` and `hand_up` ([checkin.go:507-520][ck]), and none fits. A session that ends with no push gets another session ([workflow.go:2359-2373][wf]). The detector worked, and the fitting decision was missing.

**Shared place.** The session-moment check-in ([checkin.go:507][ck], mapped at [activities.go:1822-1870][act]). The question needs an agent, and this agent exists. `request_cut` already works as "the session asks, the check-in decides" ([supervise.go:450-472][sup]).

**Fix.**
- [checkin.go][ck]: offer `close` only when code measures no commit and no work in progress.
- [activities.go][act] and [workflow.go][wf]: the outcome ends in `t.finish("closed", reason)`.
- [policy.go][pol], [gateway/tools.go][gt] and [supervise.go][sup]: a free tool `request_close` (why, evidence), built like `request_cut`.
- [checkin-session.md][cks]: one line for the decision, and `texts.sha256`.
- Tests in `checkin_test.go`, [workflow_test.go][wft] and the gateway's tools test.

**Skipped.** Telling a running session that its alert resolved. **Risk.** A session asks to close too early. The check-in reads the record itself, and an alert or main-fix card is filed again when its signal returns.

**Live proof.** An alert card whose session finds no fault ends `closed` with the check-in's reason, minutes after its `request_close`.

## 10. An alert card's brief lacks the failing operations (N3)

**Verified cause.** The reach for the Kubernetes API is no problem: the pod mounts no token ([runner.go:3620][run]), and egress is default-deny ([runner.go:3663-3743][run]). The gap is evidence. The brief holds the alert's labels, SigNoz links the sandbox cannot open, and a health section ([signozwebhook.go:1109-1120][sw]). A session's only telemetry read is `deployment_health` ([gateway/tools.go:694][gt]).

**Shared place.** `AlertIntake.fileTask` ([signozwebhook.go:1109][sw]), where `healthSection` already adds measured evidence.

**Fix.** [signozwebhook.go][sw] and [projectalerts.go][pa]: a second section with the service's error spans in the alert's window, grouped by name and status, from one `/api/v5/query_range` call built like `KernelLines`. One test. About 50 lines.

**Skipped.** A general telemetry tool for sessions and the chat, about 150 lines. Build it when a card shows that the section is not enough. **Risk.** The query did not run against SigNoz. Inferred: the spans would name #2603's cause.

**Live proof.** The next alert card's issue lists the failing operations.

## 11. The build VM has one location (N14)

**Verified cause.** [buildvm.go:359-363][bvm] sets `cx33` and `fsn1`, and the location has no setting. `Provision` classes only `resource_limit_exceeded` ([buildvm.go:500][bvm]). Any other error waits one minute and tries again. Live: six failed creates from 12:56 to 13:05 UTC. The job waits for capacity and does not fail at once, as the finding says.

**Shared place.** The `CreateServer` call in `BuildVMs.Provision` ([buildvm.go:492][bvm]).

**Fix.** [buildvm.go][bvm]: `Location` becomes `Locations` with the default `fsn1, nbg1, hel1`. The create tries the next one while `hcloud.IsCode(err, "resource_unavailable")`. One test in [buildvm_test.go][bvmt]. About 20 lines.

**Skipped.** A second server type, and an environment variable. **Risk.** Not verified: `cx33` in `nbg1` and `hel1`. The price lookup must know each pair.

**Live proof.** On the next `resource_unavailable`, the `cloud_resources` server row goes live in the same pass.

## 12. Athens holds a stale lock in the bucket (O1)

**Verified cause.** The slow list is gone: a list took 0.6 s today. The live fault is another one. The bucket holds one lock object, `lock/gotest.tools@v1.13.0`, 19 hours old against a lifetime of 900 s. Athens answered 500 "is still held after 10 attempts" 342 times in 18 hours. Each CI run loses about 66 s to it. Inferred: the store refuses the conditional PUT that takes a stale lock over.

**Fix.** [athens.yaml:14-17][ath]: delete `SingleFlightType = "s3"` and its comment. The default lock in memory is enough for one replica (line 32). The same pull request removes the stale `INFRA_COMMIT` comment at [seed-secrets.sh:251][seed].

**Risk.** During a roll two pods can save the same immutable version twice.

**Live proof.** `kubectl -n platform logs deploy/athens --since=1h | grep -c "still held"` gives 0.

## 13. Two small fixes (N5, N6)

- **N5.** `dsnIn` caches a database by name for the whole test binary ([schematest.go:20-23, 83-87][sch]). Fix: it remembers which test took a name, and the same test name with a new `t` drops and creates the database. About 8 lines and one test, and no call site changes. Proof: `scripts/pg-test.sh go test -count=2 ./internal/factoryd/` is green.
- **N6.** `pluginNPM` takes each override's line from the lockfile, which is the override's own result ([bump.go:821-835][bump]). Fix: when every declared pin of a package is at least the override, the override goes. That needs about 10 lines of prerelease compare, because `compareKeys` is numeric only ([version.go:103][ver]). Tests at [bump_test.go:627][bumpt]. Skipped: the OSV lookup the finding asks for, because the scan card names a vulnerable pin afterwards.

## Not fixed in code

- **O2, the update's line format.** Closed by decision. The parser stays strict ([update_pod.go:264][upd]), and run 15 passed after the roll.
- **O3, the infra pin.** Closed. The code holds no `INFRA_COMMIT` variable.
- **O5, the 58 MB upload.** Wrong as written. Forgejo itself answered 500, "request Content-Type isn't multipart/form-data". The same gateway carried uploads of 112 MB and 213 MB. Use `curl --upload-file`. Section 1 ends the hand uploads.
- **O6, a main-fix card for an infra cause.** The factory already corrects it. `Roller.pause` runs each failed job once more ([mainfix.go:398][mf]), and main's next green run closes the card ([mainfix.go:514][mf]). #2575 never left `queued` and cost nothing. "Infra cause" read from log text is fuzzy, and a guard on it would be a bad guard.
- **O7, one failed Forgejo response.** Forgejo logged no 5xx from 20:27 to 20:34 UTC, and factoryd logged no error. Inferred: the TypeError came from the session's own watcher script.
- **N9, the label facts.** Wrong on main. Since b202ea13e every label call writes a `label` step with answer, label, p, bound and model to the task's timeline ([label.go:74, 97][lab]). Each of the three live `asked-question` calls has its step. The step names no message, and one field at [label.go:81][lab] adds it if you want it.
- **N1, a human criterion after the merge.** Your decision. It did not block forever: the row was waived after 26 minutes with one press, and 4 of the factory's 5 human verdicts are waivers. A label check in the plan check would make the planner drop the promise without a trace, which is worse than a visible waiver. A post-merge kind changes the schema, the gate and the console. My default: no change, and the waiver's owed check goes on a card.
- **N2, a Forgejo review.** By design. A Forgejo approval that counted would be a second door to one decision. Optional, 10 lines at [intake.go:2117][in]: a comment "This review does not approve the merge". My default: skip it.

## Order of work

One pull request per item. Lines include tests.

1. Athens lock (section 12): 2 infra files, 5 lines.
2. Vision look in the queue (7): 2 files, 10 lines.
3. Fold before the merge (3): 2 files, 40 lines.
4. Invariant reads `check` (4): 2 files, 40 lines.
5. Build VM locations (11): 2 files, 50 lines.
6. Checks gate and moved head (2): 6 files, 130 lines.
7. Upstream copy pass (1): 6 files, 200 lines. The deletion follows as a second pull request of about 80 lines.
8. Approval wait takes the re-check (5): 2 files, 50 lines.
9. Timers (6): 8 files and a migration, 150 lines.
10. Gate answer ladder (8): 3 files, 50 lines.
11. `schematest` (N5): 2 files, 30 lines.
12. npm overrides (N6): 2 files, 60 lines.
13. Alert brief (10): 3 files, 90 lines.
14. Close with nothing to change (9): 8 files and tests, 250 lines.

Items 3, 4, 6, 7, 8 and 14 edit [workflow.go][wf] or [activities.go][act]. Run them one after the other, in this order. Items 1, 2, 5, 9, 10, 11, 12 and 13 touch none of those files and no file of each other, so they run in parallel with the chain and with each other.

[findings]: factory-findings-2026-12-08.md
[act]: ../ai-software-factory-code/internal/factoryd/activities.go
[actt]: ../ai-software-factory-code/internal/factoryd/activities_test.go
[wf]: ../ai-software-factory-code/internal/factoryd/workflow.go
[wft]: ../ai-software-factory-code/internal/factoryd/workflow_test.go
[wfr]: ../ai-software-factory-code/internal/factoryd/workflow_roll_test.go
[wfc]: ../ai-software-factory-code/internal/factoryd/workflow_cases_test.go
[st]: ../ai-software-factory-code/internal/factoryd/workflow_stages.go
[sh]: ../ai-software-factory-code/.forgejo/store-holds.sh
[up]: ../ai-software-factory-code/internal/factoryd/upstream_pod.go
[fj]: ../ai-software-factory-code/internal/factoryd/forgejo.go
[main]: ../ai-software-factory-code/cmd/factoryd/main.go
[gw]: ../ai-software-factory-code/internal/factoryd/gatewatch.go
[pol]: ../ai-software-factory-code/internal/policy/policy.go
[polt]: ../ai-software-factory-code/internal/policy/policy_test.go
[holds]: ../ai-software-factory-code/internal/policy/holds.go
[in]: ../ai-software-factory-code/internal/factoryd/intake.go
[int]: ../ai-software-factory-code/internal/factoryd/intake_test.go
[rt]: ../ai-software-factory-code/internal/factoryd/rolltask.go
[vd]: ../ai-software-factory-code/internal/factoryd/verdict.go
[pam]: ../ai-software-factory-code/internal/factoryd/proofsatmain.go
[cr]: ../ai-software-factory-code/internal/factoryd/criteria.go
[cf]: ../ai-software-factory-code/internal/factoryd/casefacts.go
[cp]: ../ai-software-factory-code/internal/factoryd/chainpoll.go
[proj]: ../ai-software-factory-infra/factory/projects/ai-software-factory-code.yaml
[fa]: ../ai-software-factory-code/internal/factoryd/actions.go
[fc]: ../ai-software-factory-code/internal/factoryd/faces.go
[actgo]: ../ai-software-factory-code/internal/factoryd/act.go
[ca]: ../ai-software-factory-code/internal/console/actions.go
[cw]: ../ai-software-factory-code/internal/console/watches.go
[cwt]: ../ai-software-factory-code/internal/console/watches_test.go
[cht]: ../ai-software-factory-code/internal/console/chat_test.go
[ct]: ../ai-software-factory-code/internal/console/chat_tools.go
[wk]: ../ai-software-factory-code/internal/factoryd/wakes.go
[chat]: ../ai-software-factory-code/internal/factoryd/chat.go
[man]: ../ai-software-factory-code/docs/manual/console.md
[thin]: ../ai-software-factory-code/internal/factoryd/thin.go
[il]: ../ai-software-factory-code/internal/factoryd/image_look.go
[ans]: ../ai-software-factory-code/internal/factoryd/answer.go
[anst]: ../ai-software-factory-code/internal/factoryd/answer_test.go
[supt]: ../ai-software-factory-code/internal/factoryd/supervisor_test.go
[ck]: ../ai-software-factory-code/internal/factoryd/checkin.go
[cks]: ../ai-software-factory-code/internal/prompts/steps/checkin-session.md
[sup]: ../ai-software-factory-code/internal/factoryd/supervise.go
[gt]: ../ai-software-factory-code/internal/gateway/tools.go
[run]: ../ai-software-factory-code/internal/factoryd/runner.go
[sw]: ../ai-software-factory-code/internal/factoryd/signozwebhook.go
[pa]: ../ai-software-factory-code/internal/factoryd/projectalerts.go
[bvm]: ../ai-software-factory-code/internal/factoryd/buildvm.go
[bvmt]: ../ai-software-factory-code/internal/factoryd/buildvm_test.go
[ath]: ../ai-software-factory-infra/k8s/platform/athens/athens.yaml
[seed]: ../ai-software-factory-infra/scripts/seed-secrets.sh
[sch]: ../ai-software-factory-code/internal/schema/schematest/schematest.go
[bump]: ../ai-software-factory-code/internal/bump/bump.go
[bumpt]: ../ai-software-factory-code/internal/bump/bump_test.go
[ver]: ../ai-software-factory-code/internal/bump/version.go
[upd]: ../ai-software-factory-code/internal/factoryd/update_pod.go
[mf]: ../ai-software-factory-code/internal/factoryd/mainfix.go
[lab]: ../ai-software-factory-code/internal/factoryd/label.go
