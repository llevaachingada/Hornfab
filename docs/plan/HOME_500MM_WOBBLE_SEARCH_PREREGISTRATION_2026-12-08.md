# Pre-registration — 500 mm home horn under 3 degrees of wobble (proposal, NOT authorized)

> **Proposal, never approved.** Status checked 2026-12-26: [register](../handoffs/README.md).

Status: **proposal only.** This document grants nothing: no solve, search, verify, mesh or GPU
lane was run, queued or touched for it. It is the pre-registration that a later GO can point at,
written 2026-12-08 in the `explorer-live-2026-12-08` worktree. The governing goal is
`docs/evidence/home_goal_2026-12-08/README.md`; the registered brief and the field-by-field
decisions are in `docs/evidence/home_goal_2026-12-08/FINAL_BRIEF_AND_RULES.md`.

## 1. Question and falsification

**Question.** Can the recorded `fav008_roll_v2` family produce a 500 mm-wide two-way horn that
holds one constant angle per plane inside H 75-85 / V 45-55 with **<= 3.0 deg rms wobble on each
plane**, at 10 m, under the registered brief, within a bounded local search?

**Falsified for this plan** if, after the budget in §4, no verify-tier solve meets all of:

1. width <= 500 mm and height/depth inside 500 x 390 x 300 mm (size utilisation <= 1.0);
2. H log-frequency mean in [75, 85] deg and V log-frequency mean in [45, 55] deg;
3. H rms wobble about its own mean <= 3.0 deg and V rms wobble <= 3.0 deg (H over 900-8000 Hz,
   V over 1600-8000 Hz, stored -6 dB widths);
4. verify tier (6 points/octave + balloon) and `exact_complete` replay under the registered
   brief's `score_id`;
5. no failure of the loading expectation (§5).

A negative result is bounded by the family, local box and budget; it is not a theorem that no
horn can do it. Conversely, one lucky design does not establish a searchable trend; a repeat
restart or Lane B is the confirmation.

**What would not falsify it:** J improving while wobble stays above 3 deg (that is the
tie/margin problem, not the goal); a screen-tier candidate; a candidate wider than 500 mm
(report the width at which 3 deg is reached instead); a single seed failing.

## 2. What is already established (do not re-litigate)

1. **The library frontier.** 33,760 stored solves have a size and cover the band; **0** of the
   18,185 at <= 500 mm have both planes <= 3 deg with V above 1600 Hz; **22** have both <= 4 deg
   (README 49-57, results.json `library`). The 3 deg target has no stored precedent at 500 mm.
2. **The scoring term is strong enough now.** Under the registered brief, a constant in-window
   plane costs 0.000 J constancy; a 2.89 deg rms plane costs 2.67 J; a 5 deg rms plane, 8.00 J;
   edge-to-edge, 8.00 J (FINAL_BRIEF_AND_RULES §6, validation log §5). The old brief charged
   0.17-1.00 J and let a wandering beam tie a constant one (README 35-43).
3. **The family and its recipe.** `fav008_roll_v2` has exactly eight knobs with hard ranges
   `g_rho_v_mm` 12-28, `g_join_h_mm` 165-215, `g_join_v_mm` 245-282, `g_join_d_mm` 230-270,
   `g_h_entry_frac` 0.15-0.62, `g_h_exit_frac` 0.18-0.62, `g_v_angle_deg` 40-60,
   `g_v_entry_frac` 0.18-0.55; fixed quarter sampling, wall 3.0 mm, `n_phi` 73, `n_s` 257,
   throat radius 18 mm (`design/generators/fav008_roll_v2_family.py:10-13`, `:25`, `:38-47`).
   It is a 1.4-inch family only (throat radius 18 mm is hard-coded). Editing any of its source
   files changes `implementation_digest()` and orphans every saved recipe
   (`fav008_roll_v2_family.py:16-21`); do not edit it to relax a bound.
4. **The recorded search recipe.** The recorded 500 x 390 lineage (e.g.
   `runs/20261203T043221Z-screen-7d4f19/config.yaml`, one of the three seeds) used CMA with
   `popsize 10`, `budget 50` valid, `max_attempts 110`, `sigma0 0.14`, `infeasible_penalty:
   resample_strict`, `beam_cuda`, 73 angles, balloon 1024, 10 m. None of the stored designs
   reached 3 deg.
