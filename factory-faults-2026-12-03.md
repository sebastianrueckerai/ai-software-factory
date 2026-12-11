# Factory faults seen during the code map's measure, from 2026-12-03

The log of faults that the measure's run shows, or that turn up next to it. The measure itself runs three Miniflux projects (`miniflux-none`, `miniflux-tools`, `miniflux-skill`). Each entry says whether the measure caused it, and whether it is fixed.

Code lines are at code main `9d7c84ac` unless an entry names another commit.

| No. | Fault | Cause of the measure? | State |
|---|---|---|---|
| 1 | The imager failed to decode Forgejo's answer for an empty repository | Yes, new projects | Fixed, code `dfde416e` |
| 2 | 10 GiB reserved per cache on every node left no room for a CI pod after three new projects | Yes, new projects | Fixed, code `9d7c84ac`, infra `2517597` |
| 3 | The session runner starts more worker pods than the nodes' memory holds | Shows under the measure's load | Fixed, pull request #2465 (admission by the nodes' room) and #2527 (the room wait as its own workflow step). The load test's second run on 2026-12-08 left no pod unscheduled over a minute, and the platform killed none |
| 4 | The chain poller re-runs a queued main run, which Forgejo refuses | Showed while fault 2 held the runs | Fixed, code `60fe5dee`: a run whose jobs wait for a runner is not stalled, and a re-run goes only to an ended run |
| 5 | Failed job pods stay for weeks after a retry succeeded | No | Fixed, infra `c462088` and `1ae4631`: every CronJob's finished run goes after a day, and a check refuses a CronJob without that. The 14 old failed Jobs were deleted once |
| 6 | SigNoz's ClickHouse runs at its memory cap, so a query over 30 days of pod metrics fails | No | Fixed, infra `6e217c9`, and the old log tables dropped once. Memory fell from 4.41 GiB to 1.17 GiB, and the 30-day query passes |
| 7 | A session pod's memory cannot be read per step: the pod carries no step label | No | Half fixed: the collector copies the label (infra `87b2144`), the pod gets it with the per-step requests (not merged) |
| 8 | `TestCheckpointNamesTheAgentsHeadOnlyForACommitToKeep` fails at random | No | Fixed by the parallel session, code #2469 |
| 9 | The alert "HelmRelease k8s-infra not settled" files a card during an upgrade that succeeds | No | Open |
| 10 | A worker image pull from the forge's registry broke off mid-layer | No | Open, seen once |
| 11 | Every card that waits in the queue past the wait bound opens a `queued_over_bound` case | Shows under the measure's long queue | Fixed, code `60fe5dee`: the flag fires only for a card with no issue, or one a later card started ahead of |
| 12 | The secret scrubber `internal/redact` cuts store paths and URLs out of texts | No | Fixed, code `3ceed23b`, pull request #2515: a path segment that addresses content by its sha256 keeps the path |
| 13 | `Dockerfile.runner` fetches the Go modules with no retry and no time bound | No | Fixed, code `6a5f30d6`, pull request #2515: the fetch retries every error five times and bounds each try to 300 s. It broke main's nightly on 2026-12-06 at 03:02 UTC: `curl: (18) transfer closed with 78264147 bytes remaining to read` at `Dockerfile.runner:179` |
| 14 | A project's CI jobs share a build cache that every job can write: a pull request's job can plant what a later gate reads | No. Security | Fixed, code `300c287d`, pull request #2524, infra `858f85a`: a CI job's caches are its own pod's, and no job reads the project's shared claim. Not tested as an attack |
| 15 | The ClickHouse operator did not restart ClickHouse after a change of its `config.d` files, though its own rule says it does | No | Open, not investigated. Worked around once by deleting the pod |
| 16 | Forgejo's API `GET /repos/.../actions/tasks` does not answer within 120 s | No | Closed, no fault of the factory. Section 16 below |
| 17 | A restart of the trusted runner's pod leaves main's job in flight as "running", and the next main run waits behind it | No | Open. Seen once, at 22:01 UTC, caused by this session's roll of the runner. Not seen again: on 2026-12-08 the runner's pod has run 4 days and 19 hours with no restart |
| 18 | A line between a `# pin` marker and its image line breaks the infra check on main only: nothing ran the check before the push | No | Fixed, infra `d0a76ae` and `6b07ffe`: the check's steps are one script, and a pre-push hook runs it on the pushed commit before the push |
| 19 | A bucket's size check reads only the first page of 1,000 keys, so the guard breaks when the bucket grows | No | Fixed, infra `eab2bcc`: all three checks sum the pages |
| 20 | `TestABumpRunInFlightHoldsTheNextRun` reads the wall clock, so main's nightly fails in the two hours before the bump routine's cron slot | No | Fixed, code `4786ddad`: a routine run of the fake store begins at a fixed time |
| 21 | The database cluster's backup store keeps the server directory the cluster left on its major upgrade, and three daily backups failed without a card | No | Fixed, infra `9e94744`: a nightly check of the store. The old directory is deleted, 196 objects and 1.84 GiB |
| 22 | A project whose model calls go to the scripted model is refused by the model proxy: the key's model list does not carry the alias target | No | Fixed, code `27a0fadc`, pull request #2526. The load test's second run on 2026-12-08 met no refusal of the alias |
| 23 | The plan track's map step reports a model stop as an activity error, so the card's ladders never see it and no human is asked | Shows under the load test | Fixed, code `3c90cb4a`, pull request #2526 |
| 24 | The load test's gates drop every card filed inside the run's first second | No | Fixed, code `a1c610fa`, pull request #2526. The load test's second run counted all 24 of 24 filed cards |
| 25 | main's check read the infra repository with a token that may only push packages, so main was red from the step's first commit | No | Fixed, forge and infra `41d71ce`: the token carries `read:repository`, and the seed re-mints one that lacks it |
| 26 | The check's infra checkout stood inside the module, so `go test ./...` ran the infra repository's own Go packages and the tree test wanted it among the Dockerfile's mounts | No | Fixed, pull request #2528, code main `f1a5837a`: the checkout lies in `.infra`, which the go tool and that test both skip |
| 27 | The load test's precondition counts a project's chat task as a card left over, so no run can start after the project has had one chat | No | Fixed, code `13851b00`, pull request #2540: only a card of kind `agent` counts |
| 28 | Reconcile reads a pull request's head on the agent's fork, so a pull request the factory opened from another fork is "not found" and the card fails at once | No | Fixed, code `0e0a056d`, pull request #2540: the head is read on the repository the pull request names |

