# The card flow

The card's life through the factory, generated from the code: the spec process's enabled stages in their order, the board's columns and their states, the two gates. The words are the generator's tables; the topology is the code's own lists, and a shape the code grows that the generator cannot word refuses loudly. That refusal is the one case a free hand may answer, and its card files on the drift.

The stage table links down to the agent pages, and each agent page links its whole-request files.

<!-- card-flow:begin -->
```mermaid
flowchart TD
    stage_screening["the intake screen reads an outsider issue before any session runs"]
    stage_screening -->|"the findings open a card in Needs you"| next_screening
    stage_policy["the policy step reads the change against the project's rules"]
    stage_policy -->|"the card fails"| next_policy
    stage_migration["the migration step finds schema moves before review"]
    stage_migration -->|"the findings open a card in Needs you"| next_migration
    stage_reproduction["a session tries to reproduce the issue before code moves"]
    stage_reproduction -->|"the findings go to the next session, which continues"| next_reproduction
    stage_checks["the checks stage runs the repository's own checks on the card's head"]
    stage_checks -->|"the findings go to the next session, which continues"| next_checks
    stage_review["the review model judges the diff against the brief"]
    stage_review -->|"the findings go to the next session, which continues"| next_review
    stage_audit["the audit step reads the reviewed head for a fixed security checklist"]
    stage_audit -->|"the findings open a card in Needs you"| next_audit
    stage_approval["the approval stage holds the merge for the human"]
    stage_approval -->|"the findings open a card in Needs you"| next_approval
    stage_merge["the merge queue folds the card into main, one pull request at a time"]
    stage_merge -->|"the findings open a card in Needs you"| next_merge
    next_screening --> stage_policy
    next_policy --> stage_migration
    next_migration --> stage_reproduction
    next_reproduction --> stage_checks
    next_checks --> stage_review
    next_review --> stage_audit
    next_audit --> stage_approval
    next_approval --> stage_merge
    gate_checkin{"the check-in gate closes a session's turn: its supervisor judges the session's own report over the card's facts"}
    gate_checkin --> stage_checks
    gate_criteria{"the criteria gate runs the tests a card carries on its head, and on the integration card every criterion's test and the prover's tests, blind, and its verdict alone opens or keeps them"}
    stage_merge -.->|"a plan closes when its criteria gate says so"| gate_criteria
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
| merge | the merge queue folds the card into main, one pull request at a time | — |

Regenerated at the code repository's root by `go run ./cmd/agentdoc -out <design repo>/docs/agents -flow <design repo>/docs/card-flow.md -policy <infra repo>/factory -opencode <pinned opencode>`; no LLM runs.
<!-- card-flow:end -->
