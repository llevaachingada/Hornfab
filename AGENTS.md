# AGENTS.md — hornlab-search

## Owner publication amendment (2026-12-16)

A completed implementation, research deliverable or handoff is not complete until its source, tests, configuration, durable evidence and routing updates are committed and pushed. Every implementation plan MUST name the parent integrator and include a publication checkpoint and final Git reconciliation. Subagents report exact changed paths, tests, blockers and ownership to that integrator; they do not independently mutate Git in the shared checkout. The integrator stages reviewed files, commits and pushes at each completed milestone and before handback; verify the remote SHA, and report any remaining dirty files or unpublished work explicitly. WIP may be published on the designated development branch with validation status clearly marked; do not claim release readiness or merge main before the required gates. Never allow unfinished tests to prevent safe preservation of reviewed work. No force-push, hook bypass, or destructive cleanup; preserve active runtime worktrees and solve data. Use the existing artifact store and checksummed manifests for oversized reproducibility assets.

## Acoustic knowledge before decisions

Before acoustic, geometry, scoring or optimization decisions, read
[`docs/knowledge/README.md`](docs/knowledge/README.md), the relevant family card and
[`docs/knowledge/FAMILY_LAWS.md`](docs/knowledge/FAMILY_LAWS.md); use `hornlab-acoustic-grounding`.
Never generalize acoustic formulas, targets or heuristics across typologies without checking
applicability; Keele mouth sizing is not a universal limit, and CD scoring is not imposed on
intentionally non-CD horns. New construction/objective priorities: `hornlab-typology-research`.

**Understanding, changing or creating a horn type:** start at
[`docs/knowledge/FAMILY_MAP.md`](docs/knowledge/FAMILY_MAP.md). It lists every type in the code with its card,
source and the skills to use in order. Check it for settled negatives before proposing a shape. A new or changed type
is not done until its map row, card entry and laws are updated; `tests/test_family_map.py` enforces the row.

**Improving a horn that already works (stalled search, many free parts, beam against loading, horn with woofer):** walk the
decision tree in [`docs/knowledge/ADJOINT_METHOD.md`](docs/knowledge/ADJOINT_METHOD.md) before you queue a search or probe handles
one solve at a time. One solve can show what every spot of the wall does. It is scratch code, not a project module; hard rule 2
and all scoring, size and GPU rules still apply, and it authorizes no solve.

## Owner amendment 2026-12-16: Throat-loading scoring transition

**Mandatory before any new horn optimization, scoring, BO/CMA campaign, seed selection or ranking:** read [the throat-loading handoff](docs/handoffs/THROAT_LOADING_SOFT_OBJECTIVE_SENIOR_HANDOFF_2026-12-16.md) and [the scoring reference](docs/knowledge/SCORING_REFERENCE.md). The new continuous broadband complex-impedance loading objective is a planned, opt-in research implementation, not yet an approved production scorer. Until validated and explicitly promoted in the scoring reference and active state, use the currently sanctioned scorer for the applicable task and identify its exact policy; do not silently change existing runs.

After owner-approved promotion, the adopted loading-aware scoring policy is the default for applicable new campaigns, candidate ranking, brief creation and optimizer proposals. Do not silently fall back to old resistance-only metrics, old objective/fitness IDs, or legacy templates for new work; exceptions require explicit current owner instruction or a documented applicability limitation with an approved alternative. Historical replay, pinned resumes, and explicit control/ablation arms retain their original identities. No cross-policy ranking without a comparable rescore. No new acoustic hard gates for R, X or loading onset. Keep H/V equally important and respect non-CD/woofer-handoff intent.

Implementation is not complete until the integrator publishes the actual policy ID, code/config entry points, validated applicability, migration/default behavior, preflight or tests detecting accidental legacy fallback, and updates AGENTS, SCORING_REFERENCE, CODE_MAP, CONTINUITY, ACTIVE_STATE, INDEX and relevant agent routing/skills/templates. Commit scoped changes and push through the parent integrator; do not edit frozen runtimes, disturb live jobs, or mutate Git from a subagent. Follow the consolidated-checkout rule below.

## Precedence (which instruction wins)

1. Dated **owner amendments in this file** override older plan or handoff text.
2. `docs/plan/00_ORCHESTRATOR.md` and `docs/plan/01_CONTRACTS.md` remain binding contracts;
   `01_CONTRACTS.md` is **frozen**.