## 3. More worker pods than the nodes' memory holds

At 14:20 UTC on 2026-12-03, 4 worker pods ran and 8 were Pending, all of them for the measure's 12 plans. The scheduler said: "0/3 nodes are available: 1 Insufficient ephemeral-storage, 3 Insufficient memory."

- A worker pod requests 4 GiB of memory, 250m CPU and 22 GiB of ephemeral storage. The nodes have about 13 GiB of allocatable memory each, and their requests stood at 74, 77 and 94 percent.
- The CI spawner checks a node's room before it creates a runner pod (`internal/factoryd/ci.go`, `storageFit`). The session runner does not: it creates the pod and waits up to 10 minutes for it to start (`internal/factoryd/runner.go:964`).
- A session whose pod never started counts as not started, spends no attempt and no agent time, and the next session starts at once. After 3 in a row, the card opens a `pod_never_started` case and waits for its answer (`internal/factoryd/workflow.go:2003` and `:2594`, `podWaits = 3`).
- At 15:09 UTC the first card hit it: case 8033, `pod_never_started`, on a miniflux-none card, after 3 sessions in a row found no node: "0/3 nodes are available: 1 Insu[fficient ...]".
- The answer to such a case grants sessions that may wait the same way. At 15:24 UTC the same card raised `monitor_flag` `grant_bought_nothing` (case 8055, session planner-cards); a tools card raised the same flag at 15:13 (case 8034, session planner-replan). The flag judges the session's work, not the node, so the monitor reads a lack of room as an agent that did nothing.
- The reservation, not the memory, is short. At 14:40 UTC the nodes used 6.9, 6.0 and 5.2 GiB of their 12.6 GiB, and each of the 4 running planner sessions used about 0.5 GiB. The 4 GiB request is the p99 of all session pods' peak over 28 days (611 pods, mostly the factory's own code, p50 1653 MiB), by the comment at `internal/factoryd/runner.go:3046`.
- Each project admits up to 5 cards at once (`DefaultWorkInProgress`), and a plan holds a slot while it runs. The factory as a whole has no bound on its live sessions that follows the nodes' memory.

