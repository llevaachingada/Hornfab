# QD2 geometry descriptors and neighborhood policy

**Status:** proposed execution policy, 2026-12-16. CPU-only, read-only; no production module,
frozen contract, queue, solver, run or shared index changed. QD2 policy input to G2, not a
calibrated acoustic-equivalence claim. Parent/owner adjudication is required before enabling
approximate grouping.

**Owner/authority:** QD2 geometry lane (Agent B). Read: orchestrator handoff §3 QD2 and §4 G2;
`DECISIONS.md` items 5-6; `geometry/record.py`; `geometry/sensitivity.py`;
`design_intelligence/descriptors.py`; HF16K funnel §3; DI role brief 04; `di-rules-v1` §4.
**Contract/card per lineage:** record contract
`scratch/fable_architecture/CANONICAL_SURFACE_CONTRACT.md` §2-§9, §12 (`record-v2.0`,
`desc-v1.0`); cards `osse_ath.md` (OSSE/R-OSSE), `favl_canonical.md` (`osse_rollback`),
`sculpted_rosse_crowe.md` (sculpted v2p/p3 local), `rolled.md` (rolled),
`experimental_morphs.md` + `FAMILY_MAP.md` (`canonical_record_v2`). `FAMILY_LAWS.md` §1/§4 remain
law; a family label is never a hard separation by itself.
## 1. Three separate identities

- **Exact geometry:** equal `record_sha256` **and** equal span class, source-exit class,
  `sampler_version` and record shape. Sampled inner-surface identity only; no outer-solid,
  wall-thickness, buildability or acoustic claim. A mirror/copy is not a vote and creates no
  lineage.
- **Approximate proximity:** grouped normalized distance `Dg` (§3-§4). `Dg <= 1` is a proximity
  band, not equivalence; **collapse requires `Dg < 1`**, and a value within `1e-6` of 1 is
  `indeterminate`, not redundant.
- **Acoustic equivalence/material veto:** a measured material difference vetoes collapse even at
  `Dg=0`; missing/incomplete acoustic evidence means **no redundancy claim** (§5).
## 2. Descriptor groups from record-v2 canonical data (mm and deg)

All lengths are absolute realized mm, never knob intentions. Use the **terminal rim** (last
sampled station at maximum normalized arc length), not a global maximum, for mouth W/H/area.
Store the global maximum separately as `max_aperture`; it is not the mouth.

| Group | Exact fields | Support / validity rule |
|---|---|---|
| `scale` | terminal `W`, `H`, `D=z_max-z_min`, `A`, `sqrt(A)`; source exit `r_exit` as context | `W=2*max|x|` for quarter/half (x>=0); `H=max(y)-min(y)` at terminal (quarter: `2*max|y|`); `A` full section (quarter 4x quarter shoelace, half 2x half shoelace); finite, `W,H>0`. `r_exit` from the run/census driver exit; missing => `source_unknown`. |
| `throat` | fixed physical z targets `5,10,20,30,40,55,70` mm; H/V/diag halfwidth and wall angle | Per-meridian **strict forward branch**: stop at the first station where `z` decreases by `>1e-6` mm; targets only inside `[z0,z_peak]`. No interpolation across any reversal; beyond it `unsupported`, never extrapolated. At least 2 common targets or group unavailable. Half: H at mid row; V up/down; diag at both +/-45; throat uses V mean, `asym` carries the difference. Angle only from a local +/-1-station window with `|dz| >= 0.5` mm; otherwise angle unsupported. |
| `body` | 32 equal-normalized-arc-length stations: H/V/diag halfwidth, `sqrt(area)`, aspect `W/H`, shape index `A/(W*H)` | Record-v2 station grid; rollback-safe by arc length. Span-aware H/V/diag; quarter/half area rule per station. Aspect/shape unsupported if `W` or `H` <= 0; topology-invalid records are not compared. |
| `rim` | last 6 stations of H/V/diag halfwidth and wall angle; `rollback` bool; terminal `z` drop | Terminal rollback supported. Angle uses the same `|dz| >= 0.5` mm guard; missing angle is not fabricated, halfwidth/rollback still count. |
| `asym` | half-span signed residuals: `max|y(+V)+y(-V)|`, `max|x(+45)-x(-45)|`, `max|y(+45)+y(-45)|` over stations; quarter is model-symmetric (`0`) | Quarter/quarter: 0 (model assumption). Half/half: absolute residual difference. Quarter/half: half residual must be <= cross tolerance, else `asymmetric_half_vs_quarter` and no comparison. Full span unsupported. |

`scale` also stores `r_exit` and first-station H/V/diag halfwidth; the exit class is a hard comparability gate, not a free knob.
## 3. Exact normalized distance formulas