3. Historical material (wave plan, ownership tables, old worktree routing) is provenance, not
   routing: see [`docs/history/AGENTS_historical_2026-11.md`](docs/history/AGENTS_historical_2026-11.md).
   Routing = this file + START_HERE + INDEX + ACTIVE_STATE + newest CONTINUITY/ISSUES + priorities.
4. When two sources conflict, the newer dated owner amendment wins; record it in
   `NOTES_FOR_SENIOR.md` instead of improvising a third rule.

## OWNER RULE: one constant angle (2026-11-25, restated 2026-12-08). Do not regress this

**A horn must hold ONE constant beam angle.** "Within 5 degrees" says where that one angle may sit (H 75-85, V 45-55 for 80 x 50). It does
**not** mean any width in the range is fine. Constant 47 = constant 50. Wandering between 45 and 55 is a much worse horn. H and V count equally.

- Every new search, ranking, brief, seed choice and report follows this. Report each plane's angle **and** wobble.
- A corridor without `objective.constancy` breaks the rule. `hornlab-search search` refuses it. Never weaken that check or its tests.
- The old corridor rule is allowed only when the owner asks for it in the current conversation. Older briefs, plans and scores are not permission.
- Full goal: `docs/evidence/home_goal_2026-12-08/README.md`.

## OWNER RULE: the woofer is never tucked, the mouth never in front of it (2026-12-31)

Owner: "The woofer should not be tucked. It will create issues as seen here." And on the separate horns: "the horn's mouth should not hang in front of the
woofer, or if it does, it should be minimally."

- **The horn's mouth stays level with the woofer: 0 mm forward.** All 40 stored two-way solves hang it 60 to 130 mm forward. Use them as data, never as a proposal.
- **Horn and woofer are truly time-aligned:** delay computed from the horn's real depth and the filters, in step through the whole overlap.
- **Never place, tune or propose a woofer under or behind the horn's lip, or with any skin in front of its cone.** Seen from straight ahead, 0 % of
  the cone is hidden. This holds for start shapes, tuned results, pictures and plans of one-surface and blended speakers.
- **A tuner needs the rule as a limit inside its step.** Without one it pulled the lip of an *open* body 15 mm over the cone by itself. Check every step
  with `docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/free_view.py`.
- **Out:** every layout with `fold: 1` (`tuck`, `tuck235`, `B`, `B265`, `B295`, `B115`, `W3`) and the runs on them in the older one-surface run
  sheet (`docs/handoffs/one_surface_gpu_2026-12-29`). This rule also wins over "250 mm with the horn's lower lip cut" in the one-surface amendment of 2026-12-27.
- **A null near the crossover is no reason to tuck.** Set the distance first, shape the horn's lower lip round the woofer, then blend into the front. The
  owner wants to cross at 800 to 1000 Hz. [Configurations 6 and 7 and the handoff](docs/handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md).
- Not covered, as the agent reads it: multiple-entry horns, where the cone plays into a closed chamber and out through ports, and a lip that runs round
  the woofer without covering it. A separate horn that hangs in front of the cone is out too: this wins over the 2026-12-14 amendment below.

## Owner note 2026-12-31: multiple-entry horns, understand first, then design

Owner: "The next agent needs to do a serious research pass and understanding of multiple entry horns, especially those made by JW Sound [...] and how this all goes together to be solved in Boundary Lab."
Covers SAWMOD, Solana, JMOD, Synergy and anything where cones play into a horn through holes. Use the skill `hornlab-meh`.

- **Research is open, design waits.** Reading, air maps and small learning solves of horns that already exist are allowed, as the agent reads it. No new speaker, search or campaign until the owner picks a route.
- **Air map first:** every air space, both sides of every cone, every hole and what it opens into. The owner agrees to it before any CAD, solve or picture.
- **The back of the cones is a design choice,** never assumed: sealed, vented into the horn, vented outside, passive radiator, side bay.
- **Ripples and bulges in his horns:** the owner suspects the two-wave (adjoint) map explains them. Treat it as a hypothesis, test it, never write it as a fact.
- [Assignment](docs/handoffs/meh_research_2026-12-31/README.md), with an understanding check that comes before design.

## Owner note 2026-12-31: do not lock the crossover or the spacing (interim, until the workflow is settled)

Owner: agents "are kind of locking crossover settings instead of dynamically selecting or trying different spacing settings, and crossover settings".