What to decide: a node-fit check before a session pod, as the CI spawner has, or a factory-wide bound on live sessions.

## 4. The chain poller re-runs a queued run

At 13:55:28 UTC, the chain poller judged main's run of all three Miniflux projects stalled and asked Forgejo to run it again. Forgejo refused: `status 400: {"message":"workflow is still running"}`.

- The runs were queued, not stalled: fault 2 left no node room for a runner pod.
- The poller's stall bound does not tell a run that waits for a runner from a run that hangs.

## 5. Failed job pods stay for weeks

On 2026-12-03 at 14:32 UTC, 22 failed job pods stood in `forgejo` and `platform`, the oldest 35 days old: `console-oauth`, `push-mirrors`, `forgejo-dump`, `openbao-config` and `signoz-objects`. The last run of every one of these CronJobs succeeded, so a retry took over each time.

- The newest failed `forgejo-dump` pod (12 hours old) shows an S3 upload timeout: `AWS_ERROR_HTTP_RESPONSE_FIRST_BYTE_TIMEOUT`. Its job's retry completed at 02:32 UTC.
- A `console-oauth` pod failed with `curl: (7) Failed to connect to forgejo-http.forgejo.svc.cluster.local port 3000`, probably while Forgejo restarted.
- The CronJobs keep failed pods. A watcher that looks for failing pods sees these old ones as new faults.

## 6. SigNoz's ClickHouse at its memory cap

On 2026-12-03 at about 15:00 UTC, every query that aggregated `k8s.pod.memory.working_set` over its 30 days failed with `MEMORY_LIMIT_EXCEEDED`: "would use 4.81 GiB ..., current RSS: 4.26 GiB, maximum: 4.80 GiB". The server's resident memory stood at 4.3 to 4.5 GiB before the query. Queries over the 5-minute aggregate table in batches of 80 pods passed.

- A dashboard or an alert that reads a month of pod metrics fails the same way.

## 7. No step on a session pod's memory

SigNoz keeps each pod's memory for 30 days (`k8s.pod.memory.working_set`), labelled with the pod's name and the task's namespace, not with the step. The worker's own metrics (`worker.tool.calls`) carry `step` since about 2026-12-01. A join by task and time found the step of only 33 of 804 session pods.

The 33 pods, peak working set in MiB:

| Step | Pods | p50 | p95 | max |
|---|---|---|---|---|
| planner-spec | 10 | 531 | 829 | 829 |
| planner-criteria | 7 | 546 | 687 | 687 |
| repo-map | 6 | 521 | 524 | 524 |
| planner-cards | 6 | 489 | 557 | 557 |
| coding | 4 | 3923 | 4038 | 4038 |

The pod has the step only in its environment (`STEP=planner-cards`), not as a label the collector can copy.

## 8. A checkpoint test that fails at random

On 2026-12-03 at about 15:55 UTC, pull request #2459's test job (run 5239) failed in `cmd/agent-worker`, a package the pull request does not touch: `main_test.go:2107: 1 more checkpoints without a further change`. The same test passed 5 runs of 5 with `-race` on a workstation.

- The test waits for 3 more measured checkpoints after "a merge under way" and expects no new event (`cmd/agent-worker/main_test.go:2098-2108`). One more event came, so the checkpoint loop saw a change the test did not make, or a change of the step before arrived late. Not investigated.

## 9. An alert card for an upgrade that succeeds

At 16:59:44 UTC Flux fired "HelmRelease k8s-infra not settled" on platform, and the factory filed card `t-3fc876d00f59` (case 8089). The upgrade it fired on, infra `87b2144`, succeeded within about a minute: release v10, three agent pods Running. The alert fires while a release upgrades, before it settles.

The CI alert of 15:28 (case 8066, "CI runner pods do not start") was withdrawn on its own once the pods ran again. Whether case 8089 withdraws the same way is not yet seen.

