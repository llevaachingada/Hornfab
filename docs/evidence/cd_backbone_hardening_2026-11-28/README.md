# CD backbone — hardening against the sculpted-throat review (2026-11-28)

Context: [senior integration review of the sculpted throat](../../research/typologies/sculpted_throat_2026-11-25/04_SENIOR_INTEGRATION_REVIEW_2026-11-28.md).
Applies its acceptance checks, its numerical cautions and the newer loading audit
([throat_loading_coupling_2026-11-27](../throat_loading_coupling_2026-11-27/README.md)) to every CD-backbone design. CPU only;
the GPU lane was held by other live searches throughout, so the planned diagnostic solves are staged, not run.

## 1. Geometry audit with the sculpt acceptance checks [measured]

`tools/analysis/backbone_geometry_audit.py` (outside every digest) → [geometry_audit.json](geometry_audit.json), 27 candidates
across `rolled_family_rect_bb_v1`, `klangfilm_lame_hv_bb_v1` and `rows_bb_v1` (Le Cléac'h AR, Le Cléac'h H/V, Iwata AR):

| Check | Result |
|---|---|
| Pinch (min r / r0 over every row's pre-roll) | **1.0000 for all 27**: no candidate constricts below the driver radius |
| Quarter-section area, station by station to the earliest roll-on station | **monotone non-decreasing for all 27** (parents too): no waist |
| Entrance wall angle (driver match), H and V rows | moves ≤ 0.23° (H, `lcar` full strength); V rows unchanged when `bb_v` = 0 |
| Throat station / return / rim displacement | ≤ 5e-15 / ≤ 7e-14 / 0 mm |
| Core extent (stations moved > 0.05 mm) | from 3–12 mm after the throat to the roll-on station; the backbone is a whole-body law, unlike the sculpt's ~42–75 mm core |

So the backbone's HF gains do not come from a hidden constriction or a BLD-style intrusion; the sculpt's "report r_min/r0" and
"a ridge is not a pinch" cautions are satisfied by construction and now by measurement.

## 2. Loading-window robustness [measured]

[loading_windows.py](loading_windows.py) → [loading_windows.json](loading_windows.json). The study rule took min Re z over samples
≥ 880 Hz (including 896.28 Hz); the v11 gate starts at 900 Hz with a log-interpolated edge. Recomputed under three windows:

- **≥ 880 Hz samples and the v11 interpolated-900 Hz window agree on every candidate.** No pass/fail verdict changes.
- Only a "samples ≥ 900 Hz" window (which skips the edge and starts at 1028 Hz) would flip eight failures to passes
  (rolled `h065`, `h065_ri022`, `h100`; five Lamé arms). The loading failures are a genuine collapse at the band edge, near
  900 Hz; the keepers (`rolled_bb_h065_th025`, `rolled2_bb_h065_th025`) pass under all three.
- Gap: the cd_variants results store no Re z curves, so those 11 candidates were not re-checked.

## 3. Digest guards

`tests/test_cd_backbone_digest_pin.py` pins the kernel and adapter **file bytes** (not absolute digests: the Lamé parent folds
numpy/scipy versions into its digest, the same reason `test_klangfilm_hv_digest_pin.py` pins bytes), checks the digest recipe,
and records that `rows_bb_v1` hashes `grid.py` / `profiles.py` / `throat_hv.py`. With the backbone, parent and throat-sculpt
suites: **55 passed, 0 failed** (`runs/cd_backbone_hardening_tests.xml`).

## 3b. Saved rows_bb_v1 designs no longer rebuild [measured]

`rows_bb_replay_check.py`: at HEAD (`82c03055`, after the other lane's `fae94e99` grid.py commit) the `rows_bb_v1` digest is
`d6fb8c3a…`; the saved cd_variants designs carry `344c386e…` and are all refused by the adapter. The rolled and Lamé backbone
kinds are unaffected (their digests do not include `grid.py`). Fix belongs to the integrator: a digest that binds the
rows-generation functions actually called, or a recorded replay under the new digest.

## 4. Extended-band diagnostic (staged, predeclared, not run)

The sculpt lane's checklist asked for a 12 kHz look and never ran it. Configs
`examples/typologies/cd_backbone_xband_2026-11-28/` (both rolled bodies, control and keeper) set `target.band_hi_hz` 12000 and
`solve.freq_grid` 2–12 kHz at 6/oct (17 points, mesh f_max 12 kHz, 6.6–6.8k DOF, all fit). Queue
`docs/queue/cd_backbone_xband_2026-11-28.yaml`; run it only when the GPU lane is free. J is not comparable; read widths only.

Predictions written now, before any solve: both keepers stay wider than their controls at every bin from 8 to 12 kHz; the keepers'
H at 10–12 kHz falls below 62° (a 36 mm source and a ~36° conical body are expected to start narrowing above 8 kHz); V stays
within ±3° of the controls.

## Reproduce

```powershell
.venv\Scripts\python.exe tools/analysis/backbone_geometry_audit.py examples/typologies/cd_backbone_2026-11-25/rolled_bb_h065_th025.yaml --json out.json
.venv\Scripts\python.exe docs/evidence/cd_backbone_hardening_2026-11-28/loading_windows.py
.venv\Scripts\python.exe -m pytest tests/test_cd_backbone_digest_pin.py tests/test_cd_backbone_geometry.py -q
```
