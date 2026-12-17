# QD archive elite selection — v2 corrective wave report

Dated 2026-12-16 ET. Parent: LRTH orchestrator. Status: **CPU-only corrective work executed;
three revised portfolios, comparative evidence, calibrated production geometry fixtures/real-pair
proxy validation, sensitivity consensus and v2 atlas generated; no GPU solve authorized; G4
owner review and independent re-audit pending.** v1 evidence is preserved; this report and the
`V2_*` files in this folder are additive.

## 1. Expanded candidate discovery (deficiency 1)

- Pinned read-only `live.db` transaction: **revision 3491**, content_sha
  `a5b484519879c4aafddfed590f6154d22d04bb12fca8447d5d6b8424c5b1a719`; captured **40,087**
  scorable clean rows in `scratch/qd_archive_2026-12-16_v2/census_ledger.jsonl.gz`
  (`V2_CENSUS.json`).
- Target profile rows: 24,237 80x50, 3,456 80x60, 12,394 other-profile ledger rows
  (`brief_not_target_profile`); incompatible contexts flagged research-only: 2 m distance,
  non-freestanding/unknown scope, relabel-unverified grids (`110dc229`, `856d4e51`, `e2bc1241`),
  unexpected exits, quarantined runs.
- **First-class historical 18-bin grid `addf0f077f2f2e8f` included:** 36 mm/80x50 **509
  acoustic-qualified / 12,048 rows**; 36 mm/80x60 **42 / 2,472**. Also included verify grid
  `f790b6b2c88fe30e` (12/141), **12.7 mm-exit (25.4 mm diameter)** grids `526f/3d4a/3df44/1a42`,
  80x60 grids `8886144e` (50/73), `f0777d` (9+4), and **25.4 mm-exit / 2-inch** contexts
  `addf…x25.4` (3/495) and `500093…x25.4` (1/65). Note: 8 qualified rows in contexts outside
  the cap table (`952f` 1, `500093…x25.4` 1, `3d4a` 2, `f0777d` 80x60 4) are retained in the
  census/rejected ledger but intentionally not eligible for the three portfolios.
- Contexts are ranked separately (key = profile|grid|tier|distance|exit radius|conv_key|
  scope); no pooled acoustic rank. Predeclared context caps (total 30 per portfolio): primary
  g500 11, historical addf 80x50 9, g8886 80x60 2, addf 80x60 2, 526f 1, verify f790 1,
  3df44 80x60 1, 3df44 80x50 1, f0777d 1, addf 2-inch 1. Each portfolio selected **26**;
  4 slots remain unfilled (526f/2-inch no admissible under envelope; 3df44 contexts descriptor
  config refusals). No weak fill.
- **Validated common-band comparison:** `common_18bin_250_8000_v1` restricts rows to the exact
  shared stored bins of the 18-bin and 24-bin grids and runs the same W1 kernel. Raw
  `measure_home` on the common-bin subset validated 60/63 selected unique rows:
  max |Δmean| = 0.0, max |Δrms| = 2.66e-15; 3 rows on grids without the common bins are
  `unavailable` (never inferred). It is a secondary comparison view, not a replacement for each
  context's native W1 ranking.

## 2. Production geometry reconciliation / G2 (deficiency 4)

`qd_geometry.py` now (schema `qd-geometry-v2`) implements:
terminal-rim width/height/area/aspect/shape metrics (global max no longer defines scale);
strict forward-prefix rollback with no interpolation across reversal; source exit radius+angle
hard identity; quarter span scope guard; symmetry/asym and source groups; exact duplicate
requires record + span + symmetry + source identity; distance-boundary semantics
`distance < threshold - 1e-6` with an indeterminate band that never collapses; missing groups
never collapse; CVT uses terminal metrics; identity key includes span/symmetry/source.

**Calibration fixtures now call production `qd_geometry.record_descriptor` /
`geometry_distance` / `qd_selection._relation`**: **17/17 pass** (`V2_geometry_fixtures.json`).
Real-pair evidence is a **consistency/coverage check, not a human calibration**
(`V2_geometry_real_pairs.json`, evidence class `consistency_check_not_human_calibration`):
1,586 pairs over 424 unique endpoints from 12 contexts (424/2,812 ok descriptors sampled;
run-disjoint calibration/holdout split, 0 endpoint overlap). Labels: 839 pairs with acoustic
veto, 45 identity-mismatch (all also acoustic-veto), 65 near-geometry P0-defined pairs with
no acoustic veto, 637 indeterminate. These counts are **structural**: acoustic veto and
identity guards are part of the production redundancy predicate, and near-geometry proxy is
defined by P0 distance ≤0.5, so zero collapses are forced by construction rather than a
measured false-merge rate; no non-vetoed identity-mismatch pairs occur in this sample.
Identity/span/source guards are exercised by the 17 production fixtures, not by real pairs.
**No human redundant/distinct labels exist**, so G2 remains **BLOCKED / provisional**;
independent human calibration is required before production promotion.

