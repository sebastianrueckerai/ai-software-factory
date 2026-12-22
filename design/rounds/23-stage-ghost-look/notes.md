# Round 23 notes: the stage ghost's look

Provisional: Sebastian's pick overrides it.

## Recommendation

C2: every stage ghost gets a solid 3 px left edge in the text colour. The box stays dashed on its other three sides, the text stays as built. Patch: [patches/C2.patch](patches/C2.patch) (CSS only, `.card.ghost[data-stage]`).

Runner-up: E, the corner tab with the place ("2/3") on a filled `--btn-line` ground ([patches/E.patch](patches/E.patch)). It is the only candidate that states the sequence, and GLM ranked it first in loop 1. Its outlined form E2 scored lower in loop 2, so a tab should keep the fill.

## Scores

Loop 1 (five candidates, all four sheets), score 1 to 10 for "reads as a stage of its plan at a glance":

| Candidate | Gemini | GLM |
|---|---|---|
| A as built | 2 | 2 |
| B pips | 4 | 6 |
| C cyan edge | 9 | 8 |
| D dotted | 3 | 3 |
| E corner tab | 7 | 9 |

Ranks: Gemini C, E, B, D, A. GLM E, C, B, D, A. Both put A last and B and D below C and E. They split on the first place.

Loop 2 (A, C2, E2):

| Candidate | Gemini | GLM |
|---|---|---|
| A | 2 | 2 |
| C2 | 8 | 9 |
| E2 | 5 | 7 |

Both pick C2 over E2 and both say A is not good enough: it forces a read of every dashed card.

## Where the critics disagreed

- Loop 1 first place: Gemini C, GLM E.
- Loop 2 tweak for C2: Gemini wants the edge muted, GLM wants more left padding.

## Claims overruled after checking the pixels

- Gemini, loop 1: C's cyan edge "matches the colour of the parent plan card". The cyan edge on the board is the running state's (`box-shadow: inset 2px 0 0 var(--st-running)`), worn by every running card. A stage ahead with a cyan edge would say "running". C2 takes the text colour.
- GLM, loop 1: D's dots "nearly disappear" in the light theme. In light they are the strongest of the five. The real flaw of D is that it only says "different", not "of a plan".
- GLM, loop 1: C looks "slightly less salient in light". It is as salient in light as in dark.
- Gemini, loop 2: mute the edge. My first C2 used `--text-muted` and the edge was hard to see on the dark ground at 1x, so the shipped C2 uses `--text`. Gemini's concern, that a bright edge draws the eye to a preview, is real but small: the edge is 3 px beside faint text.
- GLM, loop 2: add left padding. At 1x the text sits clear of the edge in both themes, so no change.
- Gemini, loop 1: "increase the edge from 2 px to 4 px". The edge was 3 px.
- Both, loop 1: B reads as dashes or a divider. True at 1x: the pips render as short bars, so B drops.

## Findings that stand

- The tab (E, E2) repeats "Stage 2 of 3" from the title. It adds a second statement of one fact. It also pushes the title to three lines in the narrow columns.
- C2 is the smaller change and needs no Go change. B and E need `N` and `Of` on `stageFoot`.
- C2 says "belongs to a group" and does not say "of a plan" by colour. The plan's name in the foot still carries that. No colour stands for a plan on this board, so none was invented.
- On the phone (390 px) C2 holds in both themes.
- Not verified: the structural lab check (check.js) and the Go tests were not run on the candidates. `ghost_test.go` and `plan_board_test.go` may assert the ghost's markup only for B and E.

## Cost, time, what worked

- Four critic calls, about $0.12 by the price list (0.03 each). No image generated. Cap 3 USD.
- About 25 minutes of work.
- The lab needs PostgreSQL: `scripts/pg-test.sh` failed because the machine has no PostgreSQL 17 binaries, so a throwaway `postgres:17` container served `FACTORYD_TEST_DATABASE_URL`. The templates and CSS are embedded, so each candidate needed a lab restart. Playwright was not installed: `playwright-core` with `/usr/bin/google-chrome` took the shots.
- Contact sheets at 1700 px wide kept the pips and the tabs readable for the critics after the 1700 px resize.
