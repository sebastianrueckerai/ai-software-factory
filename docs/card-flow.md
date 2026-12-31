# The card flow

The card's life through the factory, generated from the code: where a card comes from, the spec process's enabled stages in their order, what a card waits for before a start, before a merge and on an answer, a stage's branch, the path of a red main, the board's columns and their states, and the two gates. The words are the generator's tables; the topology is the code's own lists, and a shape the code grows that the generator cannot word refuses loudly. That refusal is the one case a free hand may answer, and its card files on the drift.

The stage table links down to the agent pages, and each agent page links its whole-request files.

<!-- card-flow:begin -->
```mermaid
flowchart TD
    stage_screening["the intake screen reads an outsider issue before any session runs"]
    stage_screening -.->|"findings: Needs you"| state_waiting_human
    stage_policy["the policy step reads the change against the project's rules"]
    stage_policy -.->|"findings: card fails"| state_failed
    stage_migration["the migration step finds schema moves before review"]
    stage_migration -.->|"findings: Needs you"| state_waiting_human
    stage_reproduction["a session tries to reproduce the issue before code moves"]
    stage_reproduction -.->|"findings: next session"| session
    stage_checks["the checks stage runs the repository's own checks on the card's head"]
    stage_checks -.->|"findings: next session"| session
    stage_review["the review model judges the diff against the brief"]
    stage_review -.->|"findings: next session"| session
    stage_audit["the audit step reads the reviewed head for a fixed security checklist"]
    stage_audit -.->|"findings: Needs you"| state_waiting_human
    stage_approval["the approval stage holds the merge for the human"]
    stage_approval -.->|"findings: Needs you"| state_waiting_human
    stage_merge["the merge queue merges the card, one pull request at a time"]
    stage_merge -.->|"findings: Needs you"| state_waiting_human
    stage_screening --> stage_policy
    stage_policy --> stage_migration
    stage_migration --> stage_reproduction
    stage_reproduction --> stage_checks
    stage_checks --> stage_review
    stage_review --> stage_audit
    stage_audit --> stage_approval
    stage_approval --> stage_merge
    gate_checkin{"the check-in gate closes a session's turn: its supervisor judges the session's own report over the card's facts"}
    gate_checkin --> stage_checks
    gate_criteria{"the criteria gate runs the tests a card carries on its head, and on the integration card every criterion's test and the prover's tests, blind, and its verdict alone opens or keeps them"}
    stage_merge -.->|"a plan closes when its criteria gate says so"| gate_criteria
    start["queued: the card waits for its start"]
    session["an agent session"]
    start --> session
    session --> gate_checkin
    src_issue["a human's issue: webhook, api"]
    src_issue --> start
    src_plan["a plan's cards: plan, architect, rework, successor"]
    src_plan --> start
    src_agent["filed by an agent: delegate, tool_request"]
    src_agent --> start
    src_factory["the factory's watch and routines: alert, routine, canary, image_removal, bump"]
    src_factory --> start
    src_mainfix["repair of a red main: mainfix"]
    src_mainfix --> start
    src_repair["other repairs: chain-repair, group-revert"]
    src_repair --> start
    src_pull["a pull request the factory opens: revert, github-sync, schema-copy, template-update, rules-switch"]
    src_pull --> stage_checks
    src_nosession["no agent session: roll, part"]
    src_nosession --> stage_merge
    src_human["asks a human: still-red, rerun, chain-stall, chat, chat_budget, month_cap, provider_freeze, provider_outage, platform_deaths, answer-repair, read-gate, rules-stuck, config, production-held, roll-refused, roll-failed"]
    src_human --> state_waiting_human
    src_report["read-only report sessions: screening, prover, sizing"]
    src_report --> session
    subgraph waits_start["Waits before a start"]
        wait_start_0["waiting-deps: waits for the cards it depends on, until each is merged"]
        wait_start_1["waiting-image: waits for its sandbox image to be built and pinned"]
        wait_start_2["no issue yet"]
        wait_start_3["waits on #N"]
        wait_start_4["waits on #N, the plan, which failed: the plan's card asks"]
        wait_start_5["waits on #N, the plan: its new revision is not filed yet"]
        wait_start_6["waits on #N, the plan: the factory could not read its record and tries again each minute"]
        wait_start_7["waits for the revision of plan #N"]
        wait_start_8["project month cap"]
        wait_start_9["update budget"]
        wait_start_10["work bound N of M"]
        wait_start_11["resumed: work bound N of M"]
    end
    waits_start -.-> start
    subgraph waits_both["Waits before a start or a merge"]
        wait_both_0["waits for a node: room on the nodes"]
        wait_both_1["waits for the update of a part"]
        wait_both_2["waits on main, which is red"]
        wait_both_3["on hold until #N is merged or done"]
    end
    waits_both -.-> start
    waits_both -.-> stage_merge
    subgraph waits_merge["Waits before a merge"]
        wait_merge_0["waits on #N, the plan, which closed: the card stops"]
        wait_merge_1["waits for its turn to merge"]
        wait_merge_2["waits for plan #N to close on main: merge.groups is one_at_a_time"]
    end
    waits_merge -.-> stage_merge
    subgraph waits_answer["Waits on an answer"]
        wait_answer_0["waiting-agent: waits for the factory agent's judgment before a human is asked"]
        wait_answer_1["waiting-human: waits on a human: an answer, an approval or a decision"]
        wait_answer_2["waiting-poster: waits on its poster's information"]
        wait_answer_3["waits on the model provider: an outage or a freeze"]
    end
    waits_answer -.-> session
    waits_answer -.-> stage_approval
    subgraph waits_stage["Waits after a merge into a stage"]
        wait_stage_0["waits for its stage's merge into main"]
    end
    waits_stage -.-> branch_stage
    branch_stage["a plan's stage branch stage-{plan}-r{revision}"]
    branch_main["main"]
    salvage["the work is kept on salvage/{plan}"]
    stage_merge -->|"a stage card, no human"| branch_stage
    stage_merge -->|"a card outside a plan"| branch_main
    branch_stage -->|"the integration card, once"| branch_main
    branch_stage -.->|"the plan closes: its cards stop"| salvage
    red_pause["failed jobs run again once. The merge queue stays paused until a push run of main is green."]
    branch_main -->|"a push run is red"| red_pause
    red_pause -->|"red again: one repair card"| src_mainfix
    red_pause -->|"main is green: the queue goes on"| stage_merge
    src_mainfix -.->|"may take a card off main: revert_card"| branch_main
    src_mainfix -.->|"main stays red: still-red"| state_waiting_human
    subgraph board_needs_you["Needs you"]
        state_waiting_human["waiting-human"]
        state_waiting_poster["waiting-poster"]
    end
    subgraph board_queued["Queued"]
        state_queued["queued"]
        state_waiting_deps["waiting-deps"]
        state_waiting_image["waiting-image"]
    end
    subgraph board_in_progress["In progress"]
        state_closing["closing"]
        state_in_review["in-review"]
        state_merged["merged"]
        state_running["running"]
        state_waiting_agent["waiting-agent"]
    end
    subgraph board_done["Done"]
        state_closed["closed"]
        state_done["done"]
        state_failed["failed"]
    end
```

| stage | its words in the flow | the agent page that runs it |
|---|---|---|
| screening | the intake screen reads an outsider issue before any session runs | [screening](agents/screening.md) |
| policy | the policy step reads the change against the project's rules | — |
| migration | the migration step finds schema moves before review | — |
| reproduction | a session tries to reproduce the issue before code moves | — |
| checks | the checks stage runs the repository's own checks on the card's head | — |
| review | the review model judges the diff against the brief | [model-review](agents/model-review.md) |
| audit | the audit step reads the reviewed head for a fixed security checklist | [security-audit](agents/security-audit.md) |
| approval | the approval stage holds the merge for the human | — |
| merge | the merge queue merges the card, one pull request at a time | — |

Regenerated at the code repository's root by `go run ./cmd/agentdoc -out <design repo>/docs/agents -flow <design repo>/docs/card-flow.md -policy <infra repo>/factory -opencode <pinned opencode>`; no LLM runs.
<!-- card-flow:end -->