- **Before you propose a spacing, a crossover or a two-way solve:** vary spacing, crossover, delay, slopes and level together on stored fields, and show the map.
- **Look for the existing tool first.** What we have, what works, what is missing: [assignment 06](docs/handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md).

## Owner note 2026-12-29: does this score fit this horn's job? (a prompt to think, not a gate)

Before you rank, tune or queue horns, say in one line what the horn is for and which score you are using, and consider whether the two fit.
**If they might not, or you are unsure, ask the owner which score to use.** A handoff, a queue or the J that a run prints does not settle it.

- A horn that sits over a woofer should normally open toward that woofer near the crossover, **side to side and up and down**. Look at a score that sees this,
  against the woofer really used (10- or 12-inch), and show the owner horn and woofer on one plot in both planes.
- The one-constant-angle rule above applies above the hand-over. `home_w1_12k7_v1` holds one H angle from 900 Hz, so it marks such horns down.
- What happened: on 2026-12-29 horns for a 12-inch were about to be ranked without any look at the woofer match, while the runs printed that score. It put the best
  matching horns last. The owner had asked for the match on 8 and 16 December; nobody checked.

Which score sees what: [Scoring reference, "Which score fits the job?"](docs/knowledge/SCORING_REFERENCE.md#which-score-fits-the-job).

## Owner note 2026-12-29: the DSP is free, the hardware is the hard part

Crossover frequency, slopes, EQ, delay and gain cost nothing to change. Horn shape, woofer, driver and position are the facts. So optimize them
together for the best complete speaker: give every horn-plus-woofer combination its own best DSP first, then compare hardware. Comparing at one fixed
crossover picked the wrong horns for a whole day ([what happened](docs/evidence/free_dsp_2026-12-29/README.md)). Tool: `system_best.py` of the
[two-way handoff](docs/handoffs/two_way_six_2026-12-29/README.md). Say which compression driver a crossover needs, and what its maker rates it for.

## OWNER RULE: horn edge not ahead of the box, delay follows the geometry (2026-12-31)

Owner, on the [waveshaper two-way](docs/handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md): "the horn edge should not sit ahead of the box", and moving the horn
"forward and backwards relative to the woofer" means "we need to adjust the delay to compensate for that properly".

- **New layouts of that speaker:** the horn's front edge is flush with or behind the front of the box. For this speaker it wins over the 2026-12-14 amendment, which
  lets a horn hang in front. **It covers every horn over a woofer:** the owner said so for the one-surface speakers the same day (rule above).
- **Every layout, picture and comparison states the delay.** Move the horn, change the delay: 10 mm is 0.03 ms. Start from the sound path inside the horn, then fine-tune
  on the solved or measured phase ([rule and check](docs/knowledge/claims/KH-068_woofer_delay_is_the_horn_path.md)). Never compare positions with an uncorrected delay.

## Owner amendment 2026-12-14: Home beamwidth screening

For new Home shortlists, use **about 5° RMS per plane as a soft reference**. Report H and V separately in
degrees of full −6 dB beamwidth variation around each plane's own mean over the stated band. This is separate
from the ±5° allowance on the mean angle above. Neither 3° nor 3% is required. Crossing 5° alone neither
rejects nor qualifies a design. Keep promising tradeoffs visible and flag abrupt narrowing, lobes or nulls
even at low RMS. Consider installed crossover performance, loading, size and cost before spending more solves
on small reductions in wobble.

Keep minimizing wobble continuously in CMA, BO and other optimizers. Preserve the existing scoring scales,
historical campaign gates and replay identities. Do not import those gates into general candidate screening.
See [Scoring reference](docs/knowledge/SCORING_REFERENCE.md).

## Owner amendment 2026-12-10: Home research search fitness

`search.fitness: home_w1_v1` is a sanctioned config key (close-out plan D-21): CMA/CMA-ME optimise
the W1-based Home fitness (`search/home_fitness.py`) while the v11 J stays in `terms.J_v11`. Opt-in
only; no objective version; never rank it against J. `mounting.aperture_blend_mm` (D-07) is
sanctioned the same way when Phase 4.6 lands.

## Owner amendment 2026-12-10 (close-out plan): `mounting.aperture_blend_mm`

`mounting.aperture_blend_mm` is a sanctioned brief key: the radius in mm of the mouth-to-baffle
blend, >= 0, default 0 (unchanged geometry), distinct from `edge_mm`; `plan_type 1` only. Adding it
does not change any stored identity at 0.

## Owner amendment 2026-12-11: Rev 6.2 whole-loudspeaker campaign

The owner delegated the Rev 6 decisions; they are recorded in `docs/plan/HORNFAB_INTEGRATED_RESEARCH_AND_PRODUCT_DEVELOPMENT_REV6_2026-12-11.md` §11.
Sanctioned for this campaign: `search.fitness: speaker_v1` (opt-in, not an objective version, never ranked against J or F); the brief
`compact355_80x50_xo900_c12_v1`; and read-only detached runtime worktrees `hornlab-runtime-rev6*`, used only by the GPU queue. The one-constant-angle rule,
size policy and frozen contracts are unchanged.

## Owner amendment 2026-12-14: freestanding horn placement

**Since 2026-12-31 the owner rules above win for new designs:** the mouth stays level with the woofer. This text still explains stored runs.

A freestanding horn is a separate object that may hang in front of the cabinet, below
its top edge, and overlap the woofer cone in front projection. Two-dimensional overlap
(front-view silhouette, AABB, or cabinet-envelope overlap) is **not** a collision and
never an automatic refusal; acoustic shadowing is a diagnostic with no hard percentage
limit and is decided by phase-correct installed acoustics. Only actual finite 3-D solid
penetration, clearance below `c_req`, or interference with the moving cone/frame sweep
refuses a pose. The legacy flush policy (`geometry_first_placement_v1`) is preserved as
the historical control; the freestanding profile
(`geometry_first_placement_freestanding_v1`, explicit spec translation bounds, no forced
mouth flush and no forced rear extent inside the cabinet) is a separate versioned
policy/digest. Unknown support/geometry/excursion stays UNPROVEN; this amendment does
not promote unsupported placements or authorize new solves.

## Owner amendment 2026-12-15: start with vertical driver spacing

For new freestanding horn-over-woofer designs, set the **vertical axis-to-axis
spacing** from the intended acoustic crossover and listening window first.
Hold it fixed while testing fore–aft positions, including overhang. Compare
shorter vertical mouths at the same spacing. Increase separation only by the
smallest required amount once actual 3-D interference or required clearances
exclude all allowed fore–aft positions at the target. Report the limiting
part and clearance. Missing evidence stays UNPROVEN. Preserve historical
flush controls and their replay identities.

Start the present 10PR320, 900–1000 Hz study at **220 mm**. This is an
experiment target, not a universal optimum or a guarantee against lobing.
DSP can align arrival times on a reference axis. Check the combined response
above and below that axis with installed fields at each physical placement.
See the [implementation handoff and evidence](docs/coordination/installed_system/REQUESTS/senior_2026-12-15_spacing_first.md).

## Owner amendment 2026-12-27: one-surface speakers

For a speaker whose horn, woofer area and cabinet are **one closed surface** ([plan](docs/handoffs/one_surface_speaker_2026-12-27/03_PLAN.md)). Speakers with a separate horn keep every rule above.

- **Placement:** the 2026-12-14 rule for freestanding horns does not apply, there is no gap. Behind the skin, the woofer's frame and magnet must still clear the horn.
- **Replaced on 2026-12-31 by the owner rules above:** no tuck, no lip cut over the cone, mouth level with the woofer. Spacing and crossover now follow configurations 6 and 7.
- ~~Spacing: start where horn rim and woofer opening just clear each other (about 300 mm for a 12-inch), and at 250 mm with the horn's lower lip cut. Crossover about 825 Hz.~~
- **Woofer area** (a guide sets the cone back, which puts the mouth in front of it again: ask first)**:** may be shaped as a waveguide, so the woofer's spread matches the horn's around the crossover. It must stay reusable: sizes follow from the base horn, the woofer, the crossover and the box.
- **Loading:** read as driver output in dB from 0.8 to 1.6 times the crossover, not as reflection. Starting limit 1 dB lost. Soft, never a gate. The scoring in force stays until a new one is validated and promoted.
- **Budget:** 5 GPU hours and about 60 solves for part B of the plan. A search over the whole surface needs a new yes.

- **Direction, later the same day:** horn and woofer guide are two zones of **one** surface, each tuned for its own driver. The zone between them and the vertical blend come first, judged from 250 Hz to 4 kHz in both planes. A wider box may be studied.
- **2026-12-29:** the owner asked to use the wall map ([method](docs/evidence/one_surface_tuning_2026-12-29/README.md)) on the whole surface, to settle as much as possible in the cloud, and to hand the rest to an agent on the PC as GPU runs: [run sheet](docs/handoffs/one_surface_gpu_2026-12-29/README.md). Budget unchanged: 5 GPU hours, 60 solves. The horn's shape rules (one angle per plane, corners never ahead of the top) hold here too.

Basis: the owner answered the plan's five decisions with "I trust you to make decisions. Continue", asked for the woofer waveguide right after, and then for a report and a handoff to a new planning session. The plan lists the picks this accepts.

## One consolidated checkout (owner amendment 2026-11-12)

Work only in `C:/Users/hunte/Hrns/hornlab-search`; no worktrees or private copies unless the owner
asks. Parallel agents may read the shared tree and edit disjoint files; only the parent integrator
performs git mutations. Old worktree paths in evidence are provenance.

## What this is

`hornlab-search` finds horn geometry by objective: generate, solve with GPU BEM, score, iterate
(CMA-ES/BO), as a search layer over the pinned HornLab packages (`hornlab_mesher`,
`hornlab_beat_bem`, `hornlab_bempp_bem`, `hornlab_plots`). Never write a solver/mesher/gmsh
writer/Green's function/plotting library from scratch, and never hand-edit `.venv`; change Magnus's
packages via the pinned forks (`docs/guides/FORKS.md`, owner amendment 2026-10-24). License
AGPL-3.0-or-later; horn numbers are YAML defaults in `examples/`; always `.venv\Scripts\python.exe`.

## Start here (bounded reading)

1. **`docs/START_HERE.md`** — task → first file. **`docs/ACTIVE_STATE.md`** — current pointer, one page;
   verify with `tools/night_status.py` and `git`, and keep it current in the same commit as any
   queue or priority change: replace lines, never stack entries. **`docs/handoffs/README.md`** — the
   status of every plan and handoff; add or move the line when you write, finish or replace one.
2. **`docs/CONTINUITY.md`** — first 60–80 lines only (newest first). **`docs/ISSUES.md`** — first
   60–80 lines, then search by ID. **`NOTES_FOR_SENIOR.md`** — last 60 lines, then search.
3. **`docs/plan/01_CONTRACTS.md`** (frozen) and only your own `docs/plan/02`–`08` task file.
4. **`TOOLCHAIN.md`** and **`CONTRIBUTING.md`** — interpreter/SHAs and commit/PR rules.

`docs/START_HERE.md`, `docs/INDEX.md` and `docs/CODE_MAP.md` are lookup surfaces: consult on demand
and grep them; a new doc or module gets an INDEX (and CODE_MAP) line in the same commit. Do not
bulk-read `docs/research/**`, `scratch/**` or the Fable reports. Any document over ~100 KB (or ~600
lines) is grep-only. Stuck: `docs/plan/10_TROUBLESHOOTING.md`, then `NOTES_FOR_SENIOR.md`.

## The 8 hard rules

1. **Never modify an installed HornLab, Boundary Lab, BEAT or Julia file directly.** Owner
   amendment 2026-10-24: **DO** change Magnus's packages (above all for higher-frequency GPU
   solves) via the pinned forks in `docs/guides/FORKS.md`; rule 2 still forbids writing a new
   solver/mesher from scratch. If an installed file looks broken, write it into
   `NOTES_FOR_SENIOR.md` and stop that line.
