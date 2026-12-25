# GUI refresh, 2026-12-24

What was wrong, what changed, how it was checked and what it does not prove. One section per increment.

**Data used.** The owner's own published results (Hugging Face dataset, branch `labs/hunter-4060`): 1,094 runs and
63,775 stored horns, latest run 2026-11-28, read into an isolated app folder. Nothing was solved and no run was
changed. Sections 1 to 4 were checked on that copy. Section 6 used a later copy with runs to 2026-12-18 and 158 solved
speakers.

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

![Explorer before](explorer_before.jpg)
![Explorer after](explorer_after.jpg)

## 2. Menu, search box, density and the slow Typologies page

| Problem seen in the browser | Now |
|---|---|
| 25 menu items at 43 px ran off both a 1440 x 900 and a 2048 x 1120 screen | 24 items plus GPU and CPU state fit both without scrolling; the menu folds to a narrow rail |
| Two items named "Overview"; Overview and Explorer never lit up as the current page | Every item has its own name, and exactly the current page is lit |
| No way to reach a run, horn or favorite by name, id, code or number | Ctrl+K or "/" searches all of them from any page, pasted paths included |
| A favorite opened its run, whose best design can be another horn (FAV-004, FAV-009) | It opens the starred horn, or says "run not on this computer" |
| Home: tutorial and two "idle" cards first, then 8 briefs as cards | "Best per brief": 22 briefs in one table, newest first; running work appears only when there is some |
| Overview spent 250 px on its header | One row |
| Page title, table rows, cards and margins were spaced for a phone | Tighter shared rules in `app.css`; every page gained room at once |
| Typologies took 44 s to answer | 2.3 s, same bytes |
| Closing the GUI left its seed-shape check running, up to 2.7 GB each | It ends with the app |
| A search stopped on 25 November still showed a warning on every page a month later | Offered for three days, then left to the run's own page |

Checks:

| Check | Result |
|---|---|
| `/api/typologies`, committed code against new | identical JSON, 62 families; 44.2 to 2.3 s, 1.95 s when repeated |
| Cross-section on a family card against the full design payload | 58 of 58 runs with a stored mesh identical |
| `/api/leaders` (91 rows) and 12 campaign pages, committed code against new | identical |
| `/api/jump` on 1,089 runs and 63,775 horns | 11 to 85 ms once the lists are read; the first search after a start takes about 7 s |
| Keyboard walk: open, type, up, down, Enter, "/", Esc, no match, rail, reload | as expected, no console errors. It found that Esc first cleared the text instead of closing; fixed |
| 22 pages at 1440 x 900 | no sideways scroll, no broken layout |
| 114 GUI and Explorer test files | 16 failures, all present on the untouched commit |

Limits: the search box reuses its lists for 20 s, so a run started seconds ago can be missing for that long. Speakers were
searched with test data only, because no solved speaker is in the published dataset.

![Best per brief before](home_before.jpg)
![Best per brief after](home_after.jpg)

## 3. Runs list and run page: what did this search find?

| Problem seen in the browser | Now |
|---|---|
| Runs: 5 rows on a laptop screen, each 200 px tall; the page was 51,000 px long | 27 rows; one line per run, filters in one row, first 250 drawn and the rest on request |
| No run said what angle its horn holds, on any list | H and V held, with wobble, on Runs, Best per brief and the run page; the same reading as the Explorer |
| Runs could be ordered by score across briefs, or not at all | Ordered by steadiness, size, improvement, age and more; a score order is split into groups whose scores compare |
| Filters and order were lost on Back or reload | They live in the link; Back returns to the same row |
| Run page: the first screen was ten boxes and two paragraphs; the horn was further down | Angle, size, score, shape in 3D and in section, and the maps start on the first screen; page 5,975 to 3,400 px |
| A run showed one horn, its best score | "Different horns in this run": near copies folded, the steadiest and the smallest always listed |
| A star on a run showed as if its best horn was the starred one (FAV-004, FAV-009) | It says the star is on another horn of this run and links to that horn |
| Score terms were coded names in a bar chart | One sentence ("Constancy costs the best horn most: 4.62 of its 9.47 points") and a table with plain names |
| Charts had no value readout | Every line chart reads out its solved samples under the pointer |
| Runs without a stored brief drew a 90 x 90 target line and a 700 Hz-5.5 kHz band nobody had asked for | No band and no target; the page says no brief is stored |
| A run with nothing solved, no mesh or a short band showed empty boxes | One sentence says what is missing and why |

