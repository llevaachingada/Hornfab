# Explorer alignment plan (2026-12-08)

> **Finished, kept as history.** Status checked 2026-12-26: [register](../handoffs/README.md).

> **Owner correction, 20:50. Read [the home two-way goal](../evidence/home_goal_2026-12-08/README.md) first; it wins wherever this
> plan differs.** Rank on how steady each plane is, then on whether its angle is inside the window. H and V count equally, width is
> 500 mm at most, and vertical coverage below the knee follows the woofer. The 600 x 480 x 480 box, the half-weight V and
> `proposed_home700_pm5.yaml` are superseded. WP1 and WP3 use the new goal. Decisions 1-3 in section 8 are answered.
> The live-index design is unchanged.

## Summary

**The Explorer disappoints because it asks the wrong question.** It opens on three questions whose default answers are "fits 50 x 30 cm", "about 90 x 50" and "even coverage". There is no 80 x 50 choice. Those answers return 19 near-copies of one 263 x 272 mm horn whose horizontal beam swings from 68 to 121 degrees. None of the 11 starred horns fits that size limit. Across all 64 possible answers, no starred horn reaches the top 100.

**The "V11" list has a different problem.** It ranks 8,221 of 49,696 distinct solves, from a ledger frozen on November 30. It uses the older 60-90 degree horizontal corridor and charges nothing for size. Its top horns are steady but large (median 669 x 447 x 389 mm) and nearer 70 than 80 degrees wide. Most are the long-throat shapes the owner contrasted with FAV-001.

**The good horns are in the library.** Of the ledger's horns, scored against the owner's own later rule (80 x 50, plus or minus 5 degrees, held steady, with a size cost), the top 20 are all relatives of favourite FAV-010. They average 78 x 51 degrees at about 567 x 436 x 416 mm.

**Recommended path**
1. Make the owner's 80 x 50 home goal the first screen. Today's engine can already answer it.
2. Make the Explorer live: every new solve is picked up and scored within about a minute, and every solve that cannot be scored is counted with a reason.
3. Rank by the v11 scorer under two or three named owner goals. Show one card per kind of horn, and call close scores a tie.

**One limit no ranking can fix.** No stored horn within 5% of the 400 x 340 x 250 box holds strict constant directivity down to 700 Hz (0 of 6,808). At that size the beam has to widen at the bottom.

---

## 1. Evidence and its limits

Scripts and outputs are in `docs/evidence/explorer_alignment_2026-12-08/`. All of it is read-only, CPU-only, and pinned to generation `20261208T232653Z-d7439f7996`.

| File | What it shows |
|---|---|
| `01b_wizard.*` | All 64 answers of the start screen |
| `01_reproduce.py`, `01_top20.txt`, `01_summary.json` | Default sort, presets, favourites' ranks |
| `02_coverage.*` | Objective versions and what the default ranks |
| `03_rescore.py`, `rescore_sample.npz` | Full production scoring, 226-row sample |
| `03b_from_ledger.py`, `rescore_ledger.npz` | Ledger rows re-scored under the tighter briefs |
| `04_live_cost.*` | Cost of noticing new work |
| `05_options.*`, `05_top20_by_option.txt` | Ranking options, noise, weight stability |
| `06_library.*` | Horns outside the ledger, grouping, per-brief bests |
| `07_minimal_option.*` | The smallest change, run on today's engine |