2. **Never write a BEM/FEM solver, mesher, gmsh writer, Green's function or plotting library.**
3. **Never invent a parameter name, config key, tag number or unit.** They come from the schemas
   in `01_CONTRACTS.md`. Missing one = contract gap: `NOTES_FOR_SENIOR.md`, then stop.
4. **Never change a frozen contract.** `01_CONTRACTS.md` is frozen.
5. **Only create or edit files you own.** Read anything; for another lane's file, append the exact
   change to `NOTES_FOR_SENIOR.md` (append-only for everyone).
6. **Paste real terminal output.** A checkpoint without pasted bytes is not done.
7. **Never loosen a tolerance, skip a test, add `pytest.mark.skip`, or widen an assertion** to make
   something pass. A weakened passing test is a trap.
8. **Blocked twice on the same error: stop.** Append a dated block to `NOTES_FOR_SENIOR.md` and
   report; do not improvise an architecture.

## Product size policy (owner amendment 2026-11-30; mandatory)

For NEW v11+ scored searches and screening campaigns, product size is a soft objective,
not geometry validity. Read [SIZE_POLICY.md](docs/knowledge/SIZE_POLICY.md).
Use the existing brief envelope with explicit enforce: false, max_utilization: 1.30,
sanity_max_mm: 1200 and soft_penalty: {weight: 1.0, tolerance: 0.05}.
Do not hard-code product-box refusal or clamp a geometry merely to fit it; preserve physical
validity and actual resource/safety guards. Larger than product box is not a refusal.
An owner-approved different ceiling, penalty or legacy hard/unpenalized experiment must
carry a specific --size-policy-exception REASON; never invent approval. Validate the
RESOLVED config (including embedded brief/CLI overrides) before queueing with
.venv/Scripts/python.exe -m hornlab_search.search.campaign_size_policy --config PATH.
Never change
historical run briefs or mix size scores on resume. Do not launch size5 metric-composite
or Pareto BO until objective parity is implemented and tested. Follow the linked contract
for tests and the CPU-only night dry-run. Older contradictory guidance is superseded.