| Check | Result |
|---|---|
| Run page and Explorer agree on run 8991b8 | both: 180 different horns among 300, 120 near copies folded |
| Held angle: run row, run page, Explorer, horn | one function (`explorer/query.py::home_hold`); a test compares them |
| `/api/runs/unified` | 1.5-1.9 s to 0.24 s once warm |
| Browser walk of the run page: hover, copy, row, Back, map views, scope link, starting design | 12 of 12 as expected. It found that a link opened the next page scrolled down; fixed |
| Six odd runs (no brief, no mesh, nothing solved, short band, Bayesian, CMA-ME) at 1440 x 900 | no overflow, no empty panel without a reason |
| 114 GUI and Explorer test files | 1,230 passed, 23 skipped, 0 failed |

Limits: this copy of the data holds 141 meshes for 63,775 horns, so "no stored mesh" shows far more here than on the
owner's PC. The first open of a run with 1,400 designs takes about 2 s to group them.

![Runs before](runs_before.jpg)
![Runs after](runs_after.jpg)
![Run page before](run_before.jpg)
![Run page after](run_after.jpg)

## 4. Horn page and comparison: is this the one, and against what?

| Problem seen in the browser | Now |
|---|---|
| The horn page titled every horn by family and size; the run it came from was a link at the bottom | Named by its run, with its hash, brief, method and date |
| Held angle, place in its run, brief range and score terms were not on the page | In the header, on all three tabs |
| "At a glance" was eight sentences; beam width was given at four frequencies | Six figures, then shape and maps on the first screen |
| Horns could be picked and compared only inside the Explorer, in one browser tab | One list for the whole app: pick on Explorer, Runs, a run or a horn; it has its own address, so a comparison can be bookmarked |
| Compared horns shared one chart, told apart by dash style, over a table without angle or wobble | Each horn a column with its own colour: angle, wobble, size, loading, directivity, side beams, score; curves on shared axes; maps; differing shape numbers |
| Scores of different briefs stood in one column; the caution was in a help note elsewhere on the page | Marked "not comparable" beside the scores, and no difference is worked out |
| Improve held only the design checks; the follow-up search was at the bottom of Overview | Improve shows where the horn strays, what costs points, which numbers sit at a search limit, the follow-up search, then the checks |
| History did not know what was searched from a horn | Lists those searches with their best horn's angle, size and score change (FAV-001: 8 searches, 2 setups not launched here) |
| A horn solved since the last publication could not be starred, verified or refined | It can; an address that pins a published archive still means that archive |
| Directivity from an unknown source was labelled "estimated" | Says "full sphere" or "estimated" only when the solve recorded it |

| Check | Result |
|---|---|
| Browser walk at 1440 x 900: pick in Explorer and Runs, compare, remove, reload, a seventh horn, clear, tabs by mouse and arrow key, Back, unknown horn | 16 of 16 as expected after one fix: a comparison of only unknown horns crashed the page |
| Four typologies with four different briefs and score versions side by side | scores marked not comparable, no shape table, missing values shown as a dash |
| FAV-001 (`4140768780f0`) history on the owner's current data | 6 other solves and 8 searches listed |
| Dark and light, 1440 x 900 and 2048 x 1120 | no sideways scroll |
| Six deliberate faults put into the new code | all six caught by `tests/horn_page.mjs` |
| GUI and Explorer test files | 1,241 passed, 23 skipped, 0 failed |

Limits: the copies of the data used here hold 141 meshes and few polar files, so most horns show curves but no shape or map.
The page says so. `tests/explorer_improve.mjs` section 19 looked for the old headings in the source text; it now renders the page.

![Horn page before](horn_before.jpg)
![Horn page after](horn_after.jpg)
![Compare after](compare_after.jpg)

