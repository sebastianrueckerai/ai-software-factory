# Round 23: the stage ghost's look (condensed form)

## What the round designs

One detail of the board: the ghost of a stage of a plan that is built in stages. A stage ahead stands in Queued ("Stage 2 of 3 · title", its summary, the foot "not planned yet · plan"), a building stage in In progress, a done stage in Done. Round 22 found that these ghosts reuse the routine ghost's face (C16, C46) so fully that the primary critic read them as routines at a glance. The round designs the smallest change that makes a stage ghost read as a stage of its plan.

Owner's words: "I want to see the whole plan on the board but it should not add detail that is not there yet."

## Fixed

- The routine ghost (C16, C46), the card's foot, the plan chip, the theme tokens, the contrast floor, the phone rule.
- A ghost holds no button. The text of the stage ghost stays as built.
- Nothing shipped changes: candidate A is the shipped look.

## Questions

1. Which cue makes a stage ghost read as a stage of its plan, not as a routine, at a glance?
2. Does the cue add detail that is not there yet, or read as a real card?
3. Does it hold in both themes at 1440 px and at 390 px?

## Candidates (built in the real board, no image generated)

| Id | Change | Patch |
|---|---|---|
| A | as built | none |
| B | three pips before the title that show the stage's place (▰▱▱) | [B.patch](patches/B.patch) |
| C | a solid 3 px left edge in the cyan accent | [C.patch](patches/C.patch) |
| D | a 2 px dotted border against the routine's dashes | [D.patch](patches/D.patch) |
| E | the place as a tab in the top right corner ("2/3") | [E.patch](patches/E.patch) |

Fix loop (two carried): C2 is C with the edge in the text colour, because cyan is the running state's edge on this board. E2 is E as an outlined tab without fill. Patches: [C2.patch](patches/C2.patch), [E2.patch](patches/E2.patch). A connector between a ghost and its plan card was dropped: the ghost and the plan card stand in different columns.

## Fixture

The lab scene `stages` (`stagesScene` in internal/console/lab_test.go), the same as round 22: plan #640 with its solid card, one done stage, one building stage, one stage ahead, four routine ghosts. Code: branch `plan-stages` at 64b6ce1e4, candidates on the local branch `ghost-round`. Shots at 1440 px (board 1440x1900 and a columns crop) and at 390 px, both themes.

## Limits

At most 5 candidates, 2 carried into one fix loop, two critics (Gemini 2.5 Pro and GLM-5V), at most two loops, 3 USD, 75 minutes.
