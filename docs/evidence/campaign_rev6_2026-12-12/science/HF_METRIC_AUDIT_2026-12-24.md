# Independent HF metric audit - H collapse and the v4 `wrap220` diagnostic (2026-12-24)

**Status: independent verifier audit, read-only. No solve, mesher, GPU job, edit or threshold
change was made by the audit.** The two numeric repros below were re-run by the parent and match.
This note summarizes the audit of the A10 HF cohort and the v4 `wrap220` 8-16 kHz run.

## Evidence read

- `.claude/worktrees/hf-research/docs/evidence/hf_speed_2026-12-11/laneA/A10_STATUS.md` (the packet's
  original path `research_runs/.../A10/A10_STATUS.md` was wrong; this is the real one).
- `docs/evidence/campaign_rev6_2026-12-12/lanes/HF_CHECK.md` (DONE).
- `docs/evidence/hf16k_src_2026-12-01/README.md` (the measured excitation bracket).
- `docs/evidence/hf16k_wp4_radial_basis_2026-12-02/README.md` (the 11.62 kHz radial cut-on).
- `docs/evidence/acoustic_audit_senior_review_2026-12-14/ADJUDICATION.md` (exit-size control, mesh
  convergence, archive counterexamples).
- The A10 `ext_priority`/`audit_top5` `hf_report.json` rows and the v4 run
  `runs/20261218T205217Z-screen-b6be2a` (`response.npz`, `search.ndjson`).
- `hornlab_search/metrics/polar.py`, `home_measurement.py`, `hf_report.py`, `compute.py`,
  `objective/scalar_v9.py`.

## Premise corrections (both matter)

1. **"H collapse above ~11.6 kHz" is not what the data show.** The 32-point dense audit shows H
   narrowing monotonically from 8 kHz; the steepest segment is 8-10 kHz (e914: 70.4, 68.4, 66.3,
   64.0, 62.8 ... 37.4 deg). The legacy 6-ppd grid shows the decline from 7-8 kHz (75.0 -> 70.5).
   There is no inflection at 10.4 or 11.6 kHz. **11.62 kHz is the throat's (0,1) radial cut-on /
   source-model validity boundary**, and `HF_CHECK.md` line 29 says results above ~11.6 kHz assume an
   ideal driver. The prose conflated "the readings above 11.6 kHz are model-bracketed" with "the
   collapse starts at 11.6 kHz".