## Owner amendment 2026-12-16: mesh policy for new freestanding horns

New freestanding campaigns (native, GRID, rolled, sculpted, asymmetric) use **`mesh.rear_res_factor: 3.0`** and the thickest outer
wall of **5, 4 or 3 mm that does not fold**. The aim is a coarse rear surface that never crosses itself or the front face; thickness
is not a goal (owner, 20:59, replacing the 8 mm of 18:19, which turned inside out behind every rolled lip tested). Never bend the
interior to fit a wall. `mesh/grid_build.py` counts folded cells, warns, and stores `outer_folded_cells`: prefer 0, but keep and log a fold left at 3 mm;
re-solves moved the score by 0.02-0.06, so it is never a reason to refuse a horn.
Keep the bore at 6 EPW and keep the curvature and clearance guards. **16 kHz** is the routine solve ceiling; a screen with a lower top
keeps sizing to its own top. Extended-HF studies the owner asks for are exceptions. CAD/STEP, MEH and enclosure routes keep their own
handling. Write it in with `.venv\Scripts\python.exe -m hornlab_search.mesh.policy CONFIG --out NEW.yaml`. Absent-key defaults stay
1.0 and 3 mm: they identify stored runs. Never change the policy inside a resumed campaign.

## Owner amendment 2026-12-17: horn shape check and complete speakers first