## 10. An image pull that broke off

At about 17:21 UTC, session pod `worker-s-ac94502ffe14` (card `t-6c6143c1a41a`) failed to pull `sf/opencode-worker@sha256:153a46c8...`: "short read: expected 218806138 bytes but got 129937408: unexpected EOF". The kubelet backs off and retries. Four other pods ran the same digest at the time, so the image is whole in the registry. The pull broke off at 124 MiB of a 209 MiB layer, while the roll pulled new images on every node.

## 11. A long queue opens a case per card

From 17:05 to 17:27 UTC, 20 cards of the measure opened `monitor_flag` cases of the flag `queued_over_bound` (miniflux-skill 14, miniflux-none 6). Each card waited in the queue since about 15:05, behind its project's 5 slots and then the pause. The flag fires once a queued card's wait passes its bound (`internal/factoryd/carddigest_flags.go:318-327`), and each case goes to the project agent at rung 1.

- The flag's words say "A card that waits this long in the queue may never get its turn" (`faces_copy.go:2508`). The queue serves resumed cards first, then the oldest, so a card that waits its turn is not starved.
- The new session bound makes long queues normal: the nodes hold a handful of sessions, and a plan files up to 12 cards at once.

## 6, later. What held ClickHouse's memory

ClickHouse wrote 23 log tables about its own work (`system.metric_log`, `text_log`, `part_log`, `query_log` and others), 8.42 GiB on disk, which nobody read. Merging them was most of the server's work: 17,414 of 17,498 merges in one hour were merges of `metric_log` that failed at the memory cap, and each try held memory.

- Infra `6e217c9` removes every system log from the configuration. The server took the new configuration only after its pod was deleted once (fault 15).
- With the logs off but the old tables still there, the restarted server still held 3.3 to 3.7 GiB: 24 merges of the old tables ran, `metric_log` alone 16 of them with 1.24 GiB.
- After the tables were dropped (2026-12-03 22:12 UTC, by `docs/clickhouse-system-logs.md` of the infra repository): 0 merges, 1.12 GiB resident, 8.9 GiB of disk freed. One minute of telemetry still arrived: 9,919 metric samples and 302 log rows.
- The query of fault 6 over 30 days of raw samples (4,098,024 rows) passed, and resident memory stayed at 1.17 GiB.

Not measured yet: the memory after a day of normal load. The reservation (3 GiB) and the limit (6 GiB) wait for that number.

## 15. The operator left ClickHouse running on the old configuration

At 21:53 UTC the Altinity operator wrote the new `config.d` files into its ConfigMaps and logged "Force restart is not required" for host 0-0. Its restart rules list `files/config.d/*.xml: "yes"`. The operator's own pod was replaced in the same release, and its log also shows that it could not query ClickHouse ("FAILED to run query on all hosts"). Which of the two made it skip the restart is not investigated. A ClickHouse that reads a changed file but needs a restart for it runs on the old settings with no sign of it.

## 16. A page of actions/tasks answers at once

factoryd reads `actions/tasks` one page at a time, 50 tasks a page (`ActionTasks` in `internal/factoryd/forgejo.go`). On 2026-12-08 the code repository's first page answered in 0.33 s. The call without `limit` returned all 19,737 tasks in 25.8 s. The 120 s of the fault came from a call without a page.

## 17. A runner restart orphans main's job

Infra `0f39cf3` gave the trusted runner's pod its priority class, which replaced the pod at about 22:01 UTC. Run 5277 of the code repository's main had its job `image-sandbox` on that runner since 21:58. Forgejo showed the job as running until about 22:19 UTC, then failed the run, and run 5285 (the next merge on main) started. So main's chain stood for about 18 minutes. A pull request's `test` job, which runs in its own pod, went on through the restart of Forgejo and of the runner.

## 18. The infra check runs only after the push

The check `factoryd follow check` refused infra main after `0f39cf3`: in three places the line `priorityClassName` stood between a `# pin` marker and its image line. Pushes to infra main go direct, so the check ran after the change was live. The Helm values were valid, and Flux had applied them. Run by hand, the check needs a factoryd binary built from the code repository's main.