## 3. Four separate concepts and mechanism-aware selection (deficiency 2)

- **Geometric diversity:** production geometry distance Dg/P0-P2 and nearest-neighbour checks.
- **Construction lineage:** broad lineage from parent_id/construction_label (`FAV-010`,
  `FAV-008`, `FREEFORM`, `HYPOTHESIS_HYBRID`, `OSSE`, ...).
- **Acoustic mechanism:** provenance category + rollback/forward + forward throat waist +
  terminal aspect (`sculpted_rosse_v2p|rollback|monotone|landscape`, `fav008_roll|...`,
  `native_freeform|...`, `hypothesis_hybrid|...`, etc.).
- **Acoustic behaviour:** class from H/V means, RMS band, loading deficit and HF tier.
- **Hierarchical selection:** stage 1 one best acoustic candidate per mechanism class inside
  the unchanged per-context acoustic leaderboard; stage 2 quality-constrained max-min geometry
  novelty; context caps enforced; global soft broad-lineage attention cap applied at portfolio
  merge with lineage-balanced non-redundant fallback tail so cap has alternatives.
- **Acoustic leaderboard is unchanged** and published separately (`V2_acoustic_leaderboard.csv/
  json`). No diversity/lineage term changes the native objective or J ranking.

### Soft broad-lineage attention tests (same pools, same leaderboard)

| Limit | selected | FAV-010 | FAV-008 | FREEFORM | HYPOTHESIS | OSSE | max lineage share | mechanism classes | median worst RMS |
|---|---|---|---|---|---|---|---|---|---|
| 20% | 26 | 11 | 6 | 4 | 4 | 1 | 42.3% | 8 | 3.72° |
| 30% | 26 | 11 | 8 | 2 | 4 | 1 | 42.3% | 9 | 3.69° |
| 40% | 26 | 11 | 9 | 2 | 3 | 1 | 42.3% | 9 | 3.71° |
| unrestricted | 26 | 17 | 5 | 1 | 2 | 1 | 65.4% | 9 | 3.69° |

The soft 20/30/40 caps reduce FAV-010 from 17/26 (65%, unrestricted) to 11/26 (42%), which is
above the nominal 30% cap (8/26) — the cap is soft and was exceeded after available
non-FAV-010 non-redundant ordered alternatives were exhausted (bounded per-context ordered
lists of up to 4×limit/64 candidates, context caps, and small verify/80x60 contexts where only
FAV-010 is eligible; `8886` 80x60 selected FAV-008). This structural floor over the bounded
ordered archive is reported rather than weakening quality or adding weak fills; a strict 20%
share would need new solves or a relaxed quality/geometry envelope.

## 4. Sensitivity and consensus (deficiency 3)

27-variant ensemble on a declared reduced pool per context (P0/P1/P2 × regret band 0.5/1/2° ×
preference quality/loading/compact_loading; 697 candidates): 9 consensus candidates selected
in ≥70% of variants; 45 policy-sensitive candidates selected in ≤30%. Full per-candidate
selection frequencies, variant lists and selected-key maps are in
`V2_sensitivity_consensus.json`. Top consensus examples: `96609b84543f`, `b2d354d3d0f6`,
`a35f06dd73ee`, `179a981dad52`, `22fec8f5ebfd` (all 27/27 = 1.00); sensitive examples include
`ce1590c4b473`, `1745a0e89cdb` (8/27 = 0.30), `835b2e984c5a` (7/27 = 0.26) and
`25832c003ace` (6/27 = 0.22), whose membership depends on geometry policy/regret/preference.
Candidate pool per context is capped at 450 to keep the CPU-only ensemble bounded; pool rule
is recorded in the JSON.

## 5. Three separate portfolios (deficiency 5)

All rows carry context, exact source/response/descriptor/record identity, evidence tier,
confidence, H/V metrics, loading (explicit sparse bin counts), geometry, lineage, mechanism,
acoustic behaviour, selection rationale, acoustic leaderboard rank in context, nearest
geometric and quality excluded competitors, missing-evidence list, and raw replay outcome
(all 26 rows in every portfolio are annotated after the replay-attachment repair).
Selected pairs are non-redundant within each portfolio (0/325 per portfolio); the union of
63 has 9 intentional cross-portfolio near pairs (distances 0.22–0.79) because the same horn
may serve different portfolio purposes. Rejected qualified rows are in
`rejected_controls_<portfolio>.jsonl.gz` (scratch, pinned in MANIFEST).
Note: the 5.0° `portfolio_quality_envelope_deg` admission envelope inherited from v1 is a
declared screening/portfolio policy; AGENTS says crossing 5° alone neither rejects nor
qualifies — this tension is flagged for owner confirmation (618 rows per portfolio are
excluded by the envelope).

