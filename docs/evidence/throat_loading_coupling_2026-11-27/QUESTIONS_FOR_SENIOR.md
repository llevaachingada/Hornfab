# Open owner/senior decisions — acoustic integrity (2026-11-27)

Recorded, not resolved. Each item changed no production behavior in this pass.

## Release decisions

1. **bb_h study rule.** Keep the implemented rule `min Re(z)` over `f >= 880` with no upper cap and
   the control-relative `-0.1` floor, or revise it? The rule’s name says “from 900 Hz”; the code
   filters at 880 Hz. h065 fails only because of the 896.28 Hz sample. WP5 dense-LF data is required
   before changing it. Current status: historical verdict preserved, dense-LF significance
   `[unresolved]`.
2. **`UNRESOLVED` as a production gate state.** The research evaluator uses
   PASS/FAIL/UNRESOLVED/NOT_APPLICABLE with missing data never becoming PASS. `gate_audit` currently
   collapses missing data into its own boolean/unresolved behavior. Adopting the richer state in
   production is a semantic change and is not authorized here.
3. **Additive `drive()` keys.** WP3 added complex pressure/velocity/current and power keys without
   changing existing magnitudes (original 22 compression tests pass; parity 2.84e-14 dB). Owner
   approval is requested for the owner-visible `compression.py` diff; no magnitude regression was
   found.
4. **Catalog completeness bar.** All 18 registry identities are P12-incomplete because no anchor
   publishes `sd_cm2`. Should `as_compression_driver()` remain strict (current behavior: refuse with
   a missing list), or is a separately labelled bracket/assumed model acceptable for Tier B reports?
   The current WP3 report uses explicit `[inferred]` brackets and records every registry refusal.
5. **Surface-cap impedance as a planar port.** The R0 diagnostic treats `Γ` on a spherical/curved
   cap as a plane-wave reference mismatch, never measured reflectance. Should a surface-cap
   impedance ever be used as a planar-port approximation? Current answer: Tier B only, never
   calibrated, `port_mode_verified=False`.
6. **Authorization.** No WP5 solve lane, WP6 R1/R2, WP7/WP8 or optimizer integration was executed.
   Each needs explicit owner authorization, one GPU solve at a time, and a benchmarked queue.

## Evidence and source issues

7. **Plan count discrepancy.** The plan says “15 anchor drivers”; its annex table has 16 model rows.
   The registry covers all 16, splitting JBL 2451H/J and BMS 4590 into separate 8 Ω / 16 Ω identities
   for **18 YAML entries**. Should the plan count be corrected to 16 model families / 18 variants?
8. **HD1480T conflict.** The specification table says recommended crossover 0.8 kHz; the
   manufacturer description says the diaphragm lowers the minimum to 1.2 kHz. Both are recorded.
   Which is the design limit? No silent choice was made.
9. **JBL 2451 minimum crossover.** The primary PDF says “500 Hz or higher, 12 dB/octave minimum” but
   publishes no separately labelled recommended crossover. `min_crossover_hz` is null. Is 500 Hz the
   intended limit, or should it remain unresolved?
10. **P12 incompleteness.** No anchor publishes `sd_cm2`; BMS publishes separate MF/HF power rather
    than one AES scalar. The catalog preserves nulls. A future owner decision is needed before any
    calibrated driver-coupled claim.
11. **Gate A / FAV run provenance.** WP6 R0 used the stored run dirs it could resolve (26/26 cases);
    the exact run identities are listed in `reflection_r0/README.md`. No new solves were used to fill
    gaps.

## Process notes

12. **Controlling blueprints absent locally.** `HornFab_Acoustic_Integrity_Integrated_Implementation_Blueprint_v2.md`
    and `HornFab_Throat_Loading_and_Driver_Coupling_Implementation_Blueprint.md` were not found on
    disk in the umbrella or checkout. This pass used the user-supplied handoff plan
    (`docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md`) as the dispatch authority. If the blueprints
    contain additional constraints, they should be reconciled before WP5.
13. **Pre-existing uncommitted M1 work.** The working tree contained the 2026-11-27 M1 research
    snapshot hardening changes (docs + `research/*`, `gui/*`, tests) before this pass. This release
    did not stage or edit those files; the parent preserved their uncommitted state. They need their
    own commit/review by that lane.
