# GUI refresh, 2026-12-24

What was wrong, what changed, how it was checked and what it does not prove. One section per increment.

**Data used.** The owner's own published results (Hugging Face dataset, branch `labs/hunter-4060`): 1,094 runs and
63,775 stored horns, latest run 2026-11-28, read into an isolated app folder. Nothing was solved and no run was
changed. December runs and the solved speakers live only on the owner's PC, so pages that need them were checked with
the repository's test fixtures and are marked as such.

**Unchanged on purpose.** Scoring, objective versions, `J`, solver, meshing, briefs, admission and launch gates.
Every number shown here is one the server already stored or already computed.

## 1. Explorer: different horns, and how each one holds its angle

| Problem seen in the browser | Now |
|---|---|
| Result cards showed a picture, size and a score, but not directivity | Each card and table row draws the stored H and V beam width against frequency, with the angle held and the wobble beside it |
| One run filled the page with near-copies: the best 50 of the home search came from 17 runs | "Close copies" control: all, no near-copies, best per run, best per typology. Best per run gives 50 runs in the first 50 |
| Folding near-copies took 2 to 27 s on the full archive | 0.14 to 0.32 s, same rows in the same order |
| Search form used a third of the screen beside the results and left an empty column below | One bar on top. 12 horns visible at 2048 x 1120 instead of 6, or 21 as a table |
| "Run J" had no version and no goal | Shown with its objective version; goal and score name on hover |
| A search that matched horns with no value for the chosen order said "no stored horn" | Says how many fit and offers another order |
| A 7th horn added to compare vanished without a word | Refused with a sentence; the compare tray stays docked at the bottom with removable names |
| White specks on the horn pictures | Bore faces that lost their orientation in decimation are no longer painted as outer shell |

Rules kept: the wobble bar has a tick at 5 degrees (owner amendment 2026-12-14) and never a pass or fail; a horn whose
solve does not cover 900 Hz to 8 kHz shows a dash and the reason; the home window is drawn only when the home goal or
the owner's own range is the search in use; lines are broken at missing samples.

Checks:

| Check | Result |
|---|---|
| New `query.py` against the committed one on all 63,775 horns | home arrays identical; three queries byte-identical including the query hash |
| Fold, old against new, four real searches | identical rows; 2.24 to 0.18 s, 6.07 to 0.28 s, 26.61 to 0.32 s, 1.15 to 0.14 s |
| `home_hold` against the ranking's own angles | 3,454 horns, no difference |
| Browser walk: open, page, back, four copy modes, typology, sort, Enter, table, column sort, misfits, reset, 7th horn, remove, clear, hover, open horn, back | every step as expected; the only failed requests are horns with no stored mesh |
| `tests/test_explorer_variety.py`, `tests/explorer_results.mjs` | pass; the fold is checked against comparing every pair |

Limits: "best per typology" can only show the typologies recorded in the archive (three in this data). Names come from
the run's own config, so two runs with one name look alike until the design code beside them is read.