| Portfolio | n | lineages | mechanisms | median worst RMS | width median/max | loading 700–1000 | notes |
|---|---|---|---|---|---|---|---|
| `acoustic_performance` | 26 | FAV-010 22, FAV-008 4 | 3 | 2.34° (min 1.82, max 5.00) | 467 / 567 mm | Re med 0.55, min 0.31; 14 rows n=2, 11 n=1, 1 n=6 | unchanged quality leaderboard, unrestricted lineage |
| `diverse_mechanisms` | 26 | FAV-010 11, FAV-008 8, HYP 4, FREEFORM 2, OSSE 1 | 9 | 3.69° (1.82–5.00) | 500 / 801 mm | Re med 0.51, min 0.27; same sparse bins | mechanism coverage + geometry novelty, 2° regret band, global soft 30% cap |
| `compact_loading_woofer_ready` | 26 | FAV-010 8, FAV-008 8, FREEFORM 5, HYP 4, OSSE 1 | 7 | 4.25° (2.73–5.00) | 499 / 592 mm | Re med 0.51, min 0.26; sparse | compact/loading preference; lineage attention tradeoff; no installed system evidence |

All selected rows are **provisional 8 kHz** (`provisional_8k`; some verify-grid rows labeled
`verify_grid_8k_provisional`; historical 18-bin rows labeled `historical_8k_18bin_provisional`)
and retain `missing_evidence` for 16 kHz, dense loading, installed system/woofer crossover,
human pair labels and provisional geometry policy. No installed-system performance is claimed.

## 6. Raw replay, atlas, verification price

- Raw replay v2: 232 rows (63 unique selected + nearest competitors), **63/63 selected ok**,
  0 failed; parity vs indexed max |Δ| = 1.421e-14; `V2_raw_replay_parity_summary.json` (full
  records in scratch); per-row replay fields now attached to all 78 selected rows.
- Comparison atlas regenerated from the three computed manifests:
  `scratch/qd_archive_2026-12-16_v2/atlas/` — 78 rendered portfolio rows (63 unique keys),
  0 render failures, 18 phone JPEG sheets (max 713,393 bytes <735 KB), 10-row PNGs and
  `00_overview_v2.png`; `V2_ATLAS_MANIFEST.json` pins all three portfolio JSON hashes.
- **Priced verification proposal (owner approval required):**
  - 12 targets stratified across distinct contexts first (primary/historical/verify/80x60
    represented; 4 per portfolio, deduplicated) + 3 repeatability re-solves from three
    distinct contexts = 15 solves; proposed 22 frequencies (dense 700–1100 Hz + HF
    8/10/11.3/12.7/14.2/16 kHz + midband checks).
  - Price estimate from measured historical `status.json` timings (63 unique selected
    samples): **~9.36 GPU-minutes** (~0.156 wall-hour) and **~0.0254 GB** disk; formula
    `N_solves × (median_mesh_s + 22 × median_solve_s_per_freq)`; explicitly a **lower bound**
    from historical 8 kHz solves (dense 16 kHz EPW/mesh may increase cost); refresh with
    measured t_solve before dispatch. See `V2_VERIFICATION_PROPOSAL.json` /
    `VERIFICATION_PROPOSAL.md`.
  - **No GPU solve, queue, lock or production objective change was made.**

## 7. Evidence limitations and gates

- G0 census/policy/identity: pinned revision 3491; context caps; manifests carry revision/
  content/ledger hashes.
- G1 acoustic: expanded 2,909/2,909 raw screen parity; 63/63 selected replay; 60/63 common-band
  raw equality; loading is sparse (1–2 bins on most selected, 6 on dense f0777d row); 16 kHz
  archive still near-empty and not claimed.
- G2 geometry: production fixtures 17/17 (including a non-vacuous tapered-lip terminal-rim
  fixture) + real-pair consistency check (1,586 pairs, 424 endpoints/12 contexts, run-disjoint
  split, structural zeros documented; **not a false-merge rate**); **no human labels;
  production geometry policy remains BLOCKED/provisional**; 67 errors + 7 refusals from
  generator/config allowlists are typed and excluded, not patched around.
- G3 algorithms: 36 focused tests pass (`tests/test_di_qd_portfolio.py`) + 17 existing
  DI/geometry focused tests pass; determinism, caps, mirror/source identity, boundary semantics
  covered; mandatory half/full topology/render-pytest/human-lineage holdout remain NOT TESTED.
- G4 publication: evidence/ledgers pinned; source/evidence prepared for scoped commit/push;
  owner review and independent re-audit still required before promotion.
- G4 delivery: three manifests + atlas + competitors + rejection ledgers + priced proposal
  produced; owner review and independent re-audit still required before promotion/publication.
- Lineage soft cap did not reach 20% in the archive without weakening quality; owner decision
  needed on whether to accept the 42% structural floor or authorize new solves/relaxed envelope.
- Compact portfolio median width ~499 mm and median worst RMS 4.25° reflect the compact/
  loading tradeoff under the 30% lineage cap; acoustic portfolio should be used for best
  demonstrated performance.
