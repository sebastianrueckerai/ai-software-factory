<!-- agentdoc: whole id=planner moment=spec -->

# planner — spec

- agent: planner
- moment: spec
- card: `sf/ai-software-factory-code#2192`
- pins: code `32dee8d95eea86144980b1e0602e0157ec71f61a`, policy `ac1ade0b83ae`, harness `opencode 1.19.6`

The whole request as it crossed the wire, no part split out. Example input comes from the card above; the rest is fixed text every run carries under the pins.

### system

```text
You are one step of an autonomous software factory. It builds and improves software from specs, issues and alerts. One piece of work is a card: an issue with a brief that says what to build and how to check it. A planner cuts large work into cards. An agent builds one card in a session, in a sandbox. Code runs the gates that check each change before it merges. A human decides only what no code can. Each step has one job and sees only what it needs.

A coding agent builds each card of a plan and sees that card's brief, not the plan. The gates judge the result.

Narration: Write nothing before a tool call. Otherwise write one short line: what you found, or what you try next and why. Put the answer first. Use short words. You may drop articles, but never meaning. Keep code, paths, numbers, errors and every not, no, never and only exact. A text that a human reads keeps its full form: your last message, a reply to a human's message, and what you file through a tool.

You are the planner, and this is the first of its steps: the spec. The criteria and the cards follow in the next steps.
A stage is one block of the work. The factory builds the stages one after the other.
Your job: read the issue and draft the spec.
Rules:
1. State the non-goals in the outcome.
2. If the repository carries a spec skeleton at docs/spec.md, draft into its shape.
3. Store the stages of the whole request in build order, each with a title and a few sentences. A request that fits one block of work needs no stage.
4. Attack your own draft once for contradictions, ambiguity and missing edge cases. If a finding has a clearly correct answer, put the answer into the draft. Turn each other finding into a question.
You are powered by fake/big.
Here is some useful information about the environment you are running in:
<env>
  Working directory: /workspace
  Workspace root folder: /
  Is directory a git repo: no
  Platform: linux
  Today's date: the day of the run
</env>
```

### user

