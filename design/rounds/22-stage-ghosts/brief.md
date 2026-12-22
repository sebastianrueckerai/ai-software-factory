# Round 22: the stage ghosts (condensed form, one critic question)

What this reading checks. A plan of the factory can run in stages: its spec lists the stages in build order, and only the running stage has cards. The board shows the whole plan as a view: each stage stands as a ghost card, a stage ahead under Queued with its title, its summary and the foot `not planned yet`, the running stage under In progress with `building` and its cards done, and a done stage under Done. The ghost reuses the routine ghost of C16 and C46 (a 1 px dashed border in `--btn-line`, no fill, every text in `--text-faint`, one paragraph, one mono foot line, no button). It drops the `↻` glyph and puts the stage's place first in the title: `Stage 3 of 3 · Share a board`. The foot ends with the plan's name, a link to the plan's card.

Fixed: C16's and C46's ghost look, the theme tokens, the paragraph form, the one-button rule (a ghost holds none).

The one question for the independent critic: does a stage ghost read as a stage of the plan beside it, or as a routine?

Rule set before the reading: if it reads as a routine, no design round runs now. The finding goes to Sebastian with the screenshot and the critic's words.

Limits: two critics (Gemini 2.5 Pro and GLM-5V), one call each, at most 2 EUR.

The frames: the lab's scene `stages` (internal/console/lab_test.go, `stagesScene`): the quiet board with four routines and plan #640 "Whiteboard: a shared board of notes" of three stages, the second building. `board-dark.png` and `board-light.png` are the whole board at 1440 x 1900; `columns-dark.png` and `columns-light.png` crop the Queued, In progress and Done columns at 1x.
