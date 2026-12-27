# Scientific AI Rev 5.2/5.3 handoff — 2026-12-11

> **Finished, kept as history.** Research results. Status checked 2026-12-26: [register](README.md).

Status: research programme complete. No production module, config, queue, lock or frozen
contract was changed; no GPU solve was launched; the sealed rep3 rows were not used. The
detailed evidence lives under `scratch/scientific_ai_rev3_2026-12-10/` (git-ignored); this
handoff is the durable summary.

## What was established

**Representation dominates model class.** On identical development rows and grouped folds, the
native generator knobs beat the frozen F1/F2/F3 ratios by a wide margin:

| Target | Native knobs | F1/F2/F3 ratios |
|---|---|---|
| FAV008 H-RMS (GP, LOO) | MAE **0.630**, R² 0.881 | MAE 1.962, R² −0.109 |
| Crowe-X LOAD (GP, LOO) | MAE **0.0268**, R² 0.939 | MAE 0.1054, R² 0.164 |

A compact 8–9 descriptor set (body/mouth-separated, dimensionless) loses 1.07–3.22× MAE and is
not a literal shared vector across families. Native knobs remain the modelling space.

**PySR on the native knobs.**
- FAV008 H-RMS: two independent leave-one-root-out structural fits put an interior optimum in
  `g_h_exit_frac` at 0.3949 and 0.3941; a 1-D quadratic cross-check gives 0.380/0.403/0.424.
  A weaker interior optimum in `g_h_entry_frac` sits at ~0.42–0.45. The `(h_exit − v_entry)`
  alignment term and `v_angle` scaling are not stable out-of-fold. Predictive MAE 1.70/1.78 vs
  quadratic ridge 0.80/0.95 on the same splits: PySR is a hypothesis generator, not a predictor.
- Crowe-X LOAD: stable form `1.354/(g_n − g_s)^4 + 0.0476·(g_a_h + g_a_v) − 2.624`; per-fold
  constant refit R² 0.908/0.883, MAE 0.0372/0.0354 (linear ridge 0.047/0.052, quadratic ridge
  0.028/0.021, frozen GP 0.104/0.091). Constants stable; `g_n − g_s` stays 1.41–2.92. Mechanism:
  separate the area exponent from the shape parameter; load rises with total flare angle.

**Closed-pool replay.** The pre-registered isotropic RBF GP with 0 restarts collapses at n≈8–24
in 8-D (34/68 flat steps) and loses to random (+0.0848° simple regret). A healthy Matern/ARD GP
gives −0.0923° simple regret and −0.0239° AUC (2/2/0 signs, 4 paired units) — kernel health and
acquisition choice matter; not production-BO proof.

**TabPFN.** On native knobs: FAV008 is a tie (0.4938 vs GP 0.4975 MAE; GP better rank
correlation); Crowe-X is a clear win (0.0139 vs 0.0203, −32 %). Cost ~0.19 s/row vs ~1e-5 s for
the GP. Offline batch use only; in-loop selection is not justified at this cost.

**Production GP.** ARD Matérn-5/2 on the unit-cube encoding, length-scale bounds [0.005, 4], one
MLL attempt, no restarts, `Standardize(m=1)`, fixed noise. The Rev 5.2 isotropic collapse is not
that configuration, but a bound-pinned flat fit would still pass the current finite-only gates.
Report-only diagnostics (length scales at bounds, posterior variance at the pool, acquisition
spread) are proposed; no model change.

## Dispositions

| Direction | Disposition |
|---|---|
| FAV008 `g_h_exit_frac` ≈ 0.394 / `g_h_entry_frac` ≈ 0.44 interior optima | CONTINUE (prospective test) |
| FAV008 H/V transition alignment | DEFER (unconfirmed out-of-fold) |
| Crowe-X `1/(n−s)^4 + angles` form | CONTINUE (third root required) |
| Compact descriptor representation | STOP as replacement; grammar/3 descriptors CONTINUE |
| C1 coupled directional transition | CONTINUE (executable package ready) |
| C2 body/termination hybrid (`rows_bb_v1`) | DEFER (recipe ready) |
| C3 area/aspect development (`crowe_hv_area_aspect_v1`) | DEFER (recipe only) |
| TabPFN | CONTINUE offline; DEFER in-loop; TabICL STOP |
| Shinka / SALib | STOP / not needed |

## Ready package

`scratch/scientific_ai_rev3_2026-12-10/08_rev53/D_package/` — 10 new FAV008 screen candidates
(two parents × 2×2 `g_h_exit_frac` {0.30, 0.49} × `g_v_entry_frac` {0.30, 0.49}, levels
symmetric about the discovered optimum, plus a centre cell 0.395/0.395) and 2 archived parent
controls. All 10 pass `hornlab-search run --config … --dry-run` (5,295–5,552 dofs, cap 8,900);
estimated ~89 s each, ~15 min screen. Predeclared tests: alignment contrast, centre-vs-factorial
optimum, cross-parent consistency. **Not launched.** Owner authorization and a GPU window are
required; 2–4 verify solves only if the screen shows a clear, consistent improvement.

## Evidence

- `07_review/RESULTS.md` — Rev 5.2 measured results.
- `08_rev53/REV53_REPORT.md` — Rev 5.3 consolidated report.
- `02_pysr/equation_cards/` — two validated PySR cards (Crowe HOLD, FAV008 NEGATIVE).
- `06_replay/`, `03_geometry/`, `03_tabpfn/`, `08_rev53/A_pysr_knobs/`, `08_rev53/B_descriptors/`,
  `08_rev53/tools/` — scripts, logs and JSON.
- `LEDGER.md` — dated decisions and caveats.

## Limits

FAV008 structural CV uses rep1/rep2 only; fd61 is a distribution shift. Crowe-X has two roots
and the form was validated by constant refit, not per-fold structural discovery. The D package is
screen fidelity. No causal claim is made.