5. **Height cannot be searched in J.** Every scored V term starts at 1600 Hz; the knee is
   1046-1564 Hz. Height is policy (FINAL_BRIEF_AND_RULES §3). This plan fixes 500 x 390 x 300;
   a 320 mm variant is a different brief.
6. **The below-knee slope rule is not in J.** BK-3 (V follows the woofer's -56.7 deg/oct,
   -52.3..-66.4 over 11 installed cases) is a promotion gate, not a searched term; adding it is a
   new objective version (stop condition).
7. **J is not comparable across briefs.** Any new row must carry the registered brief's
   `score_id`; stored `canonical_j`, the parent brief and the 2026-12-08 drafts are not
   comparable (FINAL_BRIEF_AND_RULES §5).

## 3. What is scored and where

- **Objective:** the registered brief's `objective_v11` J, exactly as `validate_final_brief.py`
  calls it. No weight, tolerance, envelope or grid override in the campaign config; a changed
  brief is a new identity and must be pre-registered again. Load the brief by one canonical
  absolute path: the path string is currently inside `brief_hash` (FINAL_BRIEF_AND_RULES §5).
- **Goal metric:** the Explorer descriptor, not J: each plane's log-frequency mean and rms wobble
  about it, plus the miss outside H 75-85 / V 45-55
  (`explorer/query.py:184-212`, `HOME_PLANES` `:107-111`). The acceptance in §1 is on this
  descriptor because that is what the owner sees; J is the selection objective, and it is
  correlated with, not identical to, the descriptor (constancy is unweighted and starts at the
  plane onset; the descriptor is log-weighted).
- **Fidelity:** screen tier for the search (`beam_cuda`, 73 angles, balloon 1024, the brief's
  screen grid); verify tier (6 points/octave + balloon) for every candidate that is nominated.
  A CD claim requires `cd_status_code == 0` (balloon); a cuts fallback (`1`) is an estimate that
  must be labelled and cannot carry a CD claim (`metrics.yaml:492-505`).
- **Distance:** 10 m. 2 m is a separate list and is not pooled.

## 4. Design, budget and gates

**Lane A (primary): `fav008_roll_v2`, 500 x 390 x 300 mm.** Seeds: the three stored 500 mm
recipes `9df2eed7d038`, `c428ea5e7e6a`, `521ba24f0c73` (each a saved FREEFORM recipe; exact
knobs in its run config). Three restarts, one per seed, 50 valid solves each = **150 valid**.
Popsize 10, `max_attempts 110`, `resample_strict` as recorded.

**Bounds (rule, not values):** for each of the eight knobs, the local bound is the seed value
+/- 25 % of the family hard-range width, clipped to the hard range:
`g_rho_v_mm` +/-4.0 mm, `g_join_h_mm` +/-12.5 mm, `g_join_v_mm` +/-9.25 mm, `g_join_d_mm`
+/-10.0 mm, `g_h_entry_frac` +/-0.1175, `g_h_exit_frac` +/-0.11, `g_v_angle_deg` +/-5 deg,
`g_v_entry_frac` +/-0.0925. Every endpoint is re-validated by the family's own
`validate_search_config` (`fav008_roll_v2_family.py:57-62`); an endpoint that fails is shrunk,
never hand-fixed. A knob at a hard-range edge takes a one-sided bound.

**sigma0 (the AGENTS.md rule).** sigma0 and bound width are one measured decision; never ship
sigma0 >= 0.25 with >8 free keys or global bounds; run `tools/search_preflight.py`'s sigma sweep
and pick sigma0 for >= 20 % expected in-basin hits. This pre-registration fixes the bound logic
and **defers sigma0 to that sweep**. The recorded 0.14 (global bounds, 8 keys) is a planning
value only; the sweep result is recorded before any queue. The local bounds above are narrower
than the recorded global box, so the sweep is expected to move sigma0 down, not up; that is a
prediction, not a shipped number.

**Gate after Lane A:** if the best of the 150 has not improved V(900) by >= 5 deg over the best
seed's V(900) (86.6 deg interpolated, 92 deg nearest bin) at 500 x 390 (the binding constraint for
BK-3, FINAL_BRIEF_AND_RULES §2), stop and report; do not spend Lane B.