- **PENDING: the full-library re-score.** The run was stopped from outside this audit after at least 30,000 of 33,775 rows, before it saved. Who stopped it and why is not known, and it is on hold until the owner answers. `03_rescore.py` now saves as it goes, resumes, and takes `--limit` and `--processes`. Its save and resume logic was tested on made-up rows only.
- **What depends on it:** results that use J (options B, C, D and E, and the ranks in 2.4) are tested on the 8,221 ledger rows plus the four favourites the ledger lacks. Option A and the strict-CD counts already use the full library.
- **The substitute is exact for those rows.** The tighter briefs differ from the canonical brief only in `cov_profile`, `constancy` and one weight. Recomputing those with the production functions matches full scoring to 1e-14 on all 54 sample rows that overlap.
- **"Strict CD" is this audit's own yardstick:** stored H width 70-90 degrees at every bin from 700 Hz to 8 kHz, V inside 40-60 for at least 90% of 1-8 kHz, and DI standard deviation at most 1 dB. It overlaps with what the proposed goal rewards, so agreement is a consistency check, not independent proof.
- Everything here is simulation with an ideal source. Nothing was measured on hardware.

## 2. Findings

### 2.1 What each entry point shows

Medians of the top 20. "Re z" is the lowest throat resistance between about 700 and 1000 Hz.

| Entry point | Ranked | W x H x D mm | H mean | V mean | DI slope dB/dec | Re z | Best favourite rank |
|---|---:|---|---:|---:|---:|---:|---:|
| **Start screen, default answers** | 5,815 | 263x272x218 | 89 | 55 | 3.6 | 1.13 | none listed |
| Default sort / "Home700 V11" | 8,221 | 669x447x389 | 69 | 53 | 0.8 | 1.19 | 684 |
| Preset "Compact home" | 5,815 | 394x291x197 | 72 | 61 | 3.9 | 0.40 | none listed |
| Preset "Constant directivity 90x50" | 33,775 | 567x398x348 | 84 | 55 | 1.2 | 0.39 | 1,479 |
| Preset "Smooth narrowing" | 33,760 | 353x293x157 | 83 | 75 | 3.0 | 0.31 | 73 |
| Preset "Loading first" | 11,963 | 537x477x388 | 59 | 57 | 8.4 | 1.02 | none listed |

- In 41 of the 64 start-screen answers, the top 20's median DI slope is above 3 dB per decade. Those lists are not constant directivity.
- "Smooth narrowing" and "Loading first" do what they say. They sit beside the CD choices with nothing telling the user they are not CD goals.

### 2.2 Root causes

| # | Cause | Type | Evidence |
|---|---|---|---|
| R1 | The start screen has no 80 x 50 choice, and its default height limit (300 mm) excludes every favourite (319-455 mm tall) | Default | `01b_wizard.txt` |
| R2 | That limit also conflicts with the coverage asked for. By Keele's rule a 300 mm mouth holds 50 degrees only above about 1.7 kHz, but the query checks from 1 kHz | Physics | Section 3 |
| R3 | The V11 sort uses a 60-90 degree corridor. 62 degrees costs the same as 80, so the optimizer can trade width for smoothness. The `hconst` brief of 2026-12-01 records that trade | Metric | `cov_profile` is zero inside the corridor (`scalar_v9.py`) |
| R4 | The V11 sort shows acoustic J with no size cost. 14 of its top 20 designs exceed the 600 x 480 x 480 box | Metric | `05_options.json` |
| R5 | The ledger is frozen and manual. No solve from December 2 or 3 is ranked | Data | `02_coverage.py` output |
| R6 | The ledger accepts only v11-native, 10 m, 1.4-inch runs. 25,554 solves that support 700 Hz-8 kHz have no score | Data | `06_library.txt` |
| R7 | Deduplication folds only identical responses. One optimizer run can fill a page with near-copies | Deduplication | 19 of 20 on the first screen |
| R8 | The snapshot's brief field is empty for every v11 solve, so nobody can filter by the brief a horn was made for | Data | `archive.py` reads a string from `run.json`; the name is in `config.yaml` |
| R9 | Cards show no beam plot, no width numbers and no star | Presentation | `cardsHtml` / `whyHtml` |

### 2.3 The library really holds good and bad news