2. **"H rms 26-29 deg at 8 kHz" is not an 8 kHz value.** The rms is a log-frequency-weighted band
   statistic over 8-17.96 kHz (`metrics/hf_report.py`). The 8 kHz bin is **69.78-72.62 deg** across
   the 21 designs (4-7 deg below each design's own 900-8k W1 mean, 75.4-77.7).

## Claim verdicts

### 1. Is the uniform H collapse a balloon/source artifact?

| sub-claim | verdict |
|---|---|
| balloon causes H/V collapse | **FAIL** - H/V come from the cuts; the balloon feeds DI only (`compute.py`) |
| ideal source above 11.6 kHz explains it | **FAIL** - measured +/-5 deg H bracket cannot produce the -33 to -39 deg deviation; the steepest part (8-10 kHz) is below the cut-on and below the bare-piston 80 deg ceiling (10.45 kHz) |
| readings above ~11.6 kHz are ideal-source and carry a bracket | **PASS** - `HF_CHECK.md:29`, `hf16k_src` and the radial-basis note |
| the collapse is a property of *every* geometry | **FAIL** - controlled one-body test: 25.4 mm exit H 75/76/75 deg at 8/10/12.7 kHz (wobble 1.92), 36 mm exit H 73/69/63 (wobble 3.11); 2 of 8 archive horns hold within 6 deg |

Repro (bare 36 mm piston -6 dB full width): 114.2, 83.6, 63.9, 49.7, 43.9 deg at 8, 10.08, 12.7,
16, 17.96 kHz; measured e914 is 70.4, 52.7, 47.6, 42.6, 37.3 - 16-44 deg narrower, converging only
near 16-18 kHz.

### 2. Is the 8 kHz H criterion the same physical angle as the low-band corridor?

- **Same angle: PASS.** Same -6.0206 dB threshold, same on-axis reference, polar vs home kernels
  identical at every low-band bin (Delta 0.00 deg) because `island_count = 0`; the 8 kHz seam
  agrees (Delta H -0.073 deg, H 70.48 deg).
- **Same criterion: FAIL.** The corridor is 75/85 with a soft band-average penalty (tolerance 3.0);
  the HF report is a hard collapse if any valid bin < 65 (75-10), plus rms > 6 deg against the
  legacy 900-8k W1 mean. e914's H at 8 kHz is 70.5 deg (4.5 below its corridor floor) yet its
  low-band `cov_profile` is 0.0074. "Corridor pass" and "HF failure" are different bars on the same
  angle, not a contradiction.

### 3. Is the v4 `wrap220` HF result consistent with the cohort?

**PASS, with one provenance constraint.** Re-measured from the stored response under the HF report's
plane policy: H rms **26.654** over 8-16 kHz (cohort 26.27-27.48 over 8-17.96), H collapse **True**
(min 36.81), V rms **11.203**, V collapse **False** (min 36.15 > 35), H@8k 74.74, H@16k 36.81. The
stored `bw_h_deg`/`bw_v_deg` match `response.npz` exactly (Delta 0.00). The v4 is 5-6 deg narrower
at 16 kHz and lacks the cohort's V bump, consistent with its larger mouth and 60 deg V target - no
new mechanism.

**Constraint:** the v4's 31-point grid stops at 16 kHz, below the frozen report's 17.96 kHz top;
`hf_report_v1` returns `unsupported`. The numbers are a **truncated-band diagnostic**, not a
sanctioned report row; the true rms with the frozen top would be >= 26.65. The v4's 16x32 balloon
(512 directions) also under-resolves DI above 12.5 kHz.

### 4. What would falsify the metric-artifact hypothesis?

Already falsified on cut definition, balloon-for-H/V, mesh and angle sampling at the level that
matters. The remaining axes:

- **Observation distance: NOT TESTED.** All widths are at 10 m; `2D^2/lambda` for a 0.5 m mouth at
  16 kHz is ~23 m, so the top band is not strictly far-field. A distance test needs a new solve.
- **Balloon-extracted H cut vs the 73-point cut: NOT TESTED, cheap.** The A10 band responses have a
  45x91 balloon with theta=90 sampled; extract the H cut at 8/10.1/12.7/16/17.96 kHz and compare.
  The v4's 16x32 balloon cannot be used (theta=90 is not a grid point).
- **Like-for-like v4 audit at 17.96 kHz: NOT TESTED.**

## Flags (why the HF numbers are unsafe as a shape verdict)

1. The low-band J is blind above 8 kHz; the v4 HF J (16.9567) is a different identity and is ~78 %
   the `constancy` term (13.175 of 16.957). Neither is an HF shape verdict.
2. The frozen `hf_report_v1` cannot score the v4 run (`unsupported` on the 16 kHz grid); the
   EVIDENCE table is the v1 `bw` series.
3. The audit's `above_cuton_*` fields are null on 37/37 reports; the 11.62 kHz bracket in the prose
   is the brief's 18 mm exit radius, not a per-design machine record.
4. `source_model` in the report holds the backend string, not the source model; the ideal-cap fact
   lives only in `response.npz` meta and prose.
5. Within the A10 family the H verdict has little shape-discriminating power: H@16 kHz spans only
   1.85 deg across 21 designs against a ~29-35 deg collapse; the collapse is common-mode.
6. "V collapse 0/21" is a 0.7-1.5 deg margin (V min 35.69-36.50 vs 35); the V half of the material
   failure rests on `rms > 6`, not collapse.
7. 21 designs are not 21 independent geometries: 18/21 are one CMA population with a fixed 36 mm/2 deg
   source and near-throat wall law; 2 cross-run designs have ext-only evidence.
8. Distance/far-field convergence is unverified (10 m for all widths).

## Bottom line

The H/V numbers are **sound measurements of the computed field** (definition, mesh, seam and no-op
parity verified) and **not a metric artifact**. They are **not a verdict on the horn shape**: the
H collapse is common-mode in the 36 mm ideal-cap family, starts at 7-8 kHz (below the source
bracket), and a different exit radius on the same body moves H by 12 deg.

The correct statement: **"the 36 mm-throat Home family cannot hold 80 deg above ~8 kHz under an
ideal piston; the >=11.6 kHz portion carries a ±5 deg excitation bracket"** - not "all HF designs
collapse above 11.6 kHz".

## Repro commands (parent re-ran; both match)

```powershell
.venv\Scripts\python.exe -c "import numpy as np;from hornlab_search.solve import cache as c;from hornlab_search.metrics import home_measurement as hm;from hornlab_search.metrics.hf_report import _plane_stats;r=c.load_response(r'runs/20261218T205217Z-screen-b6be2a/designs/b2d354d3d0f6/response.npz');L=hm.measure_home(h_freqs_hz=r.freqs_hz,h_angles_deg=r.h_angles_deg,h_spl_db=r.spl_h_db,v_freqs_hz=r.freqs_hz,v_angles_deg=r.v_angles_deg,v_spl_db=r.spl_v_db,policy=hm.HOME_POLICY_V1);pm=hm.measure_plane(r.freqs_hz,r.h_angles_deg,r.spl_h_db,hm.PlanePolicy(8000.,16000.,75.,85.),plane='h');pv=hm.measure_plane(r.freqs_hz,r.v_angles_deg,r.spl_v_db,hm.PlanePolicy(8000.,16000.,45.,55.),plane='v');a=_plane_stats(pm,L.h.mean.value);b=_plane_stats(pv,L.v.mean.value);print('H rms',round(a['rms_deg'],3),a['collapse'],'| V rms',round(b['rms_deg'],3),b['collapse'])"
# -> H rms 26.654 True | V rms 11.203 False

.venv\Scripts\python.exe -c "import json,glob;b=r'.claude/worktrees/hf-research/research_runs/hf_speed_2026-12-11/laneA/A10/ext_priority';rows=[json.load(open(p)) for p in sorted(glob.glob(b+r'\*\hf_report.json'))];print(len(rows),sum(d['planes']['h']['collapse'] for d in rows),sum(d['planes']['v']['collapse'] for d in rows),min(d['planes']['v']['min_width_deg'] for d in rows),max(d['planes']['v']['min_width_deg'] for d in rows))"
# -> 21 21 0 35.693876788591524 36.5008609494905
```

## Balloon-cut falsifier - follow-up result (2026-12-24)

The cheapest remaining falsifier was run read-only on the A10 45x91 band balloons (21 designs x 5
stored frequencies: 8.0, 10.08, 12.7, 16.0, 17.96 kHz). Method: the exact same -6.0206 dB,
on-axis-reference, linear-in-dB crossing rule as the 73-point cut; the H plane (+X meridian,
theta 0..90) is sampled every 4.0909 deg and the crossing is interpolated; the -X half is mirrored
(the stored cuts are mirror-symmetric to 4.8e-5 dB; the unsampled 180-deg meridian changes the width
by <=0.03 deg).

- **Delta (balloon - 73-point cut): max |Delta| 0.27 deg at 8 kHz, mean -0.19 deg; 0.04-0.19 deg at
  the other four frequencies.** All 105 cases formed with exactly two crossings, no islands or
  censoring.
- Level agreement at shared angles (0/45/90 deg): <=4.97e-3 dB over 105 cases. Interpolation
  curvature bound (quadratic vs linear crossing): <=0.137 deg, about 1.4x the observed 8 kHz
  residual; without interpolation the width error would be up to 7.93 deg, so linear interpolation
  is mandatory and adequate.
- **Verdict: cut sampling is not implicated.** The 30-35 deg H collapse is not an artifact of the
  2.5 deg cut or the balloon layout; the 2.5 deg cut under-reports the width by at most a quarter of
  a degree. This closes the cut-sampling axis.
- The v4 `wrap220` 16x32 balloon has no theta=90 sample, so an exact H cut cannot be formed from it;
  that is a DI-resolution caveat for the v4 (already flagged), not an H-width caveat for the A10
  result.
- Remaining untested axis: observation distance/far-field convergence (`distance_m = 10.0`; needs a
  solve). The ideal-source bracket remains the measured +/-5 deg H at 12.7 kHz, not a sampling
  effect.

## Distance/far-field check - PASS (2026-12-27)

The last untested axis was the observation distance. The v4 `wrap220` geometry was re-run at **23 m**
(2D^2/lambda for the 0.5 m mouth at 16 kHz), same 31-point 250-16000 Hz grid:
`runs/20261227T204704Z-screen-e690af`, J 16.7817 (report-only), 12,919 dofs, 280 s solve.

| f (Hz) | H 10 m | H 23 m | dH | V 10 m | V 23 m | dV |
|---|---:|---:|---:|---:|---:|---:|
| 8000 | 74.7 | 74.9 | +0.2 | 54.7 | 54.6 | -0.1 |
| 10000 | 66.7 | 66.6 | -0.1 | 53.0 | 53.0 | 0.0 |
| 11200 | 57.4 | 57.9 | +0.5 | 48.3 | 48.5 | +0.2 |
| 12500 | 48.9 | 49.3 | +0.4 | 43.5 | 43.8 | +0.3 |
| 14000 | 42.1 | 42.3 | +0.2 | 39.8 | 39.9 | +0.1 |
| 16000 | 36.8 | 36.9 | +0.1 | 36.2 | 36.2 | 0.0 |

Max |dH| = **0.5 deg**, max |dV| = 0.3 deg. The near-field at 10 m does not distort the angle
widths at 8-16 kHz. **Verdict: PASS**; no distance caveat is needed for the HF H/V numbers.

With this, all four audit axes are tested: cut definition, balloon/DI, mesh and distance are
falsified as artifacts; only the measured ideal-source bracket (+/-5 deg H, +/-7-10 deg V at
12.7 kHz) remains a model limitation. The H collapse is a property of the computed field for this
36 mm-throat family, not a measurement/metric artifact.