- **Slice every new horn shape before it is queued:** `.venv\Scripts\python.exe tools/horn_sections.py CONFIG_OR_RUN --png OUT.png`; research families
  call `check(inner)`. Look at the picture. Check the start, samples across the knob ranges, and the best horn after about 20 solves.
  Scores do not see shape: two searches improved for hours while their corners ran 47 and 149 mm ahead of the top.
- **Wall centrelines pinch in toward the driver axis. They never bulge out into a trench.** Top and bottom edges are never behind the sides, and
  corners never ahead of the top. A warning means fix the shape or its limits, or ask the owner. It is not a score refusal.
- **Straight throat, owner 2026-12-29 (replaces "no cylinder first"):** a nearly straight throat section is allowed if a fine frequency sweep shows the
  beam holds to the top of the band. The usual frequency list is too coarse there: it hid a beam closing from 77 to 60 degrees between 11.6 and 12.7 kHz
  ([how to sweep](docs/knowledge/typologies/throat_constriction.md#rules-for-a-correct-build)).
- **Complete speakers come first** for the reference two-way: box, woofer and horn solved together, about 20-28 frequencies dense near the crossover,
  with delay, gain and slopes solved per design. Horn-alone searches support that work; they do not replace it. Prefer horns that wrap round the woofer.
- **At most 60 solves per search** in the current pass. Ask the owner before going longer.

Evidence and patents: [queue review](docs/evidence/reference_speaker_2026-12-14/QUEUE_REVIEW_2026-12-17.md), [throat guide](docs/knowledge/typologies/throat_constriction.md).

## The three silent killers

BEM returns smooth, plausible, wrong answers instead of crashing.

| Killer | Guard |
|---|---|
| Wrong `mesh_scale` — mesher writes metres; beat's `0.001` is its mm example | `SolveConfig(mesh_scale=1.0)`; `mesh/build.py` asserts bbox 0.02–5.0 m |
| Quadrants vs symmetry flag disagree | Both derive from one source and are tested together |
| DI from cuts labeled as real DI | `MetricSet.di_source` is `"balloon"` or `"cuts_estimate"`; no checkpoint passes on `cuts_estimate` |

## Research grounding (before typology/shape work)

Adding or changing a typology, generator, shape law, mounting, multicell/septa geometry, a
brief-for-a-new-typology, or an objective/directivity term encoding a NEW acoustic priority runs
`hornlab-typology-research` FIRST: primary sources, corrected claims, a validatable construction,
experiential reports — before code; cite an existing dossier if it covers it. Lanes without skills
apply this plus the WP9b 9b.0 standard (`docs/research/senior_pass_2026-10-24/04_IMPLEMENTATION_PLAN.md`).
R9 binds: nothing ships under a published name without a verifiable reference; routine
config/GPU/evidence work skips it.

## Push rule (forever)

Every pushed commit updates `docs/CONTINUITY.md` and `docs/ISSUES.md` in the same commit: a new
dated CONTINUITY entry at the top (newest first) with a refreshed status block, and ISSUES mirroring
open GitHub issues (ID, title, status, owner, plan reference). A push that does not touch both is
wrong. Logs rotate monthly: pre-current-month entries move verbatim to `docs/history/` with
`docs/history/manifest.json`. Branches `task/<NN>-<slug>` / `fix/<slug>`; conventional commits with
subpackage scope; PRs into `main` only with the complete unedited checkpoint output in the body.

## Tests

Offline `pytest` runs in CI (Python 3.12); solver/GPU/mesher tests are marked in `tests/conftest.py`,
deselected in CI, run locally and pasted into PRs. The `slow` marker is legacy (one test still
carries it; `pyproject.toml` declares it); the standard run deselects it.

**Owner amendment 2026-12-01 — native work is a separate category, not part of the standard
offline suite.** Real mesher/CAD/native-geometry and real-solve tests carry the `native` marker
(applied automatically in `tests/conftest.py` to every `requires_mesher` / `requires_beat` /
`requires_bempp` / `requires_build123d` / `requires_ribs` test, plus the ungated real-preview
modules). The standard full offline run deselects `native`; it is never deleted or skipped and
still runs in its own category before checkpoints/releases and when diagnosing those areas.
This supersedes the 2026-11-13 "everything in one fast lane" decision; it separates categories,
it does not weaken or remove any assertion.

**Owner adjudication 2026-12-09 — capability lanes and interpreter identity.** Optional-capability
skips are valid only in an explicitly reduced-capability lane. A fully provisioned integrated
validation lane sets `HORNLAB_REQUIRE_CAPABILITIES=1`; a missing mandatory capability (for example
`ribs` or BoTorch) then FAILS the gate, it does not skip. `tests/conftest.py::optional_capability`
implements that contract and `tests/test_capability_gate.py` pins both behaviours. The canonical
matrix is production `.venv` (mesher/CAD/`ribs`, no BoTorch) and the sanctioned
`bayes-venv` (Torch/BoTorch/GPyTorch); do not create a third dependency architecture. Name the
interpreter and imported checkout in every validation report. Provisioning `[qd]` into the Bayesian
runtime requires the recorded dependency/rollback evidence in
[`docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md`](docs/handoffs/TEST_INFRA_OWNER_DECISIONS_2026-12-09.md);
a pip dry run alone is not numerical-equivalence evidence.

**Generator replay identity.** `rows_bb_v1` (and other family) implementation digests hash the
generator source files. Editing `design/generators/grid.py` (or its hashed siblings) changes the
digest and can orphan saved recipes. An older digest is accepted ONLY through
`rows_bb_v1_replay_allowlist.json`, written solely by
`tools/geometry/rows_bb_replay_parity.py --write-allowlist` after every saved design with that digest
rebuilds byte-identically. Never manually whitelist a digest or weaken the provenance check. The
2026-12-09 adjudication reverted a report-only grid memory change to restore the accepted `3c0e…`
digest; re-apply any such optimisation only with a fresh native parity run on an idle queue.

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck and not native" -n 6 --dist loadscope -p no:cacheprovider
.venv\Scripts\python.exe -m pytest -m "gpu"     # separate terminal, concurrent
.venv\Scripts\python.exe -m pytest -m "native"  # separate category: meshing / CAD / real solves
```

Do not use `-n auto` or drop the thread caps (six BLAS pools inflate the suite ~1.8×). After an
interrupted solve, `hornlab-search gpu-clean` before the next measurement. Analytic expectations
(cardioid 180.0°, dipole/cardioid DI 4.771 dB) are written in advance; a failure is information.

## GPU / Julia hygiene (applies to every agent)

Persistent Julia hosts hold ~1 GB VRAM each; stale hosts cause false OOMs and 5–10× slow solves.
**Before any measurement:** `hornlab-search gpu-clean`; confirm VRAM near idle and record the
~0.3–0.5 GB desktop baseline; **never `taskkill /IM julia.exe`** (it leaves the host alive and can
kill another lane). One measurement per fresh process; record the baseline next to every peak;
**never two GPU jobs at once** (one CUDA solve; a CPU-backend search may run beside it); poll
`nvidia-smi` from a separate thread; record `\GPU Process Memory(*)\Shared Usage` (Windows hides
spills); `gpu_lock` defaults to `warn`, so set `HORNLAB_GPU_LOCK=refuse` for nights, measurements
and checkpoints, and never delete `runs/.gpu.lock`. Two-lane identity: `HORNLAB_BEAT_WORKER_DIR`
(`runs\lanes\{gpu,cpu}\workers`) plus `runs\.cpu.lane.lock`; never touch a live-locked lane. Run
scripts clear their workers; a crash/OOM counts only after it reproduces clean (`hornlab-gpu-job`).

## Agent routing and skills

All agents use the project preset `ollama-cloud-flash` (models `ollama-cloud/deepseek-v4.1-flash`) in
`.opencode/oh-my-opencode-slim.json` (mirror `Hrns/.opencode/oh-my-opencode-slim.json`; keep the
preset blocks identical; owner decision D-13, 2026-12-10: adopted over `opencode-go-max`). Background concurrency
is not a config key on this plugin version (native lifecycle); the hard cap here is 3 concurrent
writers, and one GPU solve at a time. The project config is only active when the installed plugin's
own validator passes: `node "$env:USERPROFILE\.cache\opencode\packages\oh-my-opencode-slim@3.0.8\node_modules\oh-my-opencode-slim\dist\cli\index.js" doctor`
must exit 0 — a rejected project layer silently falls back to the global preset.

Skills (`.claude/skills/`): `hornlab-gpu-job`, `hornlab-night-queue`, `hornlab-evidence`,
`hornlab-shape-check`, `hornlab-search-economy`, `hornlab-render`, `hornlab-acoustic-grounding`, `hornlab-directional-sculpt`,
`hornlab-typology-research`, `hornlab-brief-scoring`, `hornlab-generator-family`, `hornlab-find`,
`hornlab-research-routing`, `hornlab-acoustic-integrity`, `hornlab-system-integration`,
`hornlab-archive-selection`, `hornlab-test-targeting`, `hornlab-meh`.
Domain specialists (project config, `agents.<id>`): `horn-acoustics`, `horn-geometry`,
`horn-optimization`, `horn-systems`, `horn-research` (read-only) and `horn-verifier` (read-only).
They are advisory routing plus explicit skills; they do not add scientific authority.
Claude Code has `horn-geometry`, `horn-research` and `horn-verifier` in `.claude/agents/`.
Umbrella sessions get the skills through `Hrns/.opencode/opencode.jsonc`; verify with
`opencode debug skill`. If a skill is unavailable, move to the canonical checkout (see
`docs/guides/AGENT_BOOTSTRAP_CONTAINER.md`).

**Current state / versions:** `docs/ACTIVE_STATE.md` + `tools/night_status.py`; a dated handoff is
not routing. Objective versions live in `hornlab_search/objective/versions.py`; never enumerate them
from memory, and never rank J across versions.

**BO geometry and identity:** before expensive BO candidate generation, run the bounded CPU-only
`tools/bo_compare/preflight_geometry.py --config <yaml> --pool-size 2`. Cheap pass is not mesh,
acoustic or study readiness. Register via `family_registry.py`; follow `hornlab-generator-family` and
`hornlab-search-economy`. Shared brief and bounds alone cannot prove cohort compatibility.

**sigma0 rule:** sigma0 and bound width are one measured decision — never ship sigma0 ≥ 0.25 with
>8 free keys or global bounds; run `tools/search_preflight.py`'s sigma sweep before queueing and
pick sigma0 for ≈≥20 % expected in-basin hits.
