# QD archive elite selection - parent decisions (QD0)

Dated 2026-12-16. Parent: LRTH orchestrator (senior HornFab integrator). Status: in progress; no GPU
authorization, no production objective change, no queue mutation, no shared index rebuild.

## Evidence & checkout baseline

- Canonical checkout: `C:/Users/hunte/Hrns/hornlab-search`, branch `task/rev55-sci-2026-12-11`,
  HEAD `2cbdeb4f` (dirty with other lanes' active edits; not touched/resetted by this work).
- Active GPU campaign: reference speaker P3 (`p3_saddle21_20261216`, run
  `20261216T194100Z-screen-fafb6c`) is owned by another lane. This work is CPU-only, 1-2
  workers, BLAS/OMP threads 1; it does not touch `runs/.gpu.lock`, queue files, solver, mesher,
  or production objectives.
- Pinned census source: `runs/explorer/live.db`, opened `mode=ro` in one consistent read-only
  transaction. The live database is actively swept by the Explorer owner; we do NOT read it
  downstream. We export a frozen census ledger + digest under
  `scratch/qd_archive_2026-12-16/` and record the revision/content_sha at export time.
  Rationale: the 2026-12-11 snapshot predates the verified HF16K, 25.4 mm and 12-14..16 runs
  that the handoff and owner question depend on. `runs/explorer/CURRENT` is not changed.
- Frozen descriptor/feature evidence: indexed `curves_blob`/`features_blob` from live.db is
  used only for exhaustive candidate census. Raw `response.npz`, `mesh.msh`, `mesh_meta.json`,
  `design.json`, `status.json` and run `config.yaml` are read for geometry records and for raw
  replay of every selected row and nearest competitor.

## Adjudication of handoff weaknesses (decided before seeing winners)

1. **Cross-context pooling must be refused, not hidden.** The previous scan's 4,838-row query is
   one coherent stratum (screen, grid `500093b8cb6508f2`, 10 m, radius 18 mm = 36 mm exit,
   `conv_key 04050540f2f7`, freestanding, 80x50 brief family). It is NOT the whole target space:
   the same query excludes 25.4 mm exits, 80x60 profiles, 2-inch exits, other grids and dense HF
   tiers. Decision: define explicit per-stratum cohorts; never rank across grids, exits, profiles,
   distances, source-motion/conv keys, mounting scope, solver/backend or score identities. The
   primary portfolio uses the 36 mm / 80x50 / 10 m stratum and labels all other strata separately;
   slot allocation across strata is explicit and not a global numeric rank.
2. **Evidence tier is explicit.** Most of the archive has 8 kHz max support. A strong 8 kHz
   midband horn is NOT HF-verified through 16 kHz. Tiers: `verified_16k` (stored bins to >=15.5k
   with uncensored support), `provisional_12k7` (stored bins >=12.5k), `provisional_8k`
   (midband only), `other/unsupported`. Missing HF is `unavailable`, never a silent pass or fail.
   HF-supported failures (severe narrowing/lobes/censored crossing) are flagged and excluded from
   the fully-qualified HF tier, never averaged away.
3. **Loading from the index is Re-only and sparse.** Indexed `re_z` supports screening only;
   Im(z), peak/valley/resonance and dense 700-1100 Hz support require raw replay. No universal
   `Re >= 0.5` gate or "high Re = good coupling" claim; report actual bins/count, min/mean Re,
   signed reactance and support for finalists and nearest competitors.
4. **Score identities stay separate.** Native J/F/L_spk/objective versions/briefs are recorded
   and never pooled or rescaled into a new "fitness". The selection view is an explicit,
   versioned preference over raw measured columns (H/V RMS about own mean, window miss, HF,
   loading, off-axis, size) within compatible strata. J is not used to select.
5. **Geometry reconstruction is a cached descriptor, not a solve identity.** Geometry records
   use `geometry.record.record_for_design` in the existing record-v2 sampler, or the existing
   descriptor cache key; refusals/non-single-sheet/unknown symmetry are typed and never replaced
   by a generic shell or bbox. Exact duplicate, approximate proximity, and acoustic equivalence
   are separate predicates. No single-linkage chaining: redundancy requires direct
   representative-to-member predicate and a material acoustic-difference veto.
6. **No human pair labels exist for calibration.** We can validate zero false merges on
   deterministic synthetic/known hard negatives and measure data-derived acoustic-veto
   disagreements on actual near pairs, but we cannot claim a human-labelled <=5% false-merge rate.
   Decision: geometry proximity is opt-in/provisional; primary selection uses a conservative
   distance policy and exact geometry-redundancy veto; report held-out limitations honestly.
7. **No 80x60 production policy key is invented.** `HOME_POLICY_V1` is the approved 80x50
   policy. For the 80x60 cohort we compute raw H/V means/RMS and label any 80x60 window
   comparison as a proposed research view in the policy manifest, not a registered production
   profile.
8. **Pareto saturation and scalar lottery are both refused.** Primary selection is deterministic
   quality-constrained greedy max-min on calibrated geometry distance with lexicographic ties,
   plus explicit anchors. Within-niche fronts use declared physical epsilon axes and report full
   metrics; alternative views (loading-first, compact-first) and baselines (score-ordered
   suppression, CVT elites, one-per-run/family, dimension-only, old portfolio30) are computed on
   the same pool with equal K where comparable. No distance added to J with magic coefficients.
9. **Contaminated cache rows quarantined.** Runs `20261026T020452Z-screen-03ede0`,
   `20261025T191415Z-screen-335571`, `20261121T031239Z-screen-5f5b94`,
   `20261214T173611Z-screen-b2e150`, `20261214T173647Z-screen-bccf9f`,
   `20261214T173717Z-screen-6d66af` are excluded by policy (`cache_collision_quarantined`).
   **Zero rows from these runs occur in the frozen primary cohort**, so none were available
   to retain as controls here; the predicate is unit-tested (evidence:
   `docs/evidence/acoustic_audit_senior_review_2026-12-14/CACHE_COLLISION_AUDIT.md`).
10. **No weak fill.** Stop below 30 if qualified nonredundant designs run out. Every excluded
    qualified row must map to a selected representative or an explicit unrepresented-niche /
    rejection reason. No family quota, no forced quota per mechanism, no size hard refusal.

## D-QD0-11: display slot allocation (recorded after denominators, before winner inspection)

Pinned census (live.db revision 3210, content_sha cd7ce98a..., 7,200 ledger rows) gives these
acoustic-qualified denominators (raw W1 HOME_POLICY_V1 floor, `max_rms_deg=5.0`, H 75-85, V 45-55):
primary 36 mm/80x50 grid 500093b8: 1,919 of 5,216; 25.4 mm/80x50 grid 526f5533: 1 of 152;
36 mm/80x60 grid 110dc229 (research V 55-65 view): 71 of 527; grid 8886144e: 49 of 75; grids
3d4a51e9/1a42500e/856d/ e2bc/dd18/2in control: 0 qualified at the floor. The 5-degree floor is a
screening reference, not an owner gate; the zero-qualified strata are reported, not rescued.

Pre-winner display allocation (policy v1, total cap 30): primary 24, x12p7_80x50_g526f 2,
x18_80x60_g110dc 2, x18_80x60_g8886 2. Unused slots stay unfilled; no weak fill. All secondary
strata remain separate contexts (different grids/profile views), never pooled in a global rank.

## D-QD0-11 supersede note (final counts, 2026-12-16 audit refresh)

The pre-winner figures in D-QD0-11 were from the first 5°-floor pass and are superseded by
the frozen final policy: ledger 7,198 rows; primary acoustic-qualified 2,237 (the 5° RMS floor
was removed per owner amendment; 1,919 was the floor-pass count); final display caps primary
25, x12p7_80x50_g526f 2, x12p7_80x50_g3d4a 1, x18_80x60_g8886 2, others 0 (total cap 30);
x18_80x60 g110dc/g856d/e2bc research-only flagged `scale_relabel_unverified`. Final selected
27 (25 primary + 2 g8886); 3 slots unfilled.

## D-QD0-12: portfolio quality envelope vs qualification floor (recorded before selection)

- Qualification floor stays categorical (clean identity, complete valid W1 HOME_POLICY_V1,
  H 75-85 / V 45-55, no in-band multilobe island, finite loading support, not quarantined/known
  control). Owner amendment 2026-12-14 is honoured: no hard RMS qualification gate; 4/5/6 deg
  results are reported as sensitivity/soft flags, not hidden gates.
- Displayed portfolio admissibility additionally requires worst-plane RMS within the best in
  that stratum + 1.0 deg regret band AND within a declared 5.0 deg soft envelope, or an
  epsilon-Pareto extreme inside that envelope. Anchors are drawn only from this admissible
  set; a poor candidate is never rescued by a niche. This is why 25.4 mm/80x50 strata (best
  worst-RMS 10.4/14.0 deg) contribute 0 displayed rows and slots stay unfilled.
- Loading preference is a deficit from the 0.5 diagnostic reference plus lower |Im| tie-break,
  not a reward for highest Re. Raw complex z_throat is reported for selected/competitors.
- Raw exact screen (measure_home) is authoritative for qualified rows; indexed reconstruction
  remains a census/parity check only. Parity on 2,311 rows is ≤1.4e-14 (0.0 at 4 dp).

## D-QD0-12 addendum: loading sparse and audit repairs

All selected rows have only 2 stored bins in 700-1000 Hz; loading numbers and the loading
anchor are **sparse screening** values, not dense-verified coupling/resonance evidence. Dense
sampling is reserved for the QD6 price-gated batch. Audit repairs: CENSUS policy hash refreshed
from frozen ledger under final policy (canonical `6b5ab955…1b4b5`; `policy_v1.json` file sha
`ecdd593c…`); `selection.json`/`benchmark.json` now carry census revision/content/ledger
hashes; `_relation` requires comparable+symmetry_ok for redundancy; all listed nearest
competitors replayed (111 rows); niche count corrected to 2,200 representatives (2,207 pool
items after 7 exact collapses); lineage non-FAV-010 counts corrected to 367 reps / 209 within
5° / best 2.309°; ATLAS_MANIFEST selection pin fixed to actual selection.json sha; quarantine
wording corrected (0 quarantine rows in frozen primary cohort; none retained as controls here).

## D-QD0-13: independent review dispositions (acoustic, geometry, optimization)

- Acoustic (Agent A): adopted grid-pinned cohorts; 856d/110dc/e2bc marked research-only
  `scale_relabel_unverified`; 16 kHz archive near-empty, so all selected rows are labeled
  `provisional_8k`, never HF-verified; controls e914a2d42736, 024a01a2a8da, 570524569ede not
  promoted; 526f a7/a14.5 variants excluded from the a2 stratum by brief filter; exit-angle
  source cap not fully recorded in live key remains an open context gap (selected set verified
  source_auto_angle 2.0 / radius 18 in mesh_meta at raw replay).
- Geometry (Agent B): adopted P1 default/P0/P2 sensitivity; 17/17 hard-negative fixtures pass
  in the documented calibration implementation (`calibrate_pairs.py`), **not** in production
  `qd_geometry.py`; production P1 gives 0 redundant selected pairs / min 1.933, documented P1
  gives min 1.994 (both distinct); P1-near acoustic-veto disagreements 0/29 but
  homogeneous/inconclusive; no human labels, so P1 remains provisional/opt-in and no
  exhaustive-distinctness or metric claim is made.
  Record-v2 quarter-only limitation documented; selected rows verified quarter=true. Exact
  duplicate vs approximate proximity vs acoustic veto stay separate; no single-linkage chaining.
- Optimization/math (Agent C): fixed non-equivalent handling (partial/symmetry mismatch stays
  selectable but can never collapse), falsy-zero/missing preference bugs, epsilon moved into
  policy, anchors constrained to admissible pool, loading preference no longer rewards high Re,
  competitors derived from cached selected distances. Still open/documented: coverage-greedy
  counterpart, balanced CVT reference, size vs shape-only niche sensitivity, manifest-level
  5-shuffle test; no k-center/radius/metric language used.
- Lineage concentration (F-open): selected primary set is 24/27 FAV-010 construction relatives.
  Geometry distance calls them distinct (>1.93 pairwise) and no family quota applies, but this
  matches a prior owner criticism. Deduplicated primary representatives: 367 non-FAV-010,
  209 within 5 deg, best worst-RMS 2.309 deg (raw rows incl. mirrors: 370 / 212 / 2.14 deg;
  the 2.14 deg raw exemplar was an exact mirror); a soft broad-lineage attention variant is
  feasible and awaits owner direction (not applied).

## D-QD0-14: artifact freeze

Policy canonical hash `6b5ab9554bcf05de441db9373596b9cbbda62f644aa943dd5559387f92f1b4b5`
(file `policy_v1.json` sha `ecdd593c…`); census revision 3210, content_sha
`cd7ce98a…e9e14`, ledger sha256 `d9150775a27b5cdd243b89460fa134175a09b886577349035dc58097b04fbea3`;
selection sha256 after census-metadata patch
`49cea79edeb1538e8772340603767b808d2ea5b91424a4dc831441e42f82b840`; 27 selected,
27/27 raw replay ok (parity ≤1.4e-14), 111 replay rows total, 27/27 meshes rendered.
G2 remains BLOCKED/provisional; G4 pending owner review and re-audit.

## Corrective wave v2 (2026-12-16, owner review response)

The v1 portfolio/README is preserved as historical evidence; v2 writes new artifacts under
`scratch/qd_archive_2026-12-16_v2/` and new evidence files, and updates this manifest only
after the v2 artifacts exist.

### D-V2-1: expanded archive census and separate contexts
- Re-pinned `live.db` read-only transaction **revision 3491**, content_sha
  `a5b484519879c4aafddfed590f6154d22d04bb12fca8447d5d6b8424c5b1a719`: 40,087 scorable clean
  rows captured; all 80x50/80x60 target-profile rows included (24,237 80x50, 3,456 80x60,
  12,394 other-profile ledger rows with `brief_not_target_profile`).
- Historical 18-frequency grid `addf0f077f2f2e8f` is now included as first-class contexts:
  36 mm/80x50 **509 acoustic-qualified / 12,048 rows** and 36 mm/80x60 **42 / 2,472**; also
  verify grid `f790b6b2c88fe30e`, 12.7 mm-exit grids `526f/3d4a/1a42/3df44`, 80x60 grids,
  f0777d, and 2-inch grids. Research-only flags: `scale_relabel_unverified` grids
  (110dc/856d/e2bc), 2 m/incompatible distance, unknown/non-freestanding scope, other briefs.
- Context key = profile|grid|tier|distance|exit radius|conv_key|size_scope; no pooling across
  incompatible contexts. Display caps (pre-winner, total 30 per portfolio): primary g500 11,
  historical addf 80x50 9, g8886 80x60 2, addf 80x60 2, 526f 1, verify f790 1, 3df44 80x60 1,
  3df44 80x50 1, f0777d 1, addf 2-inch 1; unfilled slots stay unfilled.
- Common-band comparison protocol `common_18bin_250_8000_v1`: exact shared stored bins of the
  18-bin and 24-bin grids, W1 reconstructed with the same kernel and validated against raw
  `measure_home` on the common-bin subset; secondary comparison only, never a pooled ranking
  replacement.

### D-V2-2: production geometry reconciliation (G2)
- `qd_geometry.py` schema v2 now implements: terminal-rim width/height/area/aspect/shape
  semantics; strict forward-prefix rollback (no interpolation across reversal); source exit
  radius+angle hard identity; span/quarter scope guard; symmetry/asym group; exact duplicate
  requires identity match; distance-boundary strict `< threshold - 1e-6` with indeterminate
  band (no collapse); identity key includes span/symmetry/source; missing groups never
  collapse. CVT projection uses terminal metrics.
- Fixtures now call production `qd_geometry.record_descriptor` / `geometry_distance` /
  `qd_selection._relation` (not a separate calibration implementation): 17/17 pass under
  `scratch/qd_archive_2026-12-16_v2/geometry_calibration/`; real-pair calibration/holdout
  proxy validation included; no human pair labels, so G2 remains provisional.

### D-V2-3: mechanism hierarchy, lineage attention and sensitivity
- Provenance hierarchy: broad lineage from parent_id/construction_label; mechanism class =
  provenance category + rollback + forward throat waist + terminal aspect; acoustic behavior
  class from H/V means, RMS band, loading deficit and HF tier. Geometric diversity remains
  the production geometry distance; these four concepts are reported separately.
- Hierarchical selection: stage 1 one best acoustic candidate per mechanism class (ordered by
  acoustic preference inside the unchanged context leaderboard); stage 2 quality-constrained
  max-min geometry novelty. Soft broad-lineage cap tested at 20/30/40/unrestricted; cap is
  soft (never excludes when no alternative admissible candidate exists); context acoustic
  leaderboard remains unchanged and is written separately (`acoustic_leaderboard.csv/json`).
- Sensitivity consensus: 27-variant ensemble (P0/P1/P2 x regret 0.5/1.0/2.0 x preference
  quality/loading/compact_loading) on a declared reduction pool per context; selection
  frequency, consensus (>=70%) and policy-sensitive (<=30%) candidates reported.

### D-V2-4: three separate portfolios
- `acoustic_performance`: quality-first non-redundant per context, no lineage weighting.
- `diverse_mechanisms`: hierarchical mechanism portfolio with default 30% soft lineage cap;
  20/40/unrestricted variants reported without modifying leaderboard.
- `compact_loading_woofer_ready`: compact_loading preference with valid loading screening
  (sparse 2-bin caveat explicit), quality envelope; woofer/installed system evidence marked
  missing rather than claimed.
- Every row retains source/response/descriptor/context identity, confidence tier, rationale,
  acoustic leaderboard rank, nearest geometric+quality competitors, missing-evidence list;
  rejected_controls per portfolio records excluded qualified rows.

### D-V2-5: authorization
- No GPU solve/queue change authorized; QD v2 verification proposal is a priced, owner-gated
  request derived from measured historical per-solve timings, not a launch.

### D-V2 results addendum (post-execution)

- Final v2 portfolios: 26 rows each (acoustic, diverse, compact); 4 of 30 declared context
  slots unfilled (no weak fill). Acoustic portfolio 22 FAV-010 + 4 FAV-008, median worst RMS
  2.34°, mechanisms 3, width median 467 mm. Diverse portfolio 11 FAV-010 + 8 FAV-008 + 4
  hybrid + 2 FREEFORM + 1 OSSE, 9 mechanisms, median worst RMS 3.69°, width median 500 mm.
  Compact 8 FAV-010 + 8 FAV-008 + 5 FREEFORM + 4 hybrid + 1 OSSE, median worst RMS 4.25°,
  width median 499 mm, loading 2-bin sparse.
- Soft broad-lineage attention 20/30/40% all reduce FAV-010 to 11/26 (42.3%) versus
  unrestricted 17/26 (65.4%); further reduction is blocked by admissible/redundant/context-cap
  availability and small contexts with FAV-010-only eligible rows. This structural floor is
  recorded rather than weakening quality; owner may authorize new solves or relaxed envelope.
- Real-pair evidence is a consistency/coverage check, not human calibration: 1,586 pairs,
  424 endpoints/12 contexts, run-disjoint split (0 endpoint overlap), 839 acoustic-veto,
  45 identity-mismatch (all vetoed), 65 P0-defined near-geometry, 637 indeterminate;
  zeros are structural (veto/identity in predicate; near proxy P0-defined). No human labels;
  G2 remains BLOCKED/provisional.
- Sensitivity 27 variants: 9 consensus (≥70%), 45 policy-sensitive (≤30%); exact frequencies
  in `V2_sensitivity_consensus.json`.
- Priced verification proposal (not authorized, stratified across 5 contexts): 12 targets +
  3 repeatability anchors = 15 solves, 22 frequencies, ~9.36 GPU-min lower-bound historical
  estimate and ~0.02538 GB disk.
- 63 unique selected designs; raw replay 63/63 ok (232 rows incl competitors); common-band
  60/63 ok (3 unavailable), max raw delta ≤2.66e-15; atlas 78 rendered portfolio rows, 0
  failures, 18 phone JPEGs max 713 KB.

## Scope boundaries

- Implement read-only CPU stages QD0-QD4 (census, acoustic screening, geometry descriptors,
  selection, comparison atlas). QD5 Explorer integration and QD6 prospective GPU validation are
  prepared as plans/configs only, not launched. No new acoustic solve without explicit owner
  approval and a priced batch.