For a matched profile pair `a_i,b_i` with fixed tolerance `tol` and local factor `L`:
`r_i = |a_i-b_i|/tol`; `S = max(sqrt(mean(r_i^2)), max(r_i)/L)` (RMS + local maximum, no
cancellation). Scalar field: `S = |a-b|/tol`. A group is the maximum `S` of its components; a
component not formable on both sides (missing target, non-finite, unsupported angle/span,
different source class) makes the group `None`. `Dg = max(D_scale,D_throat,D_body,D_rim,D_asym)`.
No weighted sum, no z-scores, no sample min-max; the result is a policy score, not a metric claim.

- `D_scale = max(|dW|/tolW, |dH|/tolH, |dD|/tolD, |d sqrt(A)|/tolA)`.
- `D_throat`: at each common target, `S_hw` over H/V/diag and `S_ang` over H/V/diag; group max;
  `None` if <2 common targets.
- `D_body`: `S` for each H/V/diag 32-station halfwidth, `sqrt(area)`, aspect and shape index;
  group max.
- `D_rim`: `S` for last-6 halfwidths/angles; plus `2.0` if rollback status differs; plus
  `|drop_A-drop_B|/tol_drop` when both rollback; group max.
- `D_asym`: quarter/quarter `0`; half/half `max(|asymV_A-asymV_B|, |asymD_A-asymD_B|)/tol_asym`;
  quarter/half `asym_half/tol_cross` only if `asym_half <= tol_cross`, else `None`.
## 4. Predeclared candidate policies (exact numbers)

| ID | scale W/H/D/sqrtA mm | throat hw/angle/local/min | body hw/shape/sqrtA/local | rim hw/angle/rollback/drop | asym/cross mm | use |
|---|---|---|---|---|---|---|
| **P0** `qd-geom-P0-v1` | 8/8/8/8 | 2.0/4.0/1.5/2 | 4.0/0.08/8.0/2 | 4.0/4.0/2.0/5.0 | 1.0/1.0 | conservative near-clone / zero-false-merge control |
| **P1** `qd-geom-P1-v1` | 20/20/20/20 | 3.0/6.0/2.0/2 | 7.0/0.12/12.0/2 | 7.0/6.0/2.0/10.0 | 1.5/1.5 | **proposed default** for primary selection |
| **P2** `qd-geom-P2-v1` | 35/35/35/35 | 5.0/9.0/2.0/2 | 12.0/0.18/20.0/2 | 12.0/9.0/2.0/15.0 | 2.5/2.5 | sensitivity upper bound; never default |
| **P3** `qd-geom-P3-v1` | omitted | 0.010/6.0/2.0/2 | 0.020/0.12/0.020/2 | 0.020/6.0/2.0/0.030 | 0.005/0.005 | shape-only, lengths divided by `s_ref=0.5*(W_mouth+H_mouth)`; **not a redundancy policy** |

P0-P2 use `Dg=max(scale,throat,body,rim,asym)`; P3 uses `max(throat,body,rim,asym)` with no scale
term. Rim/body local factors are 2.0; the throat local factor is the table's `local` column.

Rationale (numerical/physical, not sample statistics): the record contract's mesh-agreement
tolerance is median <=0.3 mm and p99 <=1.0 mm (§8/§12); `di-rules-v1` §4 treats <1 mm as mostly
re-tessellation and 3 mm as a local acoustically non-trivial wall step; a screen-mesh 8 kHz
element is ~5-7 mm. P0 throat/body 2-4 mm (2-4x the 1 mm floor); P1 3/7 mm (~one 8 kHz element);
P2 5/12 mm (loose). Scale 8/20/35 mm spans ~2-12% of a 300-500 mm mouth; P0 catches a 10% size
copy, P1 catches 10% (2.86 in the fixture), P3 is deliberately scale-free. Angles 4/6/9 deg
straddle the owner's +/-5 deg mean allowance and ~5 deg soft RMS reference; estimator-aware, not
an acoustic-materiality claim. Shape index 0.08/0.12/0.18 spans 37/56/84% of the
ellipse-to-rectangle range (0.215). Asym 1.0/1.5/2.5 mm is near the numerical floor and far below
the measured 30.7 mm saddle residual. All numbers are **proposed**, not validated on human labels.
## 5. Redundancy, duplicates and acoustic veto (non-transitive)

- **Exact duplicate:** same record digest + span + source class + sampler versions => geometry
  duplicate (`Dg=0`). It may be reported as exact geometry without acoustics, but is **not**
  suppressed as redundant until the acoustic veto passes; response mirrors are QD1/QD3 identity,
  not a vote.