Infra `6b07ffe` moves the workflow's steps into `scripts/config-check`. CI runs the script whole. `.githooks/pre-push` runs it on the pushed commit without the one step that reads the store, and a failing commit is not pushed. Tested on the fault above: the hook refused a commit with a marker apart from its image line. The hook takes about 15 s and needs docker with a login at the forge's registry.

## 19. A bucket's size check reads one page of keys

`k8s/platform/athens/bucket.yaml` and `k8s/platform/cronjobs/sessions-bucket.yaml` read a bucket's
size with `aws s3api list-objects-v2 --query 'sum(Contents[].Size)'`. The client pages the listing at
1,000 keys and prints one sum for each page, so the shell holds several numbers, `$((bytes >> 20))`
fails with a syntax error and the job reports a failure in place of a size. The guard therefore
breaks at the size where it starts to matter. Both buckets were under 1,000 keys, so nothing had
shown it: `aisoftwarefactory-gomod` holds 149 MiB.

Fixed in infra `eab2bcc`, with the two new bounds of the growth guard. Each check pipes the sums
through `awk '{s+=$1} END {printf "%.0f\n", s}'`. The format matters: awk's default turns
93,305,157,112 into `9.33052e+10`, which the shell refuses as a number.

The measurement that came with it, on 2026-12-07:

| Bucket | Size | Objects | Bound |
|---|---|---|---|
| `aisoftwarefactory-backups` | 86.9 GiB | 7,935 | 150 GiB |
| `aisoftwarefactory-forgejo` | 450.2 GiB | 42,879 | 600 GiB |
| `aisoftwarefactory-gomod` | 149 MiB | under 1,000 | 50 GiB |
| `aisoftwarefactory-sessions` | under 1 GiB | under 1,000 | 5 GiB |

Of the backups bucket, 70.1 GiB sits under `cnpg/` in 7,893 objects and 16.8 GiB in 14 forge dumps.
Of the forge's own bucket, the image store holds 450.0 GiB in 22,969 objects, `actions_log` 148 MiB
in 19,886, and attachments and avatars 144 KiB together.

## 20. The nightly fails in the hours before the bump routine's slot

Main's nightly `test-race` failed on 2026-12-07 at 03:16 UTC, at code `85226def`, in
`TestABumpRunInFlightHoldsTheNextRun` (`internal/factoryd/bumptrial_test.go:513`). The test takes
its due time from `time.Now()` and asserts that the run's `Until` lies after it. The run started at
03:07 UTC, which is 04:07 in Europe/Berlin, and `Until` came out as `2026-12-07 04:00:00 +0100 CET`,
seven minutes in the past.

`bumpBounds` (`internal/factoryd/bumptrial.go`) sets `Until` to the start plus `bumpDay` of 24 hours,
then moves it to the next cron of the routine minus `bumpEndMargin` of 2 hours when that comes
first. The test's routine carries the cron `0 6 * * 0`, so between 04:00 and 06:00 on a Sunday the
bound lands before the start. The nightly runs at 03:00 UTC, which is 04:00 Berlin, so the test fails
every Sunday and passes on the other six days.

Two things to fix. The test must pin its clock in place of reading `time.Now()`. `bumpBounds` must
not return a bound that lies before its start: a run triggered by hand in the two hours before the
slot would end its waits at once.

## 21. The database backups keep the directory of the cluster's last generation, and three failed unseen

The `cnpg/` prefix of `aisoftwarefactory-backups` holds 70.2 GiB in 7,957 objects, and its oldest
object was written on 2026-10-13, 55 days before the measurement. `k8s/platform/cnpg/objectstore.yaml`
sets `retentionPolicy: 30d`, and the backup runs daily at 02:00.

The window is applied. A full pass over the prefix, every page summed, shows two server directories:
`sf-cluster/sf-cluster-v16`, the cluster's own, 7,761 objects and 68.39 GiB whose oldest base backup
is 20261109, 28 days old, and `sf-cluster/sf-cluster-v15`, 196 objects and 1.84 GiB that the cluster
left behind on its major upgrade. The plugin logs "Applying backup retention policy" every 30
minutes, and it prunes the directory it is configured for, never the one before it. Of the 204
objects older than 30 days, 196 are that directory and 8 are the base backup v16 keeps to reach the
start of its window, which is what a recovery window means.

