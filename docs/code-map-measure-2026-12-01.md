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

## The switch for an arm

A project file changes one step for that project with the key `steps`. The profiles in the code stay as they are.

```yaml
steps:
  coding-card: {remove_tools: [outline, uses]}
  planner-spec: {add_skills: [planner/code-reading]}
```

- `remove_tools` takes built-in tools away. A project cannot add a tool to a step.
- `add_skills` and `remove_skills` change the skills that the `guide` tool lists.
- `factoryd config check` refuses a step, a tool or a skill that the catalog does not hold.
- A planner step gets the `guide` tool only after the class `planner` in `policy.yaml` lists `guide`.

## The measurement project (proposal, not started)

**Proposal:** fork Miniflux, a feed reader in Go, and let the factory add the same features to it once per arm.

Why Miniflux, as read at its commit `59394d2` of 2026-12-01:

| Fact | Value |
|---|---|
| Licence | Apache 2.0 |
| Go code without tests | 46,526 lines in 349 files |
| Packages | 89 |
| `go vet ./...` | 6 s |
| `go test ./...` | 3 s, 62 packages pass, no database needed |
| Layers | migrations, storage, model, validator, API, UI handlers, templates, 24 locale files, command line |

The size is about a quarter of the factory's own Go code (197,614 lines), so an agent cannot read it whole, and a card stays small. A new project that starts empty would not test the tools: for its first plans there is nothing to outline.

**Arms.** Three, one repository each, all cut from the same commit: `none` (no tools, no skill), `tools`, and `tools+skill`. The arm "skill alone" is left out: the open question is whether the skill stays next to the tools, and each arm costs a full run.

**Work.** The same four specs go to each repository. Each one crosses the layers, so each makes a plan of about 4 to 6 cards:

1. A private note on an entry: migration, storage, model, API, the entry page, search.
2. Labels on feeds, many per feed: migration, storage, API, feed pages, the OPML import and export.
3. API keys with a read-only scope: migration, storage, the API's middleware, the settings page.
4. A statistics page per feed (entries per week, share read): storage queries, API, a new page.

That gives 4 sessions of `planner-spec`, 4 of `planner-cards` and about 20 of `coding-card` per arm, not the 10 per step of the spec. 12 plans and about 60 cards are the run. More specs raise the count.

**Reading.** Per arm and step: median input tokens, median count of `read` calls, cards that pass their checks on the first try, and cards done. `worker.tool.calls` carries the step.

**Limits.**

- The models know Miniflux from their training, so they need less reading than on private code. The comparison between the arms still holds, because every arm has the same advantage.
- Four planner sessions per arm show only a large difference.
- A string for the UI must go into all 24 locale files, so a part of each UI card's tokens is the same in every arm.
- Not checked: that a project with no deploy registers, and that the storage tests, which need PostgreSQL, run in the sandbox. The specs can stay with the tests that need no database.
- The cost of 60 cards is not estimated. The project's month cap bounds it.

## Open

1. Run 10 sessions per step and arm, as Task 10 says.
2. Read the chat's `outline` and `uses` calls over 10 turns that read code.
3. Read factoryd's CPU throttling while the chat runs `outline`. The pod has a limit of 500m.