**Lane B (conditional, 2 x 50 = 100 valid): `sculpted_rosse_dir_v2p`.** The 400 x 330
`48a606bb82e8` is the closest stored design (H 3.6 / V 2.8, V900 100.6) but its family run fixed
height 330 and freed only three keys (`runs/20261203T041103Z-screen-c874b4/config.yaml`). A
500 x 390 seed and its bounds must be generated and pass the CPU-only
`tools/bo_compare/preflight_geometry.py --config <yaml> --pool-size 2` before Lane B is
queueable. If the preflight fails, Lane B is dropped, not improvised. Lane B runs only if Lane A
passes its gate but misses 3 deg.

**Total ceiling: 250 valid solves.** No concurrent GPU solve; `HORNLAB_GPU_LOCK=refuse`; one
lane at a time; a crashed/OOM attempt counts only after it reproduces clean (AGENTS.md GPU
hygiene). Before queueing, the campaign config must resolve to this exact brief file (no embedded
brief/CLI override) and is validated with
`.venv\Scripts\python.exe -m hornlab_search.search.campaign_size_policy --config PATH`; a
size-policy exception would need a specific owner reason and is not implied here.

## 5. Decision rules (declared before any solve)

- **Nomination.** A design is nominated only on the verify tier with `exact_complete` under the
  registered brief, and only if it meets items 1-3 of §1 on the verify response.
- **Tie margin.** Screen J is not a ranking: the measured screen/verify descriptor shift is
  p90 1.85 deg (`AUDIT_RECHECK.md:60-63`), which at constancy ratio 32 can move J by several J.
  Two verify candidates within the measured verify-pair J shift are reported as a tie, not
  ranked.
- **Loading.** `Re(Z_throat)` must be >= 0.5 from 900 to 5600 Hz (the brief's `loaded_re_z`), and
  the first 0.2 crossing must be <= 900/1.6 = 562 Hz (`lfp_crossover_ratio 1.6`). A candidate
  that wins on wobble but fails loading is reported, not nominated.
- **Below-knee.** BK-1 must pass (V >= 45 in 900-1600). BK-3 is reported: for a candidate with
  V1600 in 45-55, `V900` must lie in `[V1600 + 43.4, V1600 + 55.1] deg` to follow the woofer's
  11-case secant range. A candidate that fails BK-3 is still a legitimate 3 deg horn; it is
  labelled "does not follow the woofer" rather than rejected silently.
- **Size.** Width > 500 mm is allowed by the envelope (soft cost) but cannot meet §1.1; if the
  only 3 deg designs are wider, report the width at which 3 deg first appears and treat the goal
  as falsified at 500 mm.

## 6. Stop conditions

Stop and report; do not improvise:

- The family validator refuses a bound endpoint or a seed (digest/shape law) — fix the box, not
  the family.
- `search_preflight.py` cannot reach >= 20 % expected in-basin hits at any sigma0 <= 0.20 with
  these bounds — do not queue.
- The preflight geometry pass fails for Lane B's 500 x 390 seed — drop Lane B.
- Any request to add a below-knee slope term, a woofer model, or a new objective key — this is a
  new objective version; stop (FINAL_BRIEF_AND_RULES §2).
- Any attempt to rank new J against stored J, `canonical_j` or another brief — refusal.
- Any run without `HORNLAB_GPU_LOCK=refuse` or beside another GPU solve — refusal.

## 7. What this pre-registration does not claim

- It does not claim that CMA-ES beats Bayesian optimisation, TuRBO, random search, or anything
  else. It uses CMA-ES because the family's recorded recipe is CMA; the overnight matched
  algorithm benchmark is a separate study with its own pre-registration. No superiority claim is
  made or implied; a comparison would need equal budgets, seeds and the same brief identity.
- It does not claim that 3 deg is reachable. The library says 0 of 18,185 at 500 mm; the plan is
  designed to make that negative informative.
- It does not claim any hardware, nonlinear, thermal, maximum-output or room behaviour. The BEM
  is linear with an idealised source; the woofer match is evaluated from installed system fields,
  not measured on a prototype.
- It does not authorise a solve. No GPU work was done for this document.