Three of the 33 `Backup` objects of `sf-cluster` end in `failed` with
`rpc error: code = Unknown desc = exit status 1`: `sf-cluster-daily-20261016020000`,
`sf-cluster-daily-20261020020000` and `sf-cluster-daily-20261105020000`. No card was filed for any of
them. The alert `Job failed` watches a CronJob's run, and a `Backup` is not one.

Both halves are checked nightly from 2026-12-07, by the CronJob `cnpg-backups` of infra `9e94744`:
the store carries one server directory, and its newest base backup is younger than two days, which
three failed nights cannot be. Both checks ran against the live store. The first fails today and
names the directory to delete, so the first card it files asks for that decision. The second passes
against the base backup of 20261207T020000 and fails against a one-hour bound.

`sf-cluster-v15` is deleted, on Sebastian's word, 2026-12-07: 196 objects and 1.84 GiB. The store
holds one server directory again, the current cluster's 7,765 objects and 68.41 GiB, whose newest
base backup is 20261207T020000. Both checks of the nightly job pass against the live store.

Not investigated: what the three failed runs failed on. Their events are long expired.

## 22. A key that may use an alias may not use what the alias points to

The load test's project file sets `model_alias_target: scripted`, so every model class of that
project is served by the `scripted` model, which the fake provider answers. The gateway carries this
to the model proxy when it mints the task's key, at `internal/gateway/litellm.go`: `models` holds the
classes the task may call, `aliases` holds the map from each class to the target. LiteLLM resolves
the alias first and then checks the resolved name against the key's `models` list. `scripted` is not
in that list, so it refuses every call with 403 `key_model_access_denied` and the message "The
requested model 'small' is not available for this API key, or the model name is invalid".

Proved in LiteLLM's own pod against the live deployment, with the fake provider behind `scripted`:

| Key's `models` | `aliases` | Answer |
|---|---|---|
| `["small"]` | `{"small":"scripted"}` | 403 `key_model_access_denied` |
| `["small","scripted"]` | `{"small":"scripted"}` | 200, the fake provider's answer |

No real money was ever at risk: the refusal is the model proxy's own access check, before any
provider sees the call. Only the load test's project sets an alias target today, so no card of a real
project is affected.

The fix is one line of shape: the minted key's `models` list carries the alias targets as well as
the classes.

## 23. A model stop inside the plan track's map step asks no human

The plan track's first step maps the repository. When its session ends without a model answer, the
activity returns an error, "the map session of t-... ended without filing a map: APIError ... (status
403)", so the workflow's `race` sees a failed activity instead of a result. The card's ladders live
after the result: `providerRefused`, the not-started path and the unanswered-session count at
`internal/factoryd/workflow.go:2122`. An activity error reaches none of them. Temporal retries the
activity on its own policy, `MaximumAttempts: 10`, and nothing opens a case.

In the load test's run each of the 12 plan cards burned 9 of those 10 attempts over 45 minutes, held
its work-in-progress slot the whole time and asked no human. The direct track's loop has the ladder
and used it: card `t-2975fde377c8` opened case 9630 `no_answer` after three sessions, 3 minutes into
the run. With `work_in_progress: 12` the 12 stuck plan cards held every slot of the project, so 11 of
the 24 filed cards never started. Their queue reason was true and readable, "work bound 12 of 12",
which is why gate c passed while the board did nothing.

The fix is by construction: the map step returns its stop as a result the workflow can judge, so the
ladder that the direct track already has applies to the plan track too.

## 24. The load test's gates drop every card filed inside the run's first second

`cmd/loadtest/main.go:165` sets `t0: time.Now().UTC()`, and every gate formats it with
`time.RFC3339`, which cuts it to the second, then compares `created_at > t0`. The rows the gates
read carry whole seconds, so a card stamped with the second the run started in is never greater than
the bound, and no gate that bounds itself by t0 sees it.