- **Approximate cluster:** representative `r` may claim member `m` only if `Dg(r,m) < 1` and
  `Dg(m,x) < 1` for every existing member `x` (bounded diameter). Direct representative-to-member
  predicate; **no union-find, no single-linkage chaining**. If near two representatives, assign to
  the lowest `Dg`, then stable `(quality, design_hash)`; ties reported, not chained. A cluster
  whose diameter would exceed 1 is split; members are reassigned or left `indeterminate`.
- **Acoustic veto (provisional `qd-acoustic-veto-v1`):** with QD1 `qd-acoustics-v1` columns on
  both rows, veto if any valid pair differs by >=3.0 deg in W1 H/V mean, >=1.5 deg in W1 H/V RMS,
  >=5.0 deg in HF 8-12.7/12.7-16 mean, or >=0.12 in min Re(z) over 700-1000/800-1100 Hz. If
  either side is missing, censored, incomplete or context-incompatible: **no redundancy claim**.
  Acoustic similarity never certifies equivalence; it only removes a veto. QD1 may replace these
  numbers with its frozen policy ID; the rule stays one-sided.
## 6. Refusal and unknown handling

Record `status`: `ok`, `refused` (exact `RecordRefusal.reason`), `config_refused`,
`generator_refused`, `span_unsupported`, `missing`, `error`. Refusal reasons: `has_ports`,
`cad_body`, `zero_length_meridian`, `nonmonotone_azimuth`, `bad_input`, `unsupported_route`.
CAD/STEP, multicell, plughorn, MEH/ports/septa are never converted to a generic single sheet;
they stay singleton/indeterminate. A generator/recipe digest mismatch is `generator_refused`,
never rebuilt with today's generator. A configuration the current loader refuses is
`config_refused`; no fabricated `cfg`.

- **Span/symmetry:** `quarter` = phi 0..90, first row y~0, last row x~0, model-mirrored; `half` =
  signed phi -90..+90, x>=0, endpoint rows x~0, mid row y~0, odd n_phi; `full` unsupported;
  `unknown` = no span in `design.json`/`config.yaml`, endpoint mismatch, or no span metadata.
  Cross-span comparison only via the half-asym gate.
- **Rollback:** only through the strict forward branch; targets beyond the first reversal are
  unsupported. Terminal rollback is compared by the rim group. The current `_fixed_z_profile`'s
  increasing-subsequence skip is **not** acceptable (it can interpolate across a rollback).
- **Asymmetry:** quarter records cannot measure it and are not proof of symmetry beyond the model;
  half records carry signed residuals. Never fabricate asymmetry or mirror a half record.
- **Missing group:** `None` + `comparable=False`; no collapse. Unknowns remain
  singleton/indeterminate. Source-exit mismatch >1 mm is `source_class_mismatch`; missing exit is
  `source_unknown`; both block redundancy. Family labels do not separate.
## 7. CVT projection (separate from detailed Dg)

`qd-cvt-v1`, 11 stable features, frozen engineering scales; no sample min-max, no PCA across
families, no raw knobs. Features: terminal `W/50`, `H/50`, `D/50`; `rH_z10/5`, `rV_z10/5`,
`rH_z20/5`, `rV_z20/5`; `sqrt(A_mid)/20` and `sqrt(A_late)/20` at 32-station indices 16 and 27;
mouth `aspect/0.2`; mouth `shape_index/0.15`. If z=10 or z=20 is unsupported, the vector is
`None` (no imputation) and the row stays in the detailed-Dg ledger. Source-exit, span and rollback
classes are archive masks, not binary coordinates; train centroids within a mask. A CVT cell is a
niche, never equivalence; same descriptor/version/scales/masks/centroid digest is required to
compare cells. Empty cells do not prove infeasibility.
## 8. Validation plan and measured checks

Deterministic hard negatives (base = a real archived quarter record; edits only): same bbox /
throat changed; same mouth / flare changed; H/V swap; local throat edit; absolute 1.10 scale;
rollback mismatch; asymmetric half vs quarter; A-B-C chaining. Measured 2026-12-16: **17/17**
checks pass (P0/P1 hard negatives, P3 shape-only, span/asym, chaining; P2 reported as the loose
bound). P0/P1 distances: throat -4 mm 2.00/1.33; midbody +20 mm 2.52/1.44; H/V swap 15.85/8.46;
scale 1.10 5.42/2.86 (P3 0.0); rollback mismatch 2.0; quarter vs asymmetric half `None`; half vs
symmetric half 0.0; A-B-C no chain (rep=A -> B only; rep=B -> A only). P2 merges the 4 mm throat
(0.80) and 20 mm body (0.84) fixtures; that is why P2 is not default.

Data-derived near-pair check: 24 records from `f95f7c` (sculpted v2p, quarter), 276 pairs, 0
unsupported. Near-pair counts: P0 2, P1 29, P2 69. The P1-near pairs had **0 acoustic-veto
disagreements**, but the cohort is homogeneous (H mean 75.35-79.39, V 47.90-53.43, RMS
1.29-2.44, min Re 0.49-0.65), so the check is **inconclusive** for false merges. A diverse
near-pair set with complete QD1 columns is required.

