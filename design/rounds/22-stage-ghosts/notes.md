# Round 22 notes: does a stage ghost read as a stage of its plan?

One critic question, asked before any design round: the stage ghost reuses C16's and C46's routine ghost with a stage foot. Two critics read the same two crops (`columns-dark.png`, `columns-light.png`) with [the prompt](critique/prompt.md).

## The verdicts, in the critics' words

- **Gemini 2.5 Pro** ([critique/gemini.json](critique/gemini.json)), the primary critic: it classed each of the three stage ghosts as "(a) a stage of the plan", by "the text explicitly says 'Stage 3 of 3' and the bottom left tag says 'whiteboard'", and each routine ghost by "the circular arrow '↻' icon and the schedule block". Its answer to the main question: "Stage ghosts read as routines at a quick visual glance because their overall shape, text colors, and dashed borders are completely identical to the routine ghosts, lacking any visual grouping with the solid plan card." Its smallest change: "Add a distinct symbol (such as a clipboard or folder icon) immediately before the word 'Stage', matching how routine ghosts use the '↻' icon to instantly signal their type."
- **GLM-5V** ([critique/glm.json](critique/glm.json)): "Stage ghosts read as stages of the plan beside them (the Whiteboard plan), not as routines", and "No change needed". It also listed the two stale cards (amber dashed border) and the solid card #644 as dashed cards, so its reading of the frame is partly wrong.

## The director's check against the pixels

- True: the stage ghost and the routine ghost share the border, the fill and the text colours, as C16 and C46 set them. That is the reuse the design asked for. A glance at the shape alone cannot tell them apart; the title's first words and the glyph do.
- True: every stage ghost opens with "Stage i of 3" and ends with the plan's name as a link, and no routine ghost has either. Every routine ghost opens with ↻ and carries a schedule.
- GLM's "no change needed" rests partly on cards that are no ghosts. Gemini's per-card reading and its summary disagree: it classes every stage ghost correctly and still says they read as routines at a glance.

## Outcome

The primary critic says the stage ghosts read as routines at a glance. By the rule set before the reading, no design round ran. The finding goes to Sebastian with the frames and the words above. The open decision is his: keep the reused ghost as built, or give the stage ghost its own mark (Gemini's proposal: a glyph before "Stage"), which would be a new look and so a condensed round.

Cost: two critic calls, about $0.06 by the price list. No image was generated.