- **Strict CD horns are rare:** 31 rows, 26 designs, out of 33,775 that can be checked. The ledger holds 22 of the rows.
- **The current V11 ranking hides them.** It places 0 of its 22 in its top 100. The proposed goal places 18 there.
- **The ledger misses good candidates.** On the coverage part of the proposed goal, 41 of the library's best 100 rows are outside the ledger.
- **Compact horns hit physics.** Of 6,808 solves within 5% of the 400 x 340 x 250 box, none is strict CD. Their median DI slope is 6.1 dB per decade; 861 are within plus or minus 2.

### 2.4 Where the favourites rank

Rank by kind of horn, out of 882 groups (section 5.4 defines a group). The FAV-002, 004 and 005 drivers are 2-inch.

| Favourite | Current V11 J, no size | Proposed home goal |
|---|---:|---:|
| FAV-010 sculpted sweep | 36 | **1** |
| FAV-008 sculpted beak | 75 | **8** |
| FAV-001 Crowe-X | 66 | **25** |
| FAV-011, 009, 006 | 216, 286, 198 | 86, 123, 115 |
| FAV-002, 003, 004, 005 | 1, 1, 1, 2 | 66, 66, 66, 56 |
| FAV-007 (note says "needs to be made wider") | 81 | 221 |

- The four that drop are 64-67 degrees wide, not 80. FAV-007 drops for the reason the owner wrote down.
- FAV-002, 004 and 005 have no score in the Explorer today. Scored directly, they would take the top three places on the current V11 J. A 2-inch driver is a different build, so they need their own list.
- FAV-010's relatives were searched for with similar rules, so their win is partly by construction. It shows that the goal and the owner's recent direction agree. It does not prove the goal is right.

## 3. Research basis

"Shows" is the source. "Our inference" is ours.