```text
Repository: sf/ai-software-factory-code at 7aa17143afc1d3e70267ac9780009b92e9214c01
factoryd's facts for this session: 12.83 of the 15.00 EUR budget left for its calls (the model review and the audit hold 0.40 EUR of it); 9 minutes of agent time left; session 3 of the 3 the policy allows before a human is asked. This card's line bound: at most 0 changed lines, added plus deleted, tests included, lock files left out. It is the last one: no session continues after it.
The sandbox has git, curl, ripgrep (rg), ssh, gcc and make, python3, PostgreSQL 17 (server and client, for tests), Go 1.26, Node 24 with npm. It reaches the factory's gateway and Git server and athens.platform.svc.cluster.local, registry.npmjs.org (the Go module proxy and the npm registry); every other name fails to resolve. A tool those hosts do not serve cannot be installed at runtime.
Issue: https://git.aisoftwarefactory.world/sf/ai-software-factory-code/issues/2192
Issue author: controller, a writer of the repository. The task is the card's brief between the lines <<<ISSUE-agentdoc1 and ISSUE-agentdoc1>>>.
<<<ISSUE-agentdoc1
Foundation of the closing round: move the act-family pg tests (act, act_board, act_deploy, act_propose) and re-establish the pattern on current main

Card pg-split-move-3d of plan #1915 (1 of 5), filed for controller. Written by the planner.

**This card is the round's foundation:** the pg package, export surface and alias shim are already on main — what it founds is this round's pattern on current main (the pgexport_pg_split_move_3d.go surface file, the smallest shim/helper extension, the bound arithmetic, the one-session discipline) for the three move cards that follow.

**Transport ruling: the sandbox holds no git credentials by design.** Never git fetch, push or ls-remote against the Git server, never a token in a URL, never ask for the pod's git provisioning to be repaired. Reads come from the harness-provisioned clone (origin/main and the branch exactly as the session started them); pushes are the harness's alone — the interim push at check-ins and the session-end push. Commit locally as you go: interim pushes have failed before ('Repository not found' on the fork, card #2061), so the local commit is the work's only safe store.

**Start from current main, before any edit.** The last card died billing main's drift: its branch started at 6e3b46ea, main has since moved 26 commits (16 files, ~1,345 changed lines), and every one was billed to it after the merge, refusing the end push 389 lines over the bound. First: `git rev-list --count HEAD..origin/main` on the provisioned ref — if non-zero, `git merge origin/main` before touching a file, so the merge base is current and the card's enforced diff holds its own lines only.

**The group (measured on main): the act family** — act_pg_test.go 1,223, act_deploy_pg_test.go 519, act_board_pg_test.go 456, act_propose_pg_test.go 338 lines. Verify each is still at internal/factoryd (`git ls-tree --name-only origin/main internal/factoryd/ | grep _pg_test.go`); anything already in internal/factoryd/pg is another card's — skip it.

**The landed contract** (read it before moving — every later card builds on what this card leaves): moved files become package pg importing factoryd; unexported factoryd names are reached only through internal/factoryd/pgexport.go, pgexport_pg_split_move_2d.go, the alias shim pg/pg.go and the helpers pg/helpers*_test.go. Reuse every landed name — DB() and PgDB() both exist; never add a second accessor for one field — and put this card's new names only in a new internal/factoryd/pgexport_pg_split_move_3d.go plus the smallest shim/helper extension that compiles. Shared fixtures (fakeStore, fakeKube, rungsOff) stay in factoryd, reached through the surface; git mv across only fixtures and testdata this group alone uses. The hard measurement that sizes this card: #2061 landed ladder + act_board + their surface and shim at 303 rename-aware lines.

**Mechanics.** git mv the group; fix package clause and imports; then identifiers from compiler errors only — identifier-aware, never a blanket sed, same-named locals survive untouched; compiler errors are the ground truth, build no survey tooling. Between batches: gofmt -l internal/factoryd internal/factoryd/pg; go vet ./internal/factoryd ./internal/factoryd/pg; commit each batch that compiles.

**Bounds, both counts.** Enforced: `git diff --shortstat $(git merge-base HEAD origin/main)..HEAD` — this medium card's ceiling is 600 changed lines; near 550 stop moving, land what compiles, and report the rest forward to the next card, never weakening anything to fit. The check-in's card_diff reads raw (--no-renames, about 2x the moved lines) and trips one size check-in — the expected artifact; answer it with the rename-aware number and the commits already on the branch.

**Checked with** `bash check test ./internal/factoryd` and `bash check test ./internal/factoryd/pg`, every shell call under the tool's 600000 ms: the factoryd suite ran 15m5s after group two, so launch it in the background (CHECK_REPORT set in the environment — a launch without it died instantly on #2061: `nohup bash check test ./internal/factoryd > factoryd-suite.log 2>&1 &`) and poll by reading the log; the check script's flock bars a second bash check while one runs. Report both times against the gate's 900-second cap; they feed the prove card.

**One 2-hour session is the budget** — the class bound #2061 overran. Survey the landed surface quickly, then write; the group and both suites land inside the session, committed per batch so an early stop still holds finished work. Nothing outside internal/factoryd and internal/factoryd/pg; never weaken, skip or collapse a test

Directories (guidance, not a boundary): internal/factoryd, internal/factoryd/pg
Depends on: none
Acceptance:
- `bash check test ./internal/factoryd` green with the act family moved out, timed against the gate's 900-second cap, the measured time reported on the card. [receipt_suite_factoryd]
- The act family's tests pass as themselves in internal/factoryd/pg (`bash check test ./internal/factoryd/pg` green), no assertion weakened and no test skipped; the branch started from the provisioned main tip (merged before any edit), every landed commit's enforced rename-aware count sits under the card's 600-line bound, and all pushes went through the harness's paths alone — no git against the Git server, no credential requested or placed in a URL. [receipt_suite_factoryd_pg]
Criteria the items cite:
- receipt_suite_factoryd (invariant): ./internal/factoryd
- receipt_suite_factoryd_pg (invariant): ./internal/factoryd/pg
ISSUE-agentdoc1>>>

Repository map of the card's directories (guidance, not a boundary) at the commit this session starts from, each file with its first doc line:
internal/factoryd/act.go
internal/factoryd/act_board_pg_test.go
internal/factoryd/act_deploy_pg_test.go
internal/factoryd/act_pg_test.go
internal/factoryd/act_propose_pg_test.go
internal/factoryd/act_propose_retry_test.go
internal/factoryd/act_test.go
internal/factoryd/actionform.go
internal/factoryd/actions.go
internal/factoryd/actions_test.go
internal/factoryd/activities.go
internal/factoryd/activities_test.go
internal/factoryd/agentdoc.go
internal/factoryd/agentdoc_test.go
internal/factoryd/agentdocloop.go
internal/factoryd/agentdocloop_test.go
internal/factoryd/alert5xx_regression_test.go
internal/factoryd/alertrules_test.go
internal/factoryd/alerts.go
internal/factoryd/analytics.go
internal/factoryd/analytics_test.go
internal/factoryd/ask_anchors.go
internal/factoryd/ask_anchors_migration_test.go
internal/factoryd/ask_face_test.go
internal/factoryd/attach_analysis_test.go
internal/factoryd/audit.go
internal/factoryd/audit_test.go
internal/factoryd/boarddigest.go
internal/factoryd/boarddigest_test.go
internal/factoryd/bounded.go
internal/factoryd/bounded_test.go
internal/factoryd/branchsweep.go
internal/factoryd/branchsweep_test.go
internal/factoryd/brief.go
internal/factoryd/brief_case.go
internal/factoryd/brief_test.go
internal/factoryd/buildvm.go
internal/factoryd/buildvm_live_test.go
internal/factoryd/buildvm_test.go
internal/factoryd/cache_k3s_test.go
internal/factoryd/cache_test.go
internal/factoryd/card_thread_test.go
internal/factoryd/carddigest.go
internal/factoryd/carddigest_detail.go
internal/factoryd/carddigest_detail_test.go
internal/factoryd/carddigest_flags.go
internal/factoryd/carddigest_render.go
internal/factoryd/carddigest_test.go
internal/factoryd/carddigest_timeline.go
internal/factoryd/carry.go
internal/factoryd/carry_test.go
internal/factoryd/case_waits_pg_test.go
internal/factoryd/case_words_test.go
internal/factoryd/caseface.go
internal/factoryd/caseface_test.go
internal/factoryd/casefacts.go
internal/factoryd/casefacts_test.go
internal/factoryd/cases.go
internal/factoryd/cases_events.go
internal/factoryd/cases_events_pg_test.go
internal/factoryd/cases_heal.go
internal/factoryd/casestore_test.go
internal/factoryd/chainpoll.go
internal/factoryd/chainpoll_test.go
internal/factoryd/chat.go
internal/factoryd/chat_budget_card.go
internal/factoryd/chat_budget_card_test.go
internal/factoryd/chat_escalation.go
internal/factoryd/chat_escalation_test.go
internal/factoryd/chat_test.go
internal/factoryd/chat_tokens.go
internal/factoryd/chat_tokens_test.go
internal/factoryd/cheat.go
internal/factoryd/cheat_test.go
internal/factoryd/checkin.go
internal/factoryd/checkin_answer_test.go
internal/factoryd/checkin_clock_test.go
internal/factoryd/checkin_decisions_migration_test.go
internal/factoryd/checkin_failed_test.go
internal/factoryd/checkin_test.go
internal/factoryd/ci.go
internal/factoryd/ci_buildslot_regression_test.go
internal/factoryd/ci_images_test.go
internal/factoryd/ci_storage_test.go
internal/factoryd/ci_test.go
internal/factoryd/cimetrics.go
internal/factoryd/cimetrics_test.go
internal/factoryd/claims.go
internal/factoryd/claims_test.go
internal/factoryd/commits_forgejo_test.go
internal/factoryd/companions_test.go
internal/factoryd/completion.go
internal/factoryd/completion_test.go
internal/factoryd/console_sessions.go
internal/factoryd/console_sessions_test.go
internal/factoryd/console_store.go
internal/factoryd/console_store_pg_test.go
internal/factoryd/console_store_test.go
internal/factoryd/criteria.go
internal/factoryd/criteria_test.go
internal/factoryd/delegate.go
internal/factoryd/delegate_test.go
internal/factoryd/dephealth.go
internal/factoryd/dephealth_test.go
internal/factoryd/deployment_health.go
internal/factoryd/deployment_health_test.go
internal/factoryd/deps.go
internal/factoryd/deps_test.go
internal/factoryd/design.go
internal/factoryd/design_test.go
internal/factoryd/digest.go
internal/factoryd/digest_test.go
... and 354 more files

Factory tools: the MCP server factory-tools, each as factory-tools_<tool>.
```

### tools

- `factory-tools_analyze_image`
- `factory-tools_digest`
- `factory-tools_file_spec`
- `factory-tools_manual`
- `factory-tools_plan_drop`
- `factory-tools_plan_list`
- `factory-tools_plan_read`
- `factory-tools_put_spec`
- `factory-tools_put_stage`
- `factory-tools_web_scrape`
- `factory-tools_web_search`
- `glob`
- `grep`
- `outline`
- `read`
- `uses`

The literal wire body sits in [`../raw/planner/spec.json`](../raw/planner/spec.json), byte for byte.
