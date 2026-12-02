# Code map: the measure

**Status:** the tools are live since 2026-12-02 (code `main` at `3dba261`). The four arms of [the spec's section 8](code-map-spec-2026-12-01.md) are not measured yet. Plan: [plans/2026-12-01-code-map.md](plans/2026-12-01-code-map.md), Task 10.

## Before

No table can be recorded for the arm "Before".

- The planner steps `planner-spec` and `planner-cards` have no finished session in production. The last plan session ran on 2026-11-24, and the split into planner steps landed on 2026-11-28.
- No table of the database stores a session's step. The `read` arguments of a session are only in its transcript in the store, under `sessions/<task>/<session>.jsonl`.
- `worker.tool.calls` carries the step from `3dba261` on, so the sessions after the deploy can be counted by step.

The measure therefore compares the arms among sessions that all run after the deploy: "Tools" against "Skill" against "Both", and against sessions with neither when the profile lines are removed for one run of 10.

## Checks after the deploy

| Check | Result |
|---|---|
| `FACTORY_COMMIT` of the live factoryd | `3dba261` |
| `codemap -tar outline internal/codemap` in the factoryd pod, on the tarball of `main` (7.0 MB), one core | A result. The pod's memory peak was 219 MB of 512 MB. No kill, no restart. |
| `codemap outline` and `codemap uses` in the live worker image, in a pod | Both gave a result. The binary has 7.9 MB. |

## Open

1. Run 10 sessions per step and arm, as Task 10 says.
2. Read the chat's `outline` and `uses` calls over 10 turns that read code.
3. Read factoryd's CPU throttling while the chat runs `outline`. The pod has a limit of 500m.
