# Horn + woofer — remaining work and integration checklist

> **Replaced, do not follow.** By [ISSUES](../ISSUES.md). Status checked 2026-12-26: [register](README.md).

2026-12-02 · branch `hornfab-all-2026-11-18` · HEAD `6b475b8d` (in sync with origin)
Scope: only what is still broken, missing, or un-integrated. The correction itself is committed:
`docs/handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md` (numbers, lessons, next-step table),
`docs/evidence/horn_woofer_correction_2026-12-01/` (lane A/B API contracts, lane C geometry audit).

## 1. Integration gaps (do these first; each is a small, bounded edit)

1. **Registry lines are missing.** `docs/INDEX.md` and `docs/CODE_MAP.md` have zero entries for
   `hornlab_search/gui/data_hw_design.py`, `data_hw_study.py`, `data_hw_calibration.py`, the three
   new test files (`tests/system/test_gui_hw_{assembly,calibration,study}.py`,
   `test_calibration_scenarios.py`, `test_crossover_metrics.py`), or the evidence docs
   (`LANE_C_GEOMETRY_AUDIT.md`, `API_lane_a.md`, `API_lane_b.md`).
2. **The superseded evidence still reads authoritative.** `docs/evidence/horn_woofer_system_2026-11-30/README.md`
   still presents the v1 headline (0.377 dB "best point"). Add a top-of-file supersession notice
   pointing at the v2 reports and the closeout. Do not rewrite the historical body.
3. **`docs/favorites/FAVORITES.yaml` is uncommitted and other-lane-owned.** The systems home's
   ★ Favourites filter reads it. Until it lands, favourite state differs per checkout. Merge, don't
   edit.
4. **Explorer asset inventory is uncommitted on its own lane** (`docs/handoffs/HornFab_Explorer_GUI_UX_Implementation_Handoff.md`,
   `docs/plan/HORN_EXPLORER_DESIGN_INTELLIGENCE_2026-12-02.md`). The "Use in system →" deep link
   depends on that join; today most starred designs correctly land on "exact asset not found".
5. **`NOTES_FOR_SENIOR.md` still holds every lane's pending notes** (uncommitted, append-only). The
   exact `score.py` hunks and the `replay_calibration.py` fixed-path request are in it; reconcile
   before the next scientific pass.

## 2. Product issues still open

1. **Directivity tab takes ~25 s to first paint** (48 requests, 5 SVGs at 1440 px, measured on the
   exact case) and trips a `networkidle` wait. Needs request batching or lazy domain drawing plus a
   non-blocking loading state. This is the worst UX defect left in the systems tab.
2. **No LF seat.** 20–200 Hz, excursion, port behaviour and the `lowband12` preset exist in the
   backend but nothing shows a bass view.
3. **Favourites do not join to installed cases** by design hash — 0 honest matches. Either record the
   join or keep the explicit refusal.
4. **3D is a rendering, not a mount.** Support is unmodeled, the driver circle is an area-equivalent
   proxy, the horn hull is envelope-only. Do not present it as a physical fit.
5. **Angular display interpolates.** The 37×7 polar contour is display interpolation; only the
   sampled angles/frequencies are actual. Do not promote it to a measured heatmap.

## 3. Scientific issues still open (unchanged by the GUI work)

1. **No `REAL_DRIVER_INFORMED` or `MEASURED_VALIDATED` record exists.** Every real record is
   `SYNTHETIC_DRIVER_SCENARIO`; absolute SPL and sensitivity must stay withheld. Needs one measured
   or documented 1-inch complex transfer.
2. **Installed-horn identity cannot be checked.** BL's manifest carries mesh paths and the source
   group but no horn design hash/asset id, and `SourceBasis` has no horn-identity field. A production
   check must pass `StagePlanV1`'s linkage; until then the fixed-path demo stays a labelled synthetic
   scenario.
3. **Mesh convergence is only shown at 1000 Hz** (0.085 dB across L0–L3). 1100/1400/1600 spread
   1.17/9.04/14.69 dB and are non-monotone, and **no mesh control exists on the 86 L / 260.5 mm
   intent**, so `dedea434`'s 1400 Hz feature is uninterpreted.
4. **The port radiates at 1400 Hz** in both builds. No 1400 Hz explanation may omit it.
5. **The 5-probe set is not an acoustic axis.** 9.33° below the horn axis, −0.368 ms geometric offset
   between sources, and the library grid default is polarity `+1` with 3 delay steps — the reporter
   scans both polarities and publishes `delay_resolution`, but do not read a `best_point` as "the
   alignment".
6. **One bounded experiment is the next scientific spend** (already specified): reproduce
   `dedea434`'s intent at **L1, 1250–1600 Hz, 5 probes, both excitations**, ~8 min at 84 s/f, with a
   pre-declared |Δ| ≤ 1.0 dB criterion. Nothing else is worth financing before it. No solve is
   authorized by this handoff.

## 4. Validation state to preserve

- Full suite (`tools/agent/test_runner.py --full`, 6 workers, caps pinned): 7094 cases, 62
  failed/errored, 39 skipped — **0 new failing IDs** vs `runs/junit/final_2026-12-02.xml` (73 bad),
  11 resolved, **0 failures** in `test_gui_hw*`, `test_calibration*`, `test_crossover*`.
- `node tests/gui_hw_lifecycle.mjs` ok; browser 10/10 page loads at 1440/768/390 with no console
  errors and no horizontal scroll.
- Re-run after any integration edit: focused HW/system batch → lifecycle harness → one `--full`
  comparison against the baseline file above. Never `--no-verify`, never weaken a test.