## 5. Resonances in the throat load: shown, sortable, and an honest design check

Owner question of 2026-12-24. What it means, the sources and the scoring proposal: [the resonance note](../../research/THROAT_RESONANCE_2026-12-24.md).

| Problem | Now |
|---|---|
| A resonance was a line on one chart, with no number and no remark. A search winner whose throat load falls 8.4 dB between 700 Hz and 1.1 kHz looked like any other | "Load swing" beside size and angle on the horn, run and Compare pages, marked on the chart, with the widest gap between solved points |
| No way to look for an even load | Column and order in Runs, column, order and "at most" filter in the Explorer, "evenest load" among a run's horns |
| The score table was silent about it | Says when no term of that score measures the swing |
| The design check said "ripple: not seen" for 99% of solves, whose points are too far apart to show one | Names the points it could check, or says it can't check and how close the points are |
| A search with a limit of 0 found nothing and did not name that limit as the cause | Named with the others |
| Runs kept showing a number after its definition changed, because summaries are cached on disk | Each cached reading carries a definition number and is read again when it is old |

| Check | Result |
|---|---|
| The number against comparing every pair of points, 300 made-up curves on 5 grids | equal to 1e-9 |
| The same horn in the run list, on the run page, in the Explorer row and in its detail | one number |
| Old Explorer searches | same query hash; published and live index give the same rows |
| Archive study, 25,636 readable horns | [output](../throat_resonance_2026-12-24/README.md) |
| Ten deliberate faults put into the new code | all ten caught by the tests |
| Full offline suite, CI settings | 9,053 passed, 111 skipped; one file rerun alone after its worker ran out of memory, 11 passed |
| 1440 x 900 and 2048 x 1120, dark and light | no sideways scroll; the Explorer table, 23 px too wide before, now fits |

`tests/test_di_diagnose.py` had one test that expected "not observed" from a 1/3-octave sweep. That was the defect, so the test
now expects "can't check", and three tests on fine sweeps were added.

Limits: solved points are up to 1/3 octave apart in a search, so a narrow resonance can still hide; the page says so. The number is
not proof of an echo and has no pass mark. No score, brief, solver or launch path changed.

![Throat load before and after](throat_load_before_after.jpg)
![The horns of one run before and after](run_horns_before_after.jpg)

## 6. Speaker pages: from a horn to a speaker without typing codes

| Problem | Now |
|---|---|
| Quick two-way knew only starred horns and always opened on one fixed horn | Any solved horn, found by name, run, code or star, with size, held angle, wobble and load swing |
| New system listed only the newest 40 run folders; New combination wanted a typed run id and design code | The same horn picker on both |
| The GPU solve button looked ready, and said it was locked only after the click | Greyed out, with the reason beside it. The lock itself is unchanged |
| Systems showed one column of seven at 1440 px, and most titles read "Unknown horn" | All columns fit; the title is what the case did record |
| A speaker's directivity maps were below two large 3D views, and its horn code led nowhere | Maps first; the code opens the horn's page |
| The empty tuner showed dead sliders and blank charts | Only what can be used |
| Estimates and solves looked alike | A "How sure?" scale on Quick two-way, Solved speakers, the tuner's charts and its instant preview |

| Check | Result |
|---|---|
| Browser: pick a horn on New system, go to step 2; pick one on New combination, review, preview, change horn | works; changing the horn clears the old review |
| The same with a horn that has no mesh here | refused, with the reason |
| Links from the 60 scored speakers to their horns | 60 of 60 horns exist |
| 1440 x 900 and 2048 x 1120, and light theme at 1440 x 900 | no sideways page scroll |
| Full offline suite, CI settings, Linux | 9,179 run, 0 failed, 111 skipped |

Limits: Windows was not run. Horns inside nested run folders (3,562 of 73,878) can't be opened by New system or New combination.
The locked button was checked in the browser; no automated test covers it. The server's own refusal is unchanged.

![Quick two-way before and after](quick_before_after.jpg)
![Systems before and after](systems_before_after.jpg)
![A solved speaker before and after](speaker_before_after.jpg)
![Empty tuner before and after](tuner_before_after.jpg)