In the run of 2026-12-07 that was 9 of the 24 cards. Gate g reported "15 of 24 filed cards became
tasks" while all 24 existed in the database within four seconds of the start, and gate d read "15 of
15 cards off" and never judged the 12 plan cards, whose real agent time was 61 to 79 seconds against
the script's 8m50s.

The fix is both halves: the bound is the whole second the run started in,
`time.Now().UTC().Truncate(time.Second)`, and every query takes it inclusively, `created_at >= t0`.
Truncating alone leaves the same row out.

## 25. main's check could not read the infra repository

main's `check` job reads the infra repository's factory tree at `INFRA_COMMIT`, so three tests that
skipped in every run can compare this repository's copies against the tree it ships. The step fetches
the tree with the Actions secrets `REGISTRY_USER` and `REGISTRY_PASSWORD`, which hold factory-admin
and a token of that account. The token was minted with the single scope `write:package`, and git over
HTTPS answers `403 Forbidden` to a token without `read:repository`. The account is an owner of the
repository; the token was not allowed to read it.

So main's check failed from the first commit that carried the step: `149e5197`, `2504e151` and
`b76cda13`, each with `remote: Forbidden` and `fatal: ... error: 403` in the job's log, and every
image job skipped behind it. The pull requests stayed green, because the step runs in main's check
alone.

The token now carries `write:package` and `read:repository`, proved against the live forge: a
`git ls-remote` of the infra repository with it returns main's head. `scripts/seed-secrets.sh` mints
it with both scopes and re-mints a token that lacks either, so a re-seed cannot bring the old one
back. What is not reduced: the scope reads every repository of the forge, because it belongs to an
admin account, which is the same account whose token already pushes every image.

## 26. The infra checkout stood inside the module

With the token fixed, main's check ran the suite and two tests failed, both because the step put the
infra repository's tree in `infra/` beside the code, inside this module:

- `infra/scripts/model-tiers/samples` `TestGetMakesAnEntryRecent`: `go test ./...` walked into the
  infra repository's own Go packages. They are not this module's and do not pass here.
- `internal/reproducible` `TestRunnerWarmCacheHoldsNoTestResultsAndNoSource`: it reads the
  repository's top-level directories that hold a Go file and wants exactly those among
  `Dockerfile.runner`'s warm-step mounts, so the new tree made it demand one more mount.

The checkout lies in `.infra` from pull request #2528. The go tool skips a directory whose name
starts with a dot, and `goTrees` in that test skips one as well, while `tar -c .` still carries it
into the tests' container. `.dockerignore` names it too, so the order of the image build and the
checkout cannot matter. Proved with the whole infra tree at `.infra`, its own `lru_test.go`
included: `go list ./...` finds no package in it, `internal/reproducible` passes, and the three
tests read `.infra/factory`.

## 27. The load test refused to start after its project had one chat

The driver's preconditions refuse a run while a card of an earlier run is open, and the query counted
every task of the project. A project's chat task is open for as long as the project lives, so from the
moment yesterday's run created `t-chat-loadtest-2026-12`, every later run stopped with "cards of
loadtest/loadtest are open from an earlier run: t-chat-loadtest-2026-12 running: close them first".
Closing it is not an answer: the project agent's chat is not a leftover.

Only a card counts now, `kind = 'agent'`, and the dry run reads PASS again.

## 28. A pull request's head read on the wrong fork

Reconcile reads the head of a card's open pull request to answer one question: is this head an interim
commit, which no gate may judge, approve or merge. It read it on the agent's fork, `factory-agent/<name>`,
because that is where a card's own work sits. A pull request the factory opens itself does not: the
template update pushes from `factory-projects`' fork. So the read answered 404 and the card failed at
once, its whole life two seconds long.

Measured on 2026-12-08: of 36 template-update cards since 2026-10-13, 26 failed and 9 are done. Only
today's failure carries a reason in the record, `reconcile: GET ...: forgejo: not found`; the other 25
ended before a reason was recorded, which is its own fault and why this took a live run to see. The
card today was the template update of `loadtest/loadtest`, filed because the infra push of the
template's revert moved the shipped template.

A pull request names the repository that holds its head, and that is where the interim check reads
now, with the agent's fork as the fallback a card's own work uses. A test holds both paths.
