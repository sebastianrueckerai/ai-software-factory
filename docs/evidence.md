# The evidence: every claim with its file, its test and its run

One row per guarantee the landing page makes, and four for the CI that builds the factory itself. Written 21 October 2026.

The columns: Enforced by names the code that holds the guarantee. Tested by names the test that exercises it. Proven by names a real run and where its record lives. Until a run exists, the column says not yet.

Paths are relative to ai-software-factory-code unless they start with `infra:` (ai-software-factory-infra). The tests run in CI: main runs `go test -race ./...`, pull requests run the affected packages without the race detector (`.forgejo/workflows/ci.yml`, `pr.yml`).

The run records named below: the [build plan's stage table](plans/2026-09-24-build-plan.md), the status paragraph of [architecture.md](architecture.md), the [demo handover](../demo/handover/README.md) with its scene bank, and [roadmap.md](roadmap.md), which names the ledger artifacts. The ledger itself is local and not published.

## 1. The kanban fills itself, the chat drives it

The chat replaces card writing, and the same chat reaches a running agent.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| One chat tool per console action, 84 today | `internal/console/chat_tools.go`, `internal/policy/policy.go` (ChatTools) | `internal/console/chat_test.go`, `internal/policy/chat_test.go` | Scenes 01 and 03 of the bank: one sentence files a card |
| Every write is a proposal; the reversible ones carry a 30 minute undo | `internal/console/chat_tools.go`, `internal/policy/policy.go` (ConfirmFor) | `internal/console/writes_test.go` | Scenes 03 and 24: the proposal and Do it |
| The chat drives the board's menus | `internal/console/chat_tools.go` (board_view), `internal/console/board.go` | `internal/console/board_test.go` | Scene 23 |
| A human or the project agent messages a running session, and the gates judge the result | `cmd/agent-worker` (message endpoint), `internal/factoryd/session_message.go` | `cmd/agent-worker/message_test.go`, `internal/console/tell_card_test.go` | Scene 11: a line typed into a running card, the next turn quotes it |

## 2. Say it, it ships

A card becomes a sandbox, a pull request, a merge and a live deploy, with no human in between.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| One durable workflow per task, surviving restarts; a heal pass re-reads Forgejo every minute | `internal/intake/healpass.go` (HealPass), `internal/taskflow/workflow.go` | `internal/workflow/temporalsignal_test.go`, `internal/workflow/reconcile_test.go`, `internal/intake/healpass_test.go` | Stage 8: a planted regression went from alert to a fix in production in 31 minutes, no human |
| A card is done only when a green run covers its merge | `internal/chain/chain_chainpoll.go`, `internal/roll/mainfix.go` | `internal/chain/verdicts_test.go`, `internal/workflow/finish_test.go` | Every stage-exit merge, stage table |

## 3. It plans before it builds

A big request is measured and split, each criterion states its claim before any code exists, and its test is written blind.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| A big request splits into a plan of dependent cards: whoever files a card decides its track, and the track step sends an issue filed with no track to the planner when the label model reads it as plan work, where the process has a plan track | `internal/factoryd/gates_trackstep.go`, `internal/taskflow/intake.go`, `internal/factoryd/planning_plan.go` | `internal/gates/trackstep_test.go`, `internal/planning/tracks_test.go` | Stage 11: a spec card became ten planned cards and a deployed link shortener. 2026-10-30: two cards filed by the chat were sized live (large, medium) and switched to the plan track; the large plan filed ten cards |
| Criteria carry an id, a kind and the fields of their kind, and the criteria gate runs each criterion's test and each invariant suite on the assembled feature, reading the JUnit report of the project's own check | `internal/factoryd/gates_criteria.go`, `internal/factoryd/gates.go` (readJUnit), `cmd/agent-worker/repro.go` | `internal/gates/carriedtests_test.go`, `internal/gates/reading_test.go`, `internal/proofs/filing_test.go`, `cmd/agent-worker/repro_test.go` | not yet |
| The builders never see a hidden test before the gate has run it once: a prover session writes one on main for each kept extra promise, and the test that writes each judgement and human criterion's artifact, and each is stored outside every workspace | `internal/factoryd/proofs_prover.go`, `internal/factoryd/gates_criteria.go` | `internal/proofs/prover_loop_test.go`, `internal/proofs/filing_test.go`, `internal/gates/blindproofs_test.go`, `internal/gates/open_proofs_test.go` | not yet |
| A card started on an older spec cannot merge | `internal/factoryd/planning_plan.go` (ErrStalePlan) | `internal/gates/planrev_test.go` | not yet |

## 4. Nothing merges unproven

The gate chain stands before every merge. It has run on every stage exit, and two of its findings rules have not fired in a recorded run.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| Nine gate stages, with a floor of four no process file may lower | `internal/policy/process.go` (validateStages), `infra:factory/processes/*.yaml` | `internal/policy/process_test.go` (its testdata holds the shipped files) | Every stage-exit merge passed the chain |
| Policy fails forbidden paths, and a removal of data waits for a human | `internal/policy/risk.go`, `internal/factoryd/gates.go` | `internal/policy/risk_test.go` (TestClassify), `internal/gates/policyfiles_test.go` | Every merge of every stage run passed the policy gate |
| Checks run in untrusted gVisor pods with no push credential | `internal/chain/chain_ci.go`, `.forgejo/workflows/pr.yml` | `internal/chain/spawn_test.go`, the pr.yml job-env-audit asserts the job token cannot push | Every pull request of the factory's own code |
| Deleted or weakened tests are a finding returned to the agent | `internal/factoryd/gates_cheat.go` | `internal/gates/gatecheats_test.go` | not yet |
| A review with no verdict is a finding on the human's card | `internal/factoryd/gates.go`, `internal/factoryd/session_checkin.go` | `internal/session/checkins_test.go`, `internal/session/checkins_more_test.go` | not yet |

## 5. An issue lands, the fix ships

An issue with a reproduction becomes a card, and the gate proves the fault and the fix.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| A Forgejo issue becomes a card within a minute, and a heal pass catches a lost webhook | `internal/intake/intake.go`, `internal/intake/healpass.go` (HealPass) | `internal/intake/issue_cards_test.go`, `internal/intake/healpass_test.go` | Scene 33: the lab filed an issue on the scene's repository for real, card 126 |
| The reproduction gate runs the repro at the base commit and at the head | `internal/factoryd/workflow_stages.go`, `internal/taskflow/stages.go`, `cmd/agent-worker/repro.go` | `internal/gates/reproduction_test.go`, `cmd/agent-worker/repro_test.go` | Scene 33: base_exit 1, exit 0, merged |
| An outsider's issue is screened for injection before any session runs | `internal/taskflow/intake.go` (screen), `internal/sanitize` | `internal/taskflow/screening_test.go`, `internal/ladder/sanitize_test.go` | not yet |

## 6. Live software feeds back

Alerts and routines file cards on their own.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| A SigNoz alert files a bug card, judged real or noise | `internal/intake/intake_signozwebhook.go`, `internal/intake/intake_alerts.go`, `k8s/alerts/*.json` | `internal/intake/alertfiling_test.go`, `internal/intake/projectalerts_test.go` | Stage 8: the regression's alert filed the card that fixed it |
| Routines run by cron, by every n merges or by event | `internal/upkeep/routines.go`, `internal/policy/routine.go` | `internal/upkeep/routines_schedules_test.go`, `internal/upkeep/routines_mergepass_test.go`, `internal/upkeep/routines_triggers_test.go` | not yet (template-pass runs hourly in `infra:factory/policy.yaml`; 346 passes to 2026-10-30, all no change, because no registered project uses a template) |

## 7. It does not stall

Detectors and the supervisor answer in code before a human is asked.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| The supervisor's detectors watch every session | `internal/factoryd/session_supervise.go` | `internal/session/supervise_test.go` | Scene 08: the flip-flop detector tripped |
| The supervisor answers in code first, then by the check-in model in the session's pod, its calls capped by the policy, a human at the cap | `internal/factoryd/session_supervisor.go`, `internal/factoryd/session_checkin.go` | `internal/session/checkins_test.go`, `internal/session/checkins_more_test.go` | Scene 08: redirect, then the next session on the stronger model |
| The ladder: a stronger model after three returns from one stage, a human after the session cap | `internal/taskflow/session.go`, `internal/words/activityio/config.go` (stronger_after), `infra:factory/policy.yaml` | `internal/taskflow/stops_test.go` | Scenes 08 and 10 |

## 8. No model call runs without its cost covered

The money is held before the call, and the caps stop the factory with a question.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| The worst case is held before the call under a database lock, and the real cost is booked after | `internal/policy/holds.go`, `internal/gateway/server.go` | `internal/gateway/server_test.go`, `internal/policy/store_test.go` (TestHoldsConcurrent) | Every model call of every run. Stage 18 costed 17 cards at 0.019 to 1.24 EUR each |
| Caps at task, day, month and project, each refusal named | `internal/freeze/monthcap.go`, `internal/gateway/server.go` | `internal/freeze/monthalerts_test.go`, `internal/freeze/monthclose_test.go`, `internal/gateway/server_test.go` | Scene 20: the budget question with fund and end. Scene 28: the costs page |
| A missing cap reads as zero and stops all spend | `internal/policy/policy.go` | `internal/policy/policy_test.go` | not yet |

## 9. You hold the roadmap and the money

One dial sets what asks, and money beyond a budget always reaches a human.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| Four autonomy levels, each removing named confirms | `internal/policy/policy.go` (ConfirmFor) | `internal/policy/autonomy_test.go`, `internal/console/autonomy_test.go` | Scene 25: the dial moved to full auto |
| Forbidden paths and removals of data stay human at every level | `internal/policy/risk.go`, `internal/factoryd/gates.go` | `internal/policy/risk_test.go`, `internal/gates/policygate_test.go`, `internal/gates/policyfiles_test.go` | Every merge of every stage run (section 4) |
| Every ask gets one model attempt, recorded, before a human sees it | `internal/console/analysis.go` (attach_analysis), `internal/console/chat_tools.go` (ask, escalate) | `internal/console/analysis_test.go` | not yet |
| Money beyond a card's budget comes from a named pool or asks a human | `internal/words/cases/action.go` (ActExtend), `internal/console/chat_tools.go` (give_room) | `internal/console/fund_test.go`, `internal/console/chat_fund_test.go` | Scene 24: three asks answered from the phone view |

## 10. The sandbox is the guardrail

Every session runs in a throwaway pod with its own identity, and the network is closed.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| Each session runs in its own throwaway gVisor pod: uid 1000, no capabilities, read-only root, emptyDir volumes, quota | `internal/factoryd/session_pod.go` (sandboxPodSpec) | `internal/session/sandboxes_test.go` | Every session of every run. Scene 32 shows the pod's life |
| Egress is denied by default and allowed by name, and the metadata address is denied outright | `internal/factoryd/session_pod.go` (workerEgressSpec) | `internal/session/sandboxes_test.go` | Every session, by the probe below |
| The egress probe proves the closed network before the agent starts, or the start fails | `cmd/agent-worker/egress.go` | `cmd/agent-worker/egress_test.go` | Every session start of every run |
| The agent never holds a push token: the read token lives in the clone init container, the write token is minted after the agent process is dead, used once and revoked | `internal/forge/forgejo.go`, `internal/factoryd/session_message.go`, `internal/factoryd/workflow_completion.go` | `cmd/agent-worker/message_test.go`, `internal/session/pushes_test.go`, TestASessionsMintedTokensAreInNoRecord in `internal/session/factorypr_test.go`, `internal/factoryd/workflow_revoke_live_test.go` | Every push of every run |
| The gateway identity is a projected token that expires in one hour and is verified against the cluster | `internal/factoryd/runner.go`, `internal/gateway/auth.go` | `internal/gateway/auth_test.go` | Every model call of every run |
| The gateway dials out, resolves once and refuses non-public addresses | `internal/gateway/egress.go` | `internal/gateway/egress_test.go` | Every external tool call |
| Model keys are per task, carry no budget and die with the run | `internal/gateway/litellm.go` | `internal/gateway/litellm_test.go` | Every run mints and blocks its key |
| Main's check, which runs merged code, has a gVisor pod with no login of the factory's own, only the job token that Forgejo makes for it | `internal/chain/chain_ci.go`, `.forgejo/workflows/ci.yml` | `internal/chain/maincheck_test.go` (TestMainsCheckGetsTheInfraFilesAndNoLogin) | Main's runs of `check` in its own pod, 26 to 33 minutes each |
| Main's images are signed by a key that never leaves OpenBao, and the roller accepts them only from the one job `images` | `internal/chain/chain_logins.go`, `infra:k8s/platform/openbao/config.sh`, `internal/registry/registry.go` | `internal/chain/mainimages_test.go`, `internal/registry/registry_test.go`, `internal/roll/rolltask_judge_test.go` | Main's runs of `images`, 7 to 8 minutes each, and the roll commit `roll ab3bf47` |
| A job that only names a label of main's CI gets no login and no build machine | `internal/chain/chain_ci.go` (ofMain) | `internal/chain/mainimages_test.go` (TestAnotherJobThatNamesTheImagesLabelGetsNoLogin), `internal/chain/maincheck_test.go` (TestAnotherJobThatNamesMainsLabelGetsAPullRequestsPod) | A trial cluster: a pull request, a branch, another workflow file, another job name and a dispatch each got an ordinary pod |
| Each run that writes the image store has a Forgejo account of its own, which factoryd deletes after the run. No build machine gets a login of the store, and a new pod of Forgejo refuses every older login ticket | `internal/chain/run_accounts.go`, `internal/forge/admin.go` (AdminPurgeRunAccount), `.forgejo/workflows/ci.yml`, `.forgejo/workflows/project-image.yml`, `infra:factory/templates/ts-go/.forgejo/workflows/ci.yml`, `infra:k8s/platform/forgejo/helmrelease.yaml` (initPreScript) | `internal/chain/run_accounts_test.go`, `internal/forge/admin_test.go`, `internal/upkeep/upstream_copy_pod_test.go`, `internal/upkeep/scan_run_test.go`, `scripts/scripts_test.go` (TestMainBuildsPushesAndSignsEveryImage, TestAProjectsImageIsBuiltPushedAndSigned) | A one-node trial: the disk and the memory of the build machines held no token of the store, and six images were pushed and signed with equal digests. The same trial: every kind of run lost its account within seconds of its end. A second one-node trial: a ticket from before a new pod of Forgejo got 401. The local base: the copy pods and the image jobs of main and of the projects each got an account and lost it at the run's end, and the signing secret changed with the new pod. Not proven: two build machines at once and the Hetzner network |

## 11. Three layers: the factory, your process, your prompts

The process is a file with a floor, the prompts are the project's own, and the harness is an adapter.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| The process is a YAML file with a floor, and two processes ship | `internal/policy/process.go`, `infra:factory/processes/maintenance.yaml`, `infra:factory/processes/spec.yaml` | `internal/policy/process_test.go` (its testdata holds both files) | Stage 11 ran the spec process end to end |
| AGENTS.md is seeded from a template into the project's repository | `internal/projects/register.go`, `infra:factory/templates/ts-go` | `internal/policy/template_test.go`, `internal/projects/registerseed_test.go` | not yet |
| The writing forms ship as files compiled into the binaries | `internal/writingguide/forms`, embedded by `internal/writingguide/forms.go` | `internal/writingguide/forms_test.go` | Every CI build of the binaries |
| The harness is an adapter behind one interface | `internal/harness` (the interface), `internal/worker/opencode.go` (the adapter) | `internal/harness/types_test.go`, `internal/worker/opencode_test.go` | Every session runs through the adapter |

## 12. The numbers

The pages read the same ledger the board reads.

| Guarantee | Enforced by | Tested by | Proven by |
|---|---|---|---|
| The metrics and costs pages read the same ledger as the board | `internal/console/metrics.go`, `internal/metrics/metrics.go` | `internal/console/metrics_test.go`, `internal/metrics/spend_test.go` | Scenes 26 to 28: the pages beside the board |
| Costs are booked per card and per call, with a dated window | `internal/gateway/server.go`, `internal/factoryd/store.go`, `internal/console/ledger.go` | `internal/console/chat_pages_parity_test.go`, `acceptance/costs_date_window_test.go` | Stage 18: cost per card 0.019 to 1.24 EUR |

Rows that say not yet: the criteria gate, the blind tests, the stale-plan refusal, cheat detection, the no-verdict finding, outsider screening, routines, the missing-cap stop, the model attempt on an ask and template seeding. Ten of the forty-seven guarantees wait for their run.