| Source | Read | Shows | Our inference |
|---|---|---|---|
| [Sridhar, Tylka, Choueiri, JAES 2019](https://www.aes.org/e-lib/browse.cfm?elib=20543) | Search extract, plus this repo's dossier | No established measure of constant directivity exists. Five metrics; which suits best depends on the listening situation | Keep v11's several terms. Do not invent one "CD number" |
| [Keele, US4308932A](https://patents.google.com/patent/US4308932A/en) | Page summary | Mouth width = K / (angle x frequency), K about 25,000 m-degree-Hz as printed. Extra mouth flare lessened midrange narrowing | With K = 25,400 and mm: 400 mm holds 80 degrees to about 794 Hz; 340 mm holds 50 degrees to about 1,494 Hz; 600 x 480 gives about 529 and 1,058 Hz. An estimate, not a limit for every horn type (AGENTS.md) |
| [Keele, "What's So Sacred About Exponential Horns?", 1975](https://audioroundtable.com/misc/Keele_Horn_Design_AES_1038.pdf) | Not read (the scan did not convert) | Origin of the rule | Check K there before quoting it further |
| [audioXpress, horn directivity](https://audioxpress.com/article/Understanding-Horn-Directivity-Control) | Page summary | One octave lower control needs twice the mouth. Wide, short mouths can "pattern flip" | Why landscape horns widen vertically first |
| [Henricksen and Ureda, Manta-Ray, 1978](https://www.aes.org/e-lib/browse.cfm?elib=3249) | Search extract | Earlier CD horns widened vertically at low frequency; a taller mouth addressed it | Same trade-off the owner's height limit sets |
| [Geddes, waveguide theory](https://www.aes.org/e-lib/browse.cfm?elib=6998) | Search extract | Webster's equation is not enough to predict directivity | Rank on solved patterns, never on shape formulas |
| [Toole, JAES 2015](https://linkwitzlab.com/Toole-Room%20calibration.pdf) | Pages 516-518 | Equalization cannot change directivity. In typical rooms, reflections are mostly benign, even beneficial, if directivity is relatively constant | Directivity errors should outweigh on-axis errors that EQ can fix |
| [Olive, US8311232B2](https://patents.google.com/patent/US8311232B2/en) | Page summary, most of the text | Preference model uses on-axis and in-room narrow-band deviation, bass extension and in-room smoothness. Directivity indices correlated poorly with preference | Do not present J or DI flatness as a listening score. The model is for complete loudspeakers |
| [Schmidt, Wadbro, Berggren, SISC 2016](https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf) | Pages 1-2 | Optimized flares can load far better than classical ones, as measured on prototypes. H and V control needs 3D models. Their 3D study optimizes matching only | Loading and directivity are separate goals; show both |
| [Noreland, Udawalpola, Wadbro, Berggren, 2010](https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf) | Search extract | Built a prototype optimized for transmission and directivity | Simulation-to-print checks are worth planning |
| [JAX-BEM, 2026](https://arxiv.org/abs/2604.21431) | Abstract | Differentiable BEM with gradient shape optimization | A future way to make better horns, not to rank them |
| [ATH](https://at-horns.eu/release/Ath-4.8.2-UserGuide.pdf) | Not opened; forum search extract only | Widely used OS-SE and R-OSSE horn generator | Its users judge polar maps; cards should show one |
| [Wierzbicki reference points, via Ogryczak](https://www.ia.pw.edu.pl/~wogrycza/publikacje/artykuly/mpar07.pdf) | Search extract | Ranks by worst shortfall against stated aims, plus a small sum term | Already in `query.py`; the basis of option A |
| [MAP-Elites, 2015](https://arxiv.org/abs/1504.04909) | Abstract | Keep the best solution in each behaviour cell | One card per kind of horn |
| [Preference exploration (BOPE), 2022](https://arxiv.org/abs/2203.11382) | Abstract | Learns a user's trade-offs from pairwise choices | Needs choices between horns. Eleven stars and no rejections are not enough |
| [SQLite WAL](https://www.sqlite.org/wal.html) | Search extract | Readers and one writer work together; one machine only, no network drives | Fits a local live index |

AKABAK and Boundary Lab were not researched further: they are solvers, and this problem is selection.

## 4. Options compared

| Option | Tested result | Verdict |
|---|---|---|
| **A. Ask today's engine the owner's question** (75-85 x 45-55 from 700 Hz-8 kHz, 600 x 480 x 480, 10 m) | 18,118 ranked. 16 of the 31 strict rows in the top 100; 54 of that 100 are outside the ledger. Median top 20: 78 x 52 degrees, slope 0.9 | **Do first.** Small. Misses the v11 smoothness terms, and the top 20 come from 4 runs |
| B. Refresh the ledger only | Same corridor, still no size cost: 0 strict horns in the top 100 | Lost. Fresher, same wrong answer |
| C. Canonical J plus size cost | Right size, but narrower still: median H 65 degrees; 1 strict horn in the top 100 | Lost. Shows the corridor is the main fault |
| **D. v11 under the owner's plus or minus 5 degree brief, plus size cost** | 18 of 22 strict ledger rows in the top 100. Median 78 x 51, none over the box, no long-throat horns | **Target**, with E |
| **E. One card per kind of horn** | Without it, D's top 20 are all one family | **Needed with D** |
| F. Learn the owner's taste | 11 stars, no rejections, partly chosen from these scores | Later. Start recording choices now |
| G. One universal score for every horn | Mixes goals, distances and drivers. Rejected in `universal_scoring_2026-12-02/06` | Lost |

**How steady is option D?** (Ledger rows only; full library pending.)
- Changing every weight at random between half and double (300 draws, normalized to the same total) keeps 89% of the top 20 on average. The 10th percentile is 75%.
- Ten designs were solved on both the screen and verify grids. Under the home goal, J shifted by a median of +0.38 with a standard deviation of 0.54; 90% moved by 1.1 or less. Under the canonical brief the 90% figure is 0.16.
- The top 20 span only 0.9 J (4.19 to 5.10). **They are a tie, and the screen must say so.** Ten pairs is a small sample.

## 5. Target architecture

### 5.1 Goals

A goal is an ordinary v11 brief plus a driver class and an observation distance. Goals live in one small file, `examples/explorer_goals.yaml`. Nothing new is scored and no objective version is added.

| Goal | Brief | Driver |
|---|---|---|
| **Home 80 x 50, 700 Hz** (default) | `proposed_home700_pm5.yaml` in the evidence folder: the owner's 2026-11-25 plus or minus 5 degree brief with the H anchor, f0 and CD band moved from 900 to 700 Hz | 1.4 in |
| **Compact 400, 80 x 50** | `room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml` (H held from 900 Hz, V from 1500 Hz) | 1.4 in |
| **Home 80 x 50, 900 Hz** | `..._900_..._open115_pm5const_size5_2026-11-25.yaml` | 1.4 in |
| Home 80 x 50, 2-inch | Home goal, 2-inch rows only | 2 in |

- These are comparison scores. A horn's native J stays on its page, and J is never compared between goals.
- **2 m and 10 m solves are scored the same way but listed separately**; 10 m is the default. This closes the open 2 m question in `universal_scoring_2026-12-02/08`: no separate 90 x 90 profile is needed, because the owner does not want 90 x 90 horns.
- Horns meant to narrow are not "bad". They move to an "Other goals" group labelled "not constant directivity".

### 5.2 Live index

**Today:** a person runs a build (about 147 s warm, ADR 11.3). About 80 minutes after today's build, 30 design folders were already missing from it.

**Design**

```
solver writes runs/...  ->  indexer (one background process)  ->  runs/explorer/live.db  ->  GUI
                                                                   |
                                                                   +-> seal -> immutable generation (existing format)
```

1. **Finding new work.** The indexer only reads `runs/`; no solver code changes. Measured while the GPU queue ran:

   | Step | Cost | When |
   |---|---:|---|
   | Check recently active run folders | not measured; a small part of the sweep | every 10 s |
   | Find all 1,544 run folders, check times, list designs | 3.7 s | every 60 s |
   | Check all 57,281 `metrics.json` files for in-place changes | 18.6 s | at start and once a day |

2. **Runs in progress.** `evaluate.py` writes `response.npz`, then `metrics.json`, each atomically. So `metrics.json` is the "this solve is finished" mark. A folder without it is `pending` and is checked again, because the parent folder's time will not change a second time. `status.json` with `ok: false` makes it `failed`, with the reason.
3. **Scoring.** Features cost 12 ms per solve. The stopped run got through 30,000 rows under five briefs in 535 s on three processes: about 11 ms of CPU per brief, with two unweighted diagnostics skipped. The normal path takes about 0.2 s. A new solve is therefore ready in under a second, and the first full fill should take about 10 minutes.
4. **Every solve accounted for.** The GUI shows this table, with a reason on every row:

   | State today | Rows |
   |---|---:|
   | Can be scored for 700 Hz-8 kHz goals (23,303 at 10 m; 10,472 at 2 m) | 33,775 |
   | Solved grid does not cover 700 Hz-8 kHz | 15,921 |
   | Copy of a solve already counted | 7,551 |
   | No metrics stored | 8,640 |
   | Solve failed or refused | 4 |
   | **Total** | **65,891** |

   Rows without grid coverage stay browsable by their own measurements. They are never scored on a partial band.
5. **Re-scoring when a brief or the scorer changes.** Each score is stored under the response digest plus a `profile_id`. That id hashes the resolved target, weights, objective block, envelope, objective version and scorer source digests, not the file name. It extends the existing `comparison_id`, because `score_id` changes for inert edits (08, section 5.1). A change makes a new id. The old scores stay on screen, labelled, until the new set is complete, and then the view switches at once.
6. **Concurrent writers.** Solvers never write to the index. One indexer holds an operating-system file lock, so a crash releases it; today's `build.lock` is a plain file that a crash leaves behind. A second GUI only reads. SQLite runs in WAL mode on the local disk.
7. **Crash safety.** Work commits in batches of 100 and is safe to repeat. The database is derived: if it fails its integrity check, delete it and rebuild. A file that fails three times is marked `error` with its message and does not block the rest.
8. **On screen.** The page shows "up to date 20 s ago" and "12 new horns - show". It never reorders while the owner is reading. Each result carries a revision number, and the server keeps the last three so paging stays consistent.

### 5.3 Pinned generations

- **Seal** writes the live state in today's immutable format, with its content hash. It runs when a Design Intelligence experiment is approved, on request, and once a night when the queue is idle.
- Design Intelligence keeps requiring an exact generation. Its companion index is built after each nightly seal. A horn newer than the last seal shows "analysis available after tonight's seal", or the owner can seal now.
- A generation is never deleted while anything in `docs/`, `examples/` or `runs/explorer/di/` names it. Each costs about 70 MB, so keep the newest seven others.

### 5.4 Ranking, grouping and the horn page

- **Order** by goal J including size cost.
- **Ties.** Horns within 1.1 J of the best are "top group, too close to call". Replace 1.1 with a measured value per goal (WP5).
- **Groups.** One card per cell of family, mean H and V width (6 degree steps), width and depth (75 mm steps), best member first, with "show 41 relatives". This gave 882 groups from 8,225 rows. Reuse the existing recipe atlas (`design_intelligence/atlas.py`) if it passes the same test.
- **Evidence badge.** Screened or verified. Verified wins a tie.
- **Card.** Picture, H and V beam plot against the target, "78 x 51 degrees, holds from 700 Hz", size, loading at 700-1000 Hz, star.
- **Horn page.** Adds score by term ("loses 1.2 on vertical width"), the size the pattern needs by Keele's estimate, relatives, the original brief and native J, and the note that results above about 11.6-13 kHz assume an ideal piston.
- **Stars** are a badge and a filter. They never change the score.

### 5.5 Horn + woofer library

The same indexer gets a second reader for `system_runs/two_way_library/cases/`.

- **Finished mark:** `case.json` has `status: solved` and `fields.npz` exists. `case.json` is written in place today; make that write atomic first.
- **Identity:** horn design hash, box parameters, cone size and mesh digest. Cases are named `FAV-001__12in` now, which will not scale past the favourites.
- **It is a separate table.** These solves cover 40 Hz-4 kHz with an axial source. They cannot receive an 8 kHz horn score and must never be mixed with horn-only rows.
- **First measures**, from the stored fields: horn and cone beam width and DI by frequency, the frequency where they match, the horn's pattern change caused by the cabinet, and the vertical lobe at a stated crossover. Each needs a definition and a test before it ranks anything.
- The stored drive is unit **acceleration**. Convert before showing any level, or the withdrawn "+10 dB hump" returns.
- **On screen:** the horn page gets "with a woofer"; a "Horn + woofer" tab appears once about 20 cases are solved.

## 6. Work packages

Effort is focused working days for one developer, and is an estimate.

### Now

**WP1. Ask the owner's question (0.5 day, low risk).**
- Files: `gui/static/explorer.js`, its GUI tests.
- Replace the start screen's defaults with "Home 80 x 50" (option A3 from `07_minimal_option.py`) and "Compact 400". Open on results, not a form. Move the non-CD presets under "Other goals".
- Accept: the first 100 results include at least 15 strict CD rows on the pinned generation; no result exceeds the box.

**WP2. Live index and full accounting (3-4 days, medium risk).**
- Files: new `explorer/live.py`; `explorer/{archive,build,query}.py`, `gui/server.py`; tests.
- Includes brief name, driver radius and throat-extension flag read from `config.yaml` (R8).
- Accept:
  - A solve that finishes while the GUI is open appears within 60 s with no command.
  - The state counts add up to every design folder.
  - Killing the indexer at random points, 20 times, gives the same content as a clean build.
  - Two GUIs run together with one writer.
  - A solve folder caught halfway is `pending`, then appears.
  - A sealed generation opens in today's reader and Design Intelligence tests still pass.

**WP3. Goals and full scoring (2 days, medium risk).** Depends on WP2. The first full scoring run needs the owner's go-ahead while that question is open (section 1).
- Files: `examples/explorer_goals.yaml`, the new home brief, new `explorer/goals.py`, `explorer/query.py`.
- Retire `canonical_j` as the default. Keep the old ledger as history.
- Accept: scores equal the production scorer within 1e-9 on 500 random rows; at least 18 of the 22 strict ledger rows stay in the ledger-only top 100; editing a brief comment changes no score identity, and editing a tolerance does; an interrupted re-score never shows mixed identities.

### Next

**WP4. Groups, ties and cards (2 days, low risk).** Depends on WP3.
- Files: `explorer/query.py`, `gui/static/explorer.js`.
- Accept: no two cards in the top 20 share a group; every horn is reachable through its group; the page says when the leaders are tied.

**WP5. Measure the tie margin (0.5 day, plus GPU time).** Depends on WP3.
- Verify about 20 horns from the top groups of each goal. Report the J shift and its spread. Fix the margin rule before looking at who wins.
- Accept: the margin per goal comes from at least 20 pairs.

**WP6. Horn + woofer intake (2-3 days, medium risk).** Depends on WP2.
- Files: `tools/system/two_way_library.py` (atomic write, hash identity), new `explorer/two_way.py`, horn page.
- Accept: a newly solved case appears without a command; each measure matches a hand-checked case; a level test proves the acceleration-to-velocity conversion.

### Later

- **WP7. Record choices (0.5 day).** Add "prefer this one" and "not for me, because" in compare. Revisit preference learning at about 50 choices. That number is a judgement, not a sourced threshold.
- **Use gaps to choose searches.** Strict CD horns are rare, so empty or weak groups near 80 x 50 are the best search targets. Design Intelligence can now help: 5 of 10 larger knob changes moved their primary metric, against 0 of 10 at the first step size. Those runs are screen fidelity, with remesh noise not measured.
- **Re-solve selected 2 m or short-band horns** at 10 m if a group is worth it.

## 7. Risks

| Risk | Guard |
|---|---|
| The goal becomes a new "J is truth" | Ties, pictures and beam plots on every card; the owner picks |
| Tuning to 11 favourites | The goal comes from the owner's dated briefs. Stars were a check only, and several drop |
| Strict plus or minus 5 degrees hides a good 70 x 50 horn | The "Any coverage" goal stays; the 60-90 brief stays selectable |
| Indexer slows a GPU night | One below-normal-priority process; bulk re-scores wait for an idle queue |
| A folded or unprintable shape wins on score | Picture first. No printability check exists in the Explorer, so this stays a human check |

## 8. Owner decisions

| Decision | Recommended default |
|---|---|
| What is the main goal? | 80 x 50, plus or minus 5 degrees, from 700 Hz, inside 600 x 480 x 480 mm |
| For the 400 mm horn, what gives first? | Let vertical coverage widen below 1.5 kHz, as the December 1 brief does. The alternative is a taller horn |
| Should 2-inch horns share the main list? | No, their own list |

## 9. Not verified

- **PENDING:** full-library ranking under the goals (section 1). The top 20 in the summary may change when the 25,554 unscored solves join. If the owner does not want the audit run, WP3 produces it.
- Whether the owner likes the new top groups. Show them the first 20 cards before WP4.
- Scores for the December 2-3 runs, including the R-OSSE and FAV008 v3 results.
- Any effect of the indexer on GPU solve times.
- AES papers marked "search extract" were not read in full.
