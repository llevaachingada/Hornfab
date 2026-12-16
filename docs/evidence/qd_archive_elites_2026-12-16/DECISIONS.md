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
   `20261214T173717Z-screen-6d66af` are excluded from qualified selection and retained in the
   ledger as `cache_collision_quarantined` controls (evidence:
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

## Scope boundaries

- Implement read-only CPU stages QD0-QD4 (census, acoustic screening, geometry descriptors,
  selection, comparison atlas). QD5 Explorer integration and QD6 prospective GPU validation are
  prepared as plans/configs only, not launched. No new acoustic solve without explicit owner
  approval and a priced batch.