Held-out limits: no human redundant/distinct labels exist (`DECISIONS.md` item 6). We can claim
zero false merges on deterministic hard negatives only; we **cannot claim a human-labelled <=5%
false-merge rate**. Zero observed is not zero risk. Proposed labelling: senior/owner blinded
redundant/distinct/indeterminate, split by entire lineage/run into calibration/held-out, report
false-merge/split rates with binomial uncertainty and abstention. Until then P1 is opt-in and
provisional; no default approximate grouping.
## 9. Measured feasibility and refusal observations (read-only sample)

| Case | Result | Timing |
|---|---|---|
| `6552f5c8c536` favL `osse_rollback` | record ok; W/H 569.17/516.40 exactly equals stored mesh mouth aperture; D +3.22 mm vs mesh bbox (shell/rear); fixed-z 5-70 supported | 0.71 s |
| `950c1dd8e911` native OSSE | record ok; W/H 334.99/291.30 equals full mesh bbox; D 140.00 vs mesh 146.0 (rear) | 0.06 s |
| `b930c6c35b14` native ATH core | record ok; W/H 397.00/397.00 vs mesh bbox 397.15/397.15 (0.15 mm); D 352.63 | 0.22 s |
| `efea8f58286b` native R-OSSE | record ok; rollback True; W/H 332.17/498.00 | 0.15 s |
| `502f41c2dc45` `canonical_record_v2` half | record ok but quarter-assumed descriptors wrong: true terminal W/H 253.57/230.94 vs 255.94/243.94; area 53,782 vs 107,564 mm2; aspect 0; shape index NaN; asym 30.7 mm; H/V/diag swapped | 0.06 s |
| `a4614c3dfdc4` old `rolled_family_rect_v1` | `GeneratorError`: rolled schema/implementation differs from saved recipe; typed refusal | 0.03 s |
| multicell `50fef832c23a`; MEH `ff1dc05f07ee` | `RecordRefusal: cad_body`; never a generic sheet | <0.1 s |
| `089b18d4e071` recent x18 `directional_wall_v1` | `ConfigError`: historical `search.fitness` ID not in current allowlist; `config_refused` | 0.9 s |

24 `f95f7c` records: median 0.32 s, max 2.14 s, total 9.3 s. A 10-run config probe loaded 7;
2 recent x18 configs (`...16k...`, `...12k7...`) were refused by the current fitness allowlist;
1 had no config. Fleet-wide refusal rate is **not measured**.

Contradictions with the current tree (close before enabling P1): (1) `record.py::descriptors` is
quarter-only — half-span area 2x, aspect 0, shape NaN, H/V/diag mislabeled; (2)
`mouth_width_mm`/`mouth_height_mm` are global maxima, not terminal rim (p3 half deviations
2.4/13.0 mm); (3) `SurfaceRecord.digest` omits span/route/wall, so exact identity must add span and
source class; (4) `_fixed_z_profile` skips reversals and can interpolate across rollback; (5) the
untracked `qd_geometry.py` uses these quarter descriptors, has no span/asym group, and its
exact-digest path bypasses span/source checks; its CVT includes a binary rollback and uses fixed
z10/quarter area; (6) strict config loading blocks active-lane historical fitness IDs. These are
implementation gaps, not policy permission.
## 10. Recommendation, limitations, blockers

**Recommend P1** (`qd-geom-P1-v1`) as the default redundancy/proximity policy when approximate grouping is enabled, with **P0**
(`qd-geom-P0-v1`) as the zero-false-merge gate and sensitivity control, **P2** only as a loose
upper bound, and **P3** (`qd-geom-P3-v1`) only for shape-only exploration (never suppression).
Before enabling P1: implement span-aware/terminal-rim descriptors, strict forward-branch rollback
handling, a measured asym group, source-class/span exact identity, and a geometry-only config
replay decision for historical fitness IDs; re-run the 17 fixtures and the diverse near-pair
acoustic check. **Blockers:** recent x18 config refusal (2 sampled runs); old rolled-family
generator digest refusal; no human labels; fleet refusal rate unknown; current `qd_geometry.py` is
`qd-geometry-v1` and does not implement this policy. No acoustic equivalence or human false-merge
claim is made.
**Verification batch (exact command, repo root):**

```powershell
.venv/Scripts/python.exe scratch/qd_archive_2026-12-16/geometry_policy_notes/run_batch.py
```
Whole-set exit code: **0** (`BATCH_EXIT=0`); fixtures 17/17 and doc check pass; full output in
`scratch/qd_archive_2026-12-16/geometry_policy_notes/batch_output.txt`.
