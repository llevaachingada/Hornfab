# HornFab 18 kHz broadband acceleration — controlling implementation plan

> **Replaced, do not follow.** Order of work replaced by the two-lane plan. The science stands. Status checked 2026-12-26: [register](../handoffs/README.md).

> **Execution note (2026-12-11 PM):** this plan's science, thresholds, gates and identities stand.
> Its sequencing and staffing are superseded by
> [`HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md`](HORNFAB_HF_SPEED_TWO_LANE_PLAN_2026-12-11.md),
> which runs it as two lanes in the research worktree `research/hf-speed-2026-12-11`.

2026-12-11 ET · senior architecture review of
[`HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md`](HORNFAB_BROADBAND_SOLVER_AND_SEARCH_ARCHITECTURE_RESEARCH_2026-12-11.md)
("the dossier") · Orchestrator handoff:
[`../handoffs/HORNFAB_HF18K_ORCHESTRATOR_HANDOFF_2026-12-11.md`](../handoffs/HORNFAB_HF18K_ORCHESTRATOR_HANDOFF_2026-12-11.md).

**Status: PLAN. Nothing is implemented, installed, launched, committed or paused by this document.**
Implementation starts only when the owner answers O-0 (§8). GPU work starts only in an owner-granted
window after the live queue (`campaign_home_2026-12-11_r2 -> system8 -> r3 -> r4`) has finished or
been released by its owner. This plan does not supersede Scientific AI Rev 5.2, the close-out plan,
the CPU acceleration plan, the GUI plan or the system block; §9 says exactly where it touches each.

**Code basis (verified 2026-12-11 03:20 ET, read-only).** Canonical checkout, branch
`task/closeout-scorer-queue-2026-12-10`, HEAD `c5160e14`, which contains every other local branch
and worktree; the four commits that exist only on other branches are README, staging, preflight
or CI-tooling changes and touch no solver, mesher, evaluation or scoring code. Installed solver
`hornlab-beat-bem` `38e5b1f8` = newest fork branch (`perf/skip-fused-identity-cache`), fork
checkout clean. Installed mesher `55da4f46` = pin. pycma 4.5.0. Dirty files in the canonical
checkout are GUI/Explorer/docs/test-runner paths; none in `solve/`, `mesh/`, `search/evaluate.py`
or `search/cma.py`.

---

## 1. Verdict

**Selected architecture: "HF ladder on existing BEAT."** Keep the existing fused-CUDA dense
Burton–Miller BEAT route (pin `38e5b1f`) as the only production physics. Add 8–18 kHz as
**additive, frequency-specific quarter-symmetry band meshes** next to the untouched legacy
≤8 kHz screen band. Make it pay off with a new HF-aware Home fitness, and validate it with an
EPW ladder, a same-mesh double-precision cross-solve (`bempp_cpu`, already installed) and a
dense-frequency audit. One competing physical route, **NumCalc FMM**, is CONDITIONAL. It would be
a reference/large-N route for non-quarter geometry only, and acquired only if a named trigger
fires. Learning stays in Rev 5.2, which receives paired HF labels from this program; no new ML lane.

**Why this and not the dossier's starting hypothesis.** Three measured facts change the economics:

1. **The 18 kHz problem is much smaller than the dossier assumed.** The current Home W1 leader
   `04d3561b8b20` is a quarter model with **4,462 DOF at EPW 8 / 8 kHz, meshed in 1.7 s, solved
   in 57.7 s for 24 frequencies** [measured, `runs/20261210T081511Z-screen-cb8e6f`]. The
   2026-11-23 study measured **EPW 6 vs EPW 8 at 10–12 kHz within 0.012 dB / 0.12°**. So an
   18 kHz band mesh is ≈ 12.6k DOF at EPW 6 and ≈ 22.5k at EPW 8. Both are under the **measured
   fused-CUDA ceiling of 23,850 DOF fit / 24,973 risky, zero spill**
   (`docs/evidence/SPEED_ADOPTION_2026-11-14.md` §6). The dossier's "N≈25,300, 5.1 GB" assumed
   EPW 6 at 8 kHz scaled at constant EPW. Dense BEAT should therefore reach 18 kHz on the geometry the
   Home lane actually ranks [inferred until WP-6 measures it].
2. **Dense LU is not the bottleneck; assembly is.** Fused CUDA at 8,919 DOF: assembly 6.13 s,
   LU 0.76 s, total 9.11 s/frequency (67 % / 8 %); at 12,183 DOF: 8.9 / 1.65 / 13.7 s
   [measured, `docs/evidence/FUSED_CUDA_2026-10-24.md`]. Matrix-free iteration recomputes that
   O(N²) quadrature assembly every iteration (50–120 iterations measured for this operator in
   `BeatEngineDenseSolve.jl`). It would be 30–80× slower, not faster. A resident-matrix CUDA GMRES
   could save at most the LU share, ≈ 20–28 % at 22–25k DOF [inferred], with a documented
   convergence floor on sliver meshes.
3. **The proven failure is scoring, not solving.** The 12 kHz study caught 6/6 HF beam collapses
   at 6 points/octave with 0 false positives, but the winner did not change ("detection is not
   demotion", `docs/evidence/screen_12k_2026-11-23/ADOPTION_DECISION.md`). Faster 18 kHz physics
   without an HF-aware fitness changes what is known, not what wins.

**Answer to the dossier's closing question.** This plan **does not make the searches iterate
more often per night; it makes every iteration count across the full band.** An HF-aware
full-band candidate costs an estimated **1.9–3.0× today's 8 kHz screen** (§4.6, [inferred],
measured in WP-6). That compares with ≈ 10× for a single 18 kHz mesh and with the dossier's own unvalidated
1.5–7.4× for one FDTD run before any integration or validation. A night therefore yields ≈ 160–250 HF-valid candidates instead
of ≈ 450 HF-blind ones (≈ 13–21 CMA generations at λ = 12, in 18 dimensions). That is enough for
local improvement from the existing leaders, not global convergence. 300+ physical evaluations
per arm (1.5–2 nights) remain necessary. *Amended 2026-12-11 PM (§13):* two **rough-pass**
fidelities can raise exploration throughput substantially without leaving physics. (1) Coarse
full-band BEM at EPW 3–4, ≈ 20–35 s per candidate, 4–6× cheaper than resolved full band, no
install. (2) Quarter-symmetric GPU FDTD, ≈ 5–25 s per candidate for the whole band *if* about
10–12 cells per wavelength is accurate enough at 18 kHz; that is a tie with BEM at ≈ 20 cells.
Both are steering fidelities confirmed by resolved BEM, never final scores, and each must pass a
pre-registered bake-off. The largest certain gain is still that nights stop producing HF-failed
winners. Gate G-B (§6) tests whether that failure is common enough to
justify an HF-aware search at all. If it is not, this program shrinks to verifying finalists only.

---

## 2. Reconciliation: what the repository says vs the dossier

| Dossier assumption | Repository fact (checked) | Consequence |
|---|---|---|
| Dense BEAT at 18 kHz needs ≈25k DOF and may not fit | Leader 4,462 DOF @ EPW 8/8 kHz; 18 kHz at EPW 6/7/8 ≈ 12.6k / 17.2k / 22.5k; measured fit to 23,850 (A5 envelope in `solve/feasibility.py`) | Dense BEAT is feasible for quarter-symmetric Home horns; EPW at HF is the key unknown (WP-6) |
| Matrix-free CUDA BEAT is a main candidate | Assembly ≈ 67 % of per-frequency time; GMRES needs 51–136 iterations; diagonal preconditioner only | REJECT matrix-free; DEFER resident CUDA GMRES with a trigger (§3) |
| Band-specific meshing must be built | `mesh.band_split` (WP8), per-band mesh/solve caches, `_seam_check` with `SEAM_MAX_AXIS_DB = 0.5` / `SEAM_MAX_BW_DEG = 2.0` exist (`search/evaluate.py:882-1440`); `MeshSpec` carries `epw` and `f_max_hz` | Reuse; build HF bands with `dataclasses.replace(mspec, epw=…, f_max_hz=…)`. `band_split` itself shares one EPW across bands, so HF bands are built in a new module, not through `mesh.band_split` |
| An 18–20 kHz tier would be new | Frozen contract already has `final` (250–20,000 Hz, 36 pts) and `finalist` modes | `final` is not used for HF: one mesh at 20 kHz exceeds the ceiling and it is only ~5 pts/oct. Recorded so nobody re-proposes it as-is |
| Solver-speed work is greenfield | Nov-13 program landed A1 namespaces, A2 seam, A4 `mesh_fidelity`, A5 envelope, pin `38e5b1f` (−24.7 %/−28.0 %); batching rejected (0.85 bar); D1 `solve.quadrature_order` planned, never built, trigger "assembly > 50 %" now met | Do not redo; D1 becomes CONDITIONAL WP-11a |
| HF failure frequency unknown | 12 kHz study: 6/6 collapses at 6 pts/oct, 0 FP; V_channel_H_round won the 8 kHz screen then beamed to 27° V at 9 kHz | 6 pts/oct is the screening default; a dense audit polices it |
| Quarter models may be refused | Mirror-plane guard refuses E6 quarter at 12–16 kHz (pinch on ψ = 0); half EPW 6 16 kHz E6 = 30.8k DOF | Directional pinch families are out of scope for HF screening unless the mesher fix (DEFER) or NumCalc (CONDITIONAL) lands; typed refusal, never silently dropped |
| Ideal source valid to 18 kHz | (0,1) cut-on for R = 18 mm is 11,620.7 Hz; WP16 drive is 94.76 % (0,1) by energy; angular modes blocked by axisymmetric source (WP4) | Every HF row carries `source_model` and `above_cuton` labels; HF claims above ≈ 11.6 kHz are ideal-source geometry comparisons, never driver predictions |
| CMA bookkeeping for selective promotion is possible today | `CMA_active` is pycma's default (True) and is not exposed in HornFab config | Exact lazy HF evaluation needs a new key; DEFER behind an offline counterfactual (WP-4) |

---

## 3. ADR — option decisions

| ID | Option | Decision | Quantitative reason | Re-entry trigger |
|---|---|---|---|---|
| A2 | Existing BEAT, band-specific HF meshes, validated EPW/rear policy | **GO (primary)** | ≈ 50–113 s added per candidate vs ≈ 590 s single 18 kHz mesh [inferred] | — |
| A1 | NumCalc / Mesh2HRTF multilevel FMM (CPU, P0 collocation) | **CONDITIONAL challenger, reference role only** | Only route for HF beyond the dense ceiling (half/full models) and the only truly independent code at large N; no local throughput data; requires owner approval to acquire | T-N1: owner wants HF verification of a non-quarter family (directional pinch, asymmetric, installed); or T-N2: WP-6X BEAT↔bempp disagreement unresolved after one retry |
| A3a | Matrix-free CUDA GMRES | **REJECT** | Recomputes the 67 % assembly 50–136 times per frequency | — |
| A3b | Resident-matrix CUDA GMRES (reuse fork's Float64-Krylov GMRES) | **DEFER** | Saves ≤ LU share ≈ 20–28 % only at ≥ 20k DOF; documented residual floor | WP-6 timing shows LU > 35 % of per-frequency wall at band-B N |
| A4 | Adaptive-order / BEMAO / IGA BEM | **REJECT (this horizon)** | Patented commercial method; no open implementation; fork effort ≫ ladder | — |
| A5 | Frequency ROM, Krylov recycling, rational interpolation | **DEFER** | Ladder needs 3–5 frequencies per mesh; per-frequency assembly does not amortize | HF scoring is shown to need > 12 frequencies per band mesh (WP-6D rule) |
| A6 | HNA / ray / UTD | **REJECT** | Not valid for reflecting 3D horns with modal conversion | — |
| B1 | Compact-domain GPU FDTD + near-to-far | **CONDITIONAL rough-pass bake-off (WP-F, §13)** — *revised 2026-12-11 PM* | The first rejection used the dossier's full-domain 50 ms figure. A quarter domain at 25 ms and 10–12 PPW is ≈ 3–6 M cells → ≈ 5–25 s for the whole band at 4–6 Gcell/s (HELIOS reports 6.24 Gcell/s, ≈ 10.5 s per horn on an 8 GB RTX 5060 Ti). At ≥ 20 PPW it ties BEM. The open risks are staircased thin lips, dispersion anisotropy at 18 kHz and grid exploitation | Owner O-7; bake-off gates F-1..F-4 |
| B2 | FEM / CutFEM / hybrid | **REJECT** (axisymmetric FEM check DEFER) | Volumetric 18 kHz on 8 GB is weak | — |
| B3 | MMM / hybrid modal | **DEFER** | Family-restricted; Home leaders are freeform point-grid | A fixed-aperture family becomes a Home finalist class |
| C1 | Multi-fidelity residual (HF from low band) | **DEFER → Rev 5.2 successor** | Needs ≥ ~100 paired HF labels; this program produces them | ≥ 100 paired HF rows across ≥ 2 families exist (WP-8/10 output) |
| C2 | Geometry neural operators | **REJECT (this horizon)** | No HF labels; spectral bias at HF | — |
| C3 | Surrogate-assisted CMA | **CONDITIONAL, exactness-preserving only** | A surrogate may only *order* HF evaluations inside an exact certificate; never told to CMA | WP-4 counterfactual saving ≥ 30 % of generation wall |
| C4 | Adjoint refinement | **DEFER (long-term R&D, §13.5)** | One gradient for all 18+ knobs at ≈ 3–6 solve-equivalents (the LU is reused for the adjoint) vs 18–36 by finite differences. It needs BEAT shape derivatives, fixed-topology mesh morphing in the generators and a smooth objective. JAX-BEM (MIT, 2026) shows the method on a 948-element horn at ≈ 100 GB/iteration, with no validation | Rough-pass + resolved arms plateau in WP-10 while gradients remain the bottleneck |
| R1 | Coarse full-band BEM rough pass (EPW 3–4, existing solver/keys) | **GO as a test (WP-R, §13)** | ≈ 20–35 s per full-band candidate [inferred] vs ≈ 115–180 s resolved; multi-fidelity literature (Marburg 2024 review) shows coarse/fine pairs > 5 dB apart still recover the fine response from few fine solves | — |
| S1 | Measure the BEAT assembly split by quadrature order (bench, library call, no production change) | **GO (WP-S1, §13)** | Assembly ≈ 67 % of per-frequency time; orders {1,2,4} already exist in BEAT | — |
| S2 | Phase-extracted frequency interpolation of BEAT matrices + cached frequency-independent singular parts (fork) | **CONDITIONAL (WP-S2)** | Assemble only at master frequencies; established since the 1990s–2003 (e^{ikR} scaling); makes dense HF audits nearly LU-cost only | S1 shows assembly ≥ 50 % at band N; owner O-8 |
| S3 | Distance-adaptive regular quadrature on CUDA (fork) | **CONDITIONAL (WP-S3)** | Most element pairs are far; near pairs keep order 4 | S1: uniform order 2 fails accuracy but order 2 is accurate on far pairs; owner O-8 |
| L1 | Exact lazy HF evaluation in CMA | **DEFER behind WP-4** | Needs `CMA_active=False` (new key) for exactness; expected saving ≈ 15–25 % of total | Same as C3 trigger, then owner key decision |
| D1 | Lower regular quadrature order on HF bands | **CONDITIONAL (WP-11a)** | Assembly-dominated; orders {1,2,4} exist in BEAT (default 4 = 6 points); unmapped in HornFab | Owner O-6 approves `solve.quadrature_order`; bench passes WP-11a gates |
| M1 | Mesher mirror-plane guard fix (quarter for pinch families) | **DEFER → geometry lane** | Restores 4× memory for E6-type HF | Owner puts directional pinch families into the HF program |
| — | Frequency batching | **REJECT (already decided)** | 2026-11-14: 0.85–0.91 whole-candidate, fails 0.85 bar; band B too large to batch | — |
| — | Cloud / another machine | **DEFER** | Not authorized; no uploads | Owner decision |

---

## 4. Architecture specification

### 4.1 Fidelity ladder (names are identities; never relabel)

| Fidelity label | What it is | May be called |
|---|---|---|
| `legacy_screen` | Existing screen response, unchanged (brief grid ≤ 8 kHz, run EPW) | — |
| `hf_ext` | `legacy_screen` + profile `hf18k_ext_v1` bands A and B (6 pts/oct, 8,000–17,959 Hz) | "HF-screened" |
| `hf_audit` | Profile `hf18k_audit_v1`: 24 pts/oct 8,000–17,959 Hz + 3 frozen off-grid points, reference EPW, 1° cuts if WP-6 requires | "HF-audited" |
| `hf_verified` | `hf_audit` + seam pass + the design's family class has passed WP-6M/6X gates | "HF-verified (ideal source)" |
| `hf_ext_unconverged` | Band B failed WP-6M; band B reported, not scored | "HF report only above 12.7 kHz" |

No row is "verified to 18 kHz" without `hf_verified`. Every HF row carries
`source_model` (existing solve label) and `above_cuton_frac` (fraction of HF samples above the
(0,1) cut-on of the design's throat radius, `f_c = 3.8317·c/(2π·R)`).

### 4.2 Frozen profiles (code constants, new module `hornlab_search/search/hf_profiles.py`)

`hf18k_ext_v1` (frequencies are `round(8000·2^(k/6), 2)`):

| Band | Solved frequencies (Hz) | Mesh `f_max_hz` | EPW | Seam checks |
|---|---|---|---|---|
| A | 8000.00, 8979.70, 10079.37, 11313.71, 12699.21 | 12699.21 | `EPW_A` (from WP-6M rule) | A@8000 vs `legacy_screen`@8000 when present (else `seam_status: not_assessable`) |
| B | 12699.21, 14254.38, 16000.00, 17959.39 | 17959.39 | `EPW_B` (from WP-6M rule) | B@12699.21 vs A@12699.21 |

- `rear_res_factor`, `quadrants`, observation (`angle_count`, `distance_m`, balloon points)
  inherited from the run config. Exception: WP-6M rules O1/O2 may require 181 angles or 4,096
  balloon points *in HF bands only*; then they become constants of the profile.
- Per-band DOF guard: `HF_BAND_DOF_MAX = 23000` (below the measured 23,850 fit, ≈ 3.5 % margin).
  Larger → typed `hf_band_refused_dof`, no solve. This is a profile resource guard, not a config
  cap change.
- Stretch (report-only, `hf_audit` only): band C {17959.39, 20158.74} at `f_max` 20158.74, run
  only if its DOF ≤ 23000; never scored.

`hf18k_audit_v1`: 29 points `round(8000·2^(k/24), 2)`, k = 0..28, plus three fixed off-grid
half-step points `round(8000·2^((k+0.5)/24), 2)` for k = 3, 13, 23 = **8850.96, 11814.61,
15770.61 Hz**, pinned literally in the module and its test. (A seeded random draw was rejected
at review: it put one point at 16,000.68 Hz, on the grid.) Bands A/B split at 12699.21 as above,
both at `EPW_REF` (WP-6M).

Before WP-7 freezes the profile, the module exposes only `hf18k_ext_draft(epw_a, epw_b)` for
tools. `hf18k_ext_v1` is written once with the WP-6M numbers. Changing any constant afterwards
means `hf18k_ext_v2`, never an edit.

### 4.3 HF report (`hf_report_v1`, report-only, new module `hornlab_search/metrics/hf_report.py`)

Inputs: the legacy response (for the plane's low-band W1 mean `m_p` from `measure_home` with
`HOME_POLICY_V1`) and the stacked HF band responses. For each plane p ∈ {H, V}:

- `measure_plane(freqs, angles, spl, PlanePolicy(8000.0, 17959.39, lo_p, hi_p))`, with
  (lo, hi) = (75, 85) H and (45, 55) V. Per-bin widths, weights, statuses and lower bounds come
  from the existing kernel (D-05 definition: first connected −6 dB width). No new beamwidth
  definition.
- `dev_i = w_i − m_p` for valid bins. For censored bins use the lower bound `L_i`:
  `dev_i = max(0, L_i − m_p)`, flagged `censored_lower_bound`.
- `hf_rms_p = sqrt(Σ weight_i·dev_i² / Σ weight_i)` (log-frequency trapezoid weights from the
  kernel), `hf_min_width_p`, `hf_max_abs_dev_p` and the frequency at which it occurs.
- `hf_collapse_p = any valid w_i < lo_p − 10°` (H < 65°, V < 35°).
- Report also: DI(f) from the balloon (`di_source` stays `balloon`), on-axis level relative to
  8 kHz, island counts, `seam_*` deltas, band DOF, per-band wall time and `above_cuton_frac`.
- Status: `hf_ok | hf_band_refused_dof | hf_band_refused_mesh | hf_mesh_failed |
  hf_solve_failed | hf_seam_fail | hf_plane_unmeasured | hf_not_evaluated`. A missing value is
  never zero; an unmeasured plane is a status, not a number.

**Material HF failure** (used by Gate G-B): `hf_collapse_p` for either plane, OR
`hf_rms_p > 6°` for either plane, OR status `hf_plane_unmeasured`.

### 4.4 HF-aware fitness `home_w1_hf_v1` (owner-gated: O-2, O-3)

```
P_HF = W_HF * ( 0.5 * max(hf_rms_H, hf_rms_V) / 3 deg
              + 0.5 * sqrt((hf_rms_H^2 + hf_rms_V^2) / 2) / 3 deg )
       + COLLAPSE_WEIGHT * (hf_collapse_H + hf_collapse_V)
F    = min( raw_home_w1_v1 + P_HF , 500 )      # 700 / 1000 sentinels unchanged
```

- Defaults: `W_HF = 0.5` and `COLLAPSE_WEIGHT = 2.0`. The low-band A1 form uses scale 3°, so a
  horn holding ±3° to 18 kHz pays ≈ 0.5, and a 9 kHz collapse like V_channel_H_round pays ≈ 3.2 (single sample) and more when it spans several samples.
  The defaults are product choices the owner confirms or changes in O-2; they are constants of
  the fitness id, so a change means `home_w1_hf_v2`. (Check: a single-sample V collapse to 27°
  at 8,979.7 Hz with H constant gives `hf_rms_V` = 8.7° and `P_HF` = 3.24.)
- Unmeasured HF plane or HF band failure → `P_HF = 10.0` with a typed status. It never drops to
  the legacy value silently. A refused HF band (DOF) → `F = 700` (unmeasured sentinel); the
  refusal fraction is reported per run (stop rule S-3).
- **Monotone lower bound by construction:** `P_HF ≥ 0` ⇒ `F ≥ home_w1_v1`. This makes the
  WP-4 lazy-evaluation certificate exact and guarantees no HF-blind value can ever score better
  than its own HF-aware value.
- `home_w1_v1`, `J_v11` and every legacy term are still computed and stored unchanged
  (`terms["fit_w1_v1"]`, `terms["J_v11"]`); HF terms live under `terms["hf_*"]`.
- CMA-ME descriptors stay `w1_h_mean_deg`/`w1_v_mean_deg` (low band); TuRBO follow-ups keep
  canonical W1 until a separate decision.

### 4.5 Identity, cache and provenance

- Each HF band is an ordinary solve with its own `MeshSpec` (epw, f_max) and `SolveSpec`
  (frequency list), so the existing keys `design_hash-mesh_hash-solve_hash` under the A1
  physics namespace (`solve/cache.py::namespace`) separate it from everything else. No new cache
  schema. The legacy band is read, never re-solved, when its cache entry exists.
- Run provenance: `hf_profile_id`, `hf_report_id`, `fitness_id`, band DOF/EPW, `lib_shas` —
  additive keys in the evaluation record. No historical record is rewritten.
- Composite responses (legacy + HF stack) are **derived** and carry every constituent
  mesh/solve hash. Training/export code must read the constituents, never an interpolated
  composite.
- Changing `search.fitness` on resume is refused by the existing strict config-change guard;
  this plan relies on that and adds a test (WP-9).

### 4.6 Cost model used for budgeting (to be replaced by WP-6T measurements)

`t(N) ≈ 4.8 s × (N / 8,400)^1.4` per frequency on pin `38e5b1f`. Anchors: 1.9 s @ 4,195 and
4.7–5.0 s @ 8.4k [measured, HF16K tier table]; ≈ 23 s @ 24,973 [inferred: 52.2 s cold single
frequency minus ≈ 29 s host start]. For a 4,462-DOF (8 kHz, EPW 8) horn:

| HF bands EPW (A/B) | Band A N / s | Band B N / s | HF add-on | Full-band vs legacy (≈ 60 s) |
|---|---|---|---|---|
| 6 / 6 | 6.3k / ≈ 16 | 12.6k / ≈ 34 | ≈ 50 s + 5 s mesh | ≈ 1.9× |
| 8 / 7 | 11.2k / ≈ 36 | 17.2k / ≈ 52 | ≈ 88 s + 6 s | ≈ 2.6× |
| 8 / 8 | 11.2k / ≈ 36 | 22.5k / ≈ 77 | ≈ 113 s + 7 s | ≈ 3.0× |
| single 18 kHz mesh, EPW 8, all 31 freqs | — | 22.5k | ≈ 590 s | ≈ 10× |

---

## 5. Work packages

Ownership: **H-A** (`horn-optimization`, Python metrics/profiles), **H-B** (`horn-acoustics`
lead + tools), **H-C** (`horn-verifier`, read-only reviews plus one offline tool). At most three
writers at once, disjoint files, parent integrator does all git. "Today" = allowed while the
campaign is live (no GPU, no edits to imported modules, CPU guard of §7).

| WP | What | Owner | Files (only these) | Depends | When |
|---|---|---|---|---|---|
| WP-0 | Cohort and inventory resolution (read-only) | orchestrator | writes `scratch/hf18k_2026-12-11/WP0/` | O-0 | today |
| WP-1 | `hf_profiles` + `hf_report` + tests | H-A | new `hornlab_search/search/hf_profiles.py`, `hornlab_search/metrics/hf_report.py`, `tests/test_hf_profiles.py`, `tests/test_hf_report.py` | O-0 | today |
| WP-2 | HF band solver module + audit CLI + tests | H-B | new `hornlab_search/search/hf_extension.py`, `tools/hf/__init__.py`, `tools/hf/hf_band_audit.py`, `tests/test_hf_extension.py`, `tests/test_tools_hf_band_audit.py` | WP-1 interface | today |
| WP-3 | `--f-max-hz` override for mesh A/B tools | H-B (after WP-2) | `tools/analysis/mesh_policy_ab.py`, `tools/analysis/mesh_acoustic_ab.py`, `tests/test_mesh_policy_ab.py` (extend), new `tests/test_mesh_acoustic_ab_fmax.py` | — | today |
| WP-4 | Lazy-evaluation counterfactual counter | H-C | new `tools/hf/lazy_count.py`, `tests/test_hf_lazy_count.py` | WP-1 | today |
| WP-5 | E0 mesh-only HF sizing (CPU) | orchestrator runs WP-2 tool `--dry-run` | writes `scratch/hf18k_2026-12-11/E0/` | WP-0, WP-2 | today, CPU guard |
| WP-6 | Validation block: 6A analytic, 6M EPW ladder + timing + observation checks (GPU), 6X bempp cross-solve (CPU), 6D dense audit (GPU) | H-B runs, H-C verifies | evidence `docs/evidence/hf18k_validation_<date>/` | WP-2, WP-3, O-1 | GPU window |
| WP-7 | Freeze `hf18k_ext_v1` / `hf18k_audit_v1` constants from WP-6 rules | H-A | `hornlab_search/search/hf_profiles.py`, its test | WP-6 gates | after WP-6 |
| WP-8 | HF audit of Home leaders → Gate G-B | H-B runs | evidence `docs/evidence/hf18k_leader_audit_<date>/` | WP-7, O-1 | GPU window |
| WP-9 | Production fitness `home_w1_hf_v1` | H-A | `hornlab_search/search/home_fitness_hf.py` (new), `hornlab_search/config.py` (fitness validation only, line ~1763), `hornlab_search/search/evaluate.py` (fitness hook only, ~line 1072), `tests/test_home_fitness_hf.py` (new), `tests/test_search_evaluate.py` (add cases) | G-B pass, O-2, O-3, queue idle | after campaign |
| WP-10 | Paired optimizer contest → Gate G-C | orchestrator + H-B | configs under `runs/nights/hf18k_contest_<date>/`, evidence dir | WP-9, O-5 | GPU nights |
| WP-11 | Conditional branches (D1 quadrature, NumCalc, lazy eval, resident GMRES, mesher fix) | per branch | per branch (§5.11) | triggers | only on trigger |
| WP-12 | Docs integration (INDEX, CODE_MAP, CONTINUITY, ISSUES, ACTIVE_STATE) | parent integrator | shared docs | each commit | at commit |

### 5.0 WP-0 — cohort resolution (read-only)

Produce `scratch/hf18k_2026-12-11/WP0/cohort.json` with, for each design: hash, source run dir,
family/generator, `quadrants`, legacy grid (does it contain exactly 8000.0?), legacy `n_dof`,
EPW, `rear_res_factor`, `angle_count`, balloon points, `home_w1_v1` terms if stored, and
`lib_shas` of the legacy solve. Cohorts (deterministic rules; no hand choice):

- **C-M (validation, 4 designs):** M1 `04d3561b8b20`
  (`runs/20261210T081511Z-screen-cb8e6f`); M2 FAV008 `099892745abd`; M3 the lowest
  `home_w1_v1` W1-eligible Crowe-X row in the Rev 5.2 D1 development manifest; M4 the 12 kHz
  study's beam-collapse morph design "n60" (`docs/evidence/screen_12k_2026-11-23/`). If M4's
  quarter HF mesh is refused, record it and substitute the `osse_axi` seed from the
  `docs/guides/FORKS.md` validation set.
- **C-B (leader audit, ≤ 30 designs):** the top 20 unique W1-eligible designs by stored
  `home_w1_v1` across runs started 2026-12-09..2026-12-11 (`tools/night_status.py` /
  run `metrics.json`), plus `d22f9a6d46cd`, `cd7f1fa3199c`, `8cebebf89fe7`, plus 3 random
  W1-eligible rows from those runs (`numpy.random.default_rng(20261211)`), plus C-M; dedupe by
  design hash.

### 5.1 WP-1 — profiles and HF report (offline)

- `hf_profiles.py`: dataclass `HFBand(name, freqs_hz, f_max_hz, epw)` and
  `HFProfile(profile_id, bands, dof_max, observation_overrides)`; functions
  `hf18k_ext_draft(epw_a, epw_b)` and `hf18k_audit_draft(epw_ref)` (the latter includes the three
  pinned off-grid points of §4.2). No `v1` constants until WP-7.
- `hf_report.py`: `compute(legacy_resp, hf_resp, profile) -> dict` exactly per §4.3. It is
  pure and never raises on a valid response; it reuses `metrics.home_measurement.measure_home`
  and `measure_plane` and adds no width kernel.
- Tests (synthetic polars, no solver): constant-angle horn → `hf_rms ≈ 0`; 9 kHz V collapse
  to 27° → `hf_collapse_V` and the failure flag; censored bin uses the lower bound; unmeasured
  plane → status, no number; profile frequencies equal `round(8000·2^(k/6),2)`; the off-grid
  points are pinned; the 8000 seam is `not_assessable` when the legacy grid lacks it.
- Command: `.venv\Scripts\python.exe -m pytest tests/test_hf_profiles.py tests/test_hf_report.py tests/test_home_fitness.py -p no:cacheprovider -q`
  with the five BLAS caps set. Done when 0 failed, 0 skipped.

### 5.2 WP-2 — HF band solver module and audit CLI (offline code, GPU later)

- `hf_extension.solve_hf_bands(design, cfg, mode, design_dir, backend, ctx, profile) -> dict`:
  for each band, `mspec = dataclasses.replace(config.mesh_spec(mode, cfg), epw=band.epw,
  f_max_hz=band.f_max_hz)` and `sspec = dataclasses.replace(config.solve_spec(mode, cfg),
  freqs_hz=band.freqs_hz)`. Mesh and solve go through the same cache/lookup/store calls
  `_compute_band_split` uses (`search/evaluate.py:1337-1440`; copy the call pattern, do not
  import private helpers by monkeypatch). DOF guard → `hf_band_refused_dof` before any solve.
  Seam deltas per §4.2 use the existing `SEAM_MAX_*` constants. Return per-band responses,
  statuses, timings and native diagnostics. `ctx.solve_cache_root` is used unchanged.
- `tools/hf/hf_band_audit.py`:
  `--run DIR --designs H1,H2 | --cohort cohort.json`, `--profile ext|audit`, `--epw-a X
  --epw-b Y` (or `--epw-ref`), `--backend beat_cuda|bempp_cpu`, `--bands A,B`,
  `--freqs F1,F2` (validation subsets), `--angle-count N`, `--balloon-points N`, `--out DIR`,
  `--dry-run` (mesh + DOF + `tools/analysis/mesh_fidelity.py` report, no solver),
  `--timeout-s`. It reconstructs designs exactly as `cli.py::_verify_body` does
  (`Design(r["family"], dict(r["params"]))` + the run's `config.yaml`, ~line 1052). It reads the
  legacy response from the source run without re-solving, writes the resolved config,
  `hf_report.json`, band responses and a `RESULT` JSON line per design under `--out` only, and
  refuses to start unless `HORNLAB_GPU_LOCK=refuse` is set for non-dry-run `beat_cuda`.
- Tests (fake backend, `tests/test_search_band_seam.py` as the model): band A/B mesh specs carry
  the profile EPW and `f_max`; the DOF guard refuses before solve; the legacy band is read not
  solved; seam B@12699.21 is solved on the band-B mesh; `--dry-run` launches no solver; output
  goes only under `--out`; the GPU-lock refusal.
- Command: `.venv\Scripts\python.exe -m pytest tests/test_hf_extension.py tests/test_tools_hf_band_audit.py tests/test_search_band_seam.py tests/test_search_evaluate.py tests/test_solve_cache_namespace.py -p no:cacheprovider -q`.

### 5.3 WP-3 — mesh A/B tools at an explicit `f_max`

Add `--f-max-hz` (default None = today's behaviour, byte-identical outputs) to
`mesh_policy_ab.run_arm` and `mesh_acoustic_ab`. Tests: default path unchanged (existing
`tests/test_mesh_policy_ab.py` still passes); with the flag, the arm's `MeshSpec.f_max_hz` equals
the flag. This is used only if WP-6M needs rear-factor arms beyond what `hf_band_audit` provides.

### 5.4 WP-4 — lazy-evaluation counterfactual (offline)

`tools/hf/lazy_count.py --run DIR` reads a finished HF-arm run (per generation: λ candidates
with `fit_w1_v1` and `F`). It orders candidates by `fit_w1_v1` and evaluates the exact
certificate "candidate i needs HF iff `fit_w1_v1_i` < the μ-th smallest full F among those
evaluated so far", with μ = pycma's `popsize // 2`. It reports HF solves avoidable per
generation and the resulting wall saving, using measured per-band times. Tests: synthetic
generations where the certificate is provably tight; refusals/sentinels excluded with a count.
No CMA state is touched.

### 5.5 WP-5 — E0 mesh-only sizing (CPU, today under the CPU guard)

Run `hf_band_audit.py --cohort cohort.json --profile ext --epw-a {6,8,10} --epw-b {6,7,8} --dry-run`
over C-M and C-B (meshes only). Record band DOF, mesh seconds, mirror-plane refusals and
`mesh_fidelity` k·h_max per tag. **Rule E0:** if more than 25 % of C-B exceed 23,000 DOF in
band B at EPW 7, add a `rear_res_factor 2.0` arm to WP-6M band B. If more than 25 % are
plane-guard-refused, report that to the owner as trigger evidence for M1/T-N1; no workaround.

### 5.6 WP-6 — validation block (GPU window O-1, plus CPU)

Every GPU job follows `hornlab-gpu-job` (gpu-clean, VRAM baseline, `HORNLAB_GPU_LOCK=refuse`,
memwatch including WDDM shared usage, verified shutdown). One job at a time. Spill > 0 MiB
invalidates the measurement; rerun it once smaller, then stop.

**6A analytic (≤ 0.25 GPU-h).** `hornlab-search selftest --analytic` at the highest ka the
existing CLI reaches (`--subdivisions`, `--convergence`, `--n-freqs`). If it cannot reach
ka ≥ 40 with ≥ 6 elements per wavelength, H-B adds an opt-in `--freq-max-hz` argument to the
analytic selftest only (default unchanged, with a test) and reruns. Pass: spread ≤ 0.5 dB
(existing bar).

**6M EPW ladder + timing + observation (≤ 2.0 GPU-h).** For C-M:

| Band | Frequencies | EPW arms | Reference |
|---|---|---|---|
| A | 8000, 10079.37, 12699.21 | 6, 8, 10 | 10 |
| B | 14254.38, 17959.39 | 6, 7, 8 (+9 if ≤ 23,000 DOF; + rear 2.0 at `EPW_B` candidate if rule E0 fired) | highest EPW arm that fits |

Metrics vs reference per frequency: first-connected −6 dB width H/V (|Δ|), on-axis dB, DI
(balloon), normalized Re z, relative complex L2 on the H and V cuts.

**Screening gate per EPW e:** for every C-M design and frequency, max |ΔBW| ≤ 2.0°, median
|ΔBW| ≤ 0.75°, |ΔDI| ≤ 0.3 dB, |Δon-axis| ≤ 0.5 dB (where the reference on-axis level is above
its band median − 20 dB), |ΔRe z| ≤ 0.03. In addition, the C-M ordering by `hf_rms` (worst
plane) must equal the reference ordering. **Convergence sanity:** for ≥ 80 % of
(design, frequency, metric) rows, |ref − e_mid| ≤ |ref − e_low|; otherwise the band is
"unconverged".

**Rules (deterministic):**
- `EPW_A` = smallest of {6, 8} passing vs EPW 10. If neither passes → `EPW_A = 10` only if
  band-A DOF ≤ 23,000 for ≥ 90 % of C-B (E0), else stop the program at report-only and escalate.
- `EPW_B` = smallest of {6, 7} passing vs the reference. If neither passes, or band B is
  "unconverged" → profile becomes **`hf12k7_ext_v1`** (band A only scored; band B report-only,
  fidelity `hf_ext_unconverged`) and trigger T-N2 is evaluated.
- `EPW_REF` (audit) = the highest EPW that fit in 6M for that band.
- **O1 angular:** on M1 band B at `EPW_B`, `angle_count` 181 vs the run's value. Any
  |ΔBW| > 1.0° → HF bands use 181.
- **O2 balloon:** on M1 band B, 4,096 vs the run's balloon points. |ΔDI| > 0.2 dB → HF bands
  use 4,096.
- **6T timing:** record per-band, per-frequency wall time, `native_diagnostics` assembly/solve
  split, dedicated and shared VRAM peaks. Check the D1 and A3b triggers. If the measured
  full-band ratio at (`EPW_A`, `EPW_B`) exceeds 3.5× legacy on M1, report it before WP-8; the
  program continues only with owner acknowledgement (O-1b).

**6X same-mesh cross-solve (CPU, ≤ 6 CPU-h, quiet machine, free RAM ≥ 16 GiB).**
`hf_band_audit.py --backend bempp_cpu` on the identical meshes: M1 and M2 band A at `EPW_A` at
12699.21 Hz; M1 band B at `EPW_B` at 17959.39 Hz. Pass: |ΔBW| ≤ 1.0°, |Δon-axis| ≤ 0.3 dB,
|ΔDI| ≤ 0.2 dB, |ΔRe z| ≤ 0.02, relative complex L2 on cuts ≤ 0.05. A single frequency over
90 min wall → abort that arm, record it, and band B's verification depends on T-N2. Failure →
one retry with BEAT `singular_order` unchanged and bempp at its default quadrature. Still
failing → T-N2 fires and nothing is labelled `hf_verified` until resolved.

**6D dense audit (≤ 1.0 GPU-h).** `hf18k_audit_draft(EPW_REF)` on M1, M2 and M4. Compare
the `hf_report` from the 6-pts/oct samples against the 24-pts/oct + off-grid samples. If, in any
design, the dense audit shows a material HF failure (§4.3) or `hf_rms` larger by > 1.5° that the
6-pts/oct grid misses → the ext profile uses 8 pts/oct (`round(8000·2^(k/8),2)`); recheck the
A5 trigger (> 12 frequencies per band mesh).

### 5.7 WP-7 — freeze profiles

H-A writes `hf18k_ext_v1` (or `hf12k7_ext_v1`) and `hf18k_audit_v1` as literal constants from
the WP-6 evidence file, plus a test that pins every constant and the profile id digest. The
H-C verifier checks constants against the evidence bytes.

### 5.8 WP-8 — leader HF audit → Gate G-B

`hf_band_audit.py --cohort cohort.json --profile ext` (frozen v1) on C-B (≤ 2.5 GPU-h), then
`--profile audit` on the 5 best by draft `home_w1_hf_v1` and on every C-B design with a material
failure (≤ 1.5 GPU-h). The report lists `fit_w1_v1`, draft `F_hf`, `hf_report` per plane (angle
and wobble, per the OWNER RULE), refusals, and the 8 kHz / 12.7 kHz seam deltas. Renders: one
design card per top-5 with full-band H/V maps (`hornlab-render`).

### 5.9 WP-9 — production fitness (after the queue is idle, O-2/O-3 given)

- `home_fitness_hf.py`: `home_w1_hf_fitness(resp_legacy, hf_result, size_penalty)` per §4.4,
  constants `FITNESS_ID = "home_w1_hf_v1"`, `W_HF`, `COLLAPSE_WEIGHT`, `HF_FAIL_PENALTY = 10.0`,
  profile id pinned. `home_fitness.py` is not edited (D-25 froze `home_w1_v1`).
- `config.py` ~1763: accept `"home_w1_hf_v1"` as a `search.fitness` value only after the
  AGENTS.md owner amendment exists. Refuse it unless the brief's band covers the HF profile
  (≥ 17,959.39 Hz top or explicit profile scope).
- `evaluate.py` ~1072: when the fitness is `home_w1_hf_v1`, call
  `hf_extension.solve_hf_bands` after the legacy response and store `hf_*` terms. Nothing
  changes for any other fitness value (tests prove byte-identical records).
- Tests: legacy fitness path byte-identical; monotone `F_hf ≥ fit_w1_v1` (property test,
  1,000 synthetic responses); a refused band → 700; a failed band → `+10` with status; strict
  resume refuses a fitness change; legacy band cache hit (fake backend counts solves).
- Validation: focused tests + `tools/agent/test_runner.py --mapped` for the three touched
  production files, one locked offline suite before release (`hornlab-test-targeting`), native
  category for `hf_extension` with one real band solve on M1 in a GPU window.

### 5.10 WP-10 — optimizer contest → Gate G-C (O-5)

- **Config selection rule:** the sanctioned Home config with the most active knobs per
  `tools/search_preflight.py`'s active-knob audit; ≥ 18 if one exists, otherwise the largest,
  reported honestly (no knob invention). Same seed design, bounds, sigma0 (re-run the sigma sweep
  per AGENTS.md), size policy and brief for both arms.
- **Arms (paired seeds):** A = `home_w1_v1` (HF-blind) followed by `hf_audit` of its final
  top-5 distinct designs (charged). B = `home_w1_hf_v1`. **Equal GPU-hour budget per seed**
  `H_seed` (default 6 GPU-h): A runs as many candidates as fit after reserving its audit cost; B
  runs what fits. Pilot: 1 seed per arm (one night). Escalate to 3 paired seeds only if the
  pilot shows B's best verified `F_hf` ≤ A's best verified `F_hf` − 0.10.
- **Primary metric:** best `hf_verified`-tier `F_hf` per arm at equal GPU-h (A's value is
  the best of its audited top-5). Secondary: low-band worst-plane RMS of that design, HF angle
  and wobble per plane, number of HF-failed designs among each arm's top-5, valid/refused
  counts, GPU-h and CPU-h.
- **G-C adopt** `home_w1_hf_v1` as the recommended fitness for new Home campaigns (owner
  confirms) if B beats A by ≥ 0.25 in ≥ 2 of 3 paired seeds AND B's chosen design's low-band
  worst-plane RMS is no more than 0.3° worse than A's. Else: keep `home_w1_v1` search plus
  mandatory `hf_audit` of the top 10 before any promotion. No significance claim from 3 seeds.
- **Arm C (added 2026-12-11 PM, only if WP-R or WP-F passed):** rough-pass CMA on the winning
  rough fidelity for ≈ 70 % of `H_seed`, the best design of every generation confirmed by resolved
  `hf_ext`, then resolved-fidelity CMA restarted from the rough run's best confirmed design
  (sigma0 from the sigma sweep) for the remaining ≈ 30 %. Same primary metric and G-C rule as B,
  applied as C vs B and C vs A. The rough arm stops and hands over early if the
  rough-vs-confirmed residual of the generation best exceeds the bake-off tolerance on 3
  consecutive generations (stop rule S-5).
- Run WP-4 on arm B's journal (free) for the L1/C3 trigger.

### 5.11 WP-11 — conditional branches (start only on trigger)

- **11a D1 quadrature (O-6).** Map `solve.quadrature_order` ∈ {1, 2, 4} into
  `SolveSpec.extra` in `solve/beat.py` (solve hash changes; absent = today). Bench on M1/M2 band
  B at `EPW_B`: order 2 and 1 vs 4. Adopt for HF bands only (as `hf18k_ext_v2`) if all 6M
  screening bars hold vs order 4 AND band-B wall drops ≥ 25 %. Otherwise record and stop.
- **11b NumCalc (T-N1 or T-N2, then O-4).** Read-only license/binary/version check
  (Mesh2HRTF project, EUPL-1.2; external executable only, never linked). Adapter
  `tools/numcalc/export_nc.py` + `import_nc.py` (velocity on source-tag elements, zero
  elsewhere, normals, mm→m, phase sign; complex pressure at an evaluation mesh matching the
  HornFab cuts). First the pulsating sphere, then M1 band A at 12699.21 against BEAT/bempp.
  Pass bars = 6X. Kill if the setup is not working within 2 attempts (hard rule 8) or one
  frequency on M1 exceeds 60 min on ≤ 8 cores.
- **11c Lazy exact evaluation (WP-4 ≥ 30 %, then owner key).** Propose
  `search.cma_active: false` and a two-phase generation in `cma.py`. The design must reproduce
  pycma state bit-for-bit vs full evaluation under `CMA_active=False` (unit test on synthetic
  functions). Out of scope until triggered.
- **11d Resident CUDA GMRES (6T LU share > 35 %).** Fork topic branch routing the CUDA fused
  matrix through the existing Float64-Krylov GMRES with LU fallback, per `docs/guides/FORKS.md`
  steps 1–8. Adopt only with ≥ 20 % band-B wall saving and FORKS parity.
- **11e Mesher mirror-plane fix (owner adds pinch families).** Geometry lane, FORKS workflow,
  half-vs-quarter parity at 8 kHz where both build.

---

## 6. Gates (pre-registered; thresholds fixed now)

| Gate | Evidence | Pass → | Fail → |
|---|---|---|---|
| G-0 | WP-1/2/3/4 focused tests 0 failed/0 skipped; H-C review | WP-5; WP-6 when O-1 | Fix once; blocked twice → `NOTES_FOR_SENIOR.md`, stop that WP |
| G-E0 | WP-5 table | Plan arms as in rule E0 | Rule E0 actions |
| G-V (validation) | 6A pass, 6M rules, 6X pass, 6D rule | Freeze `hf18k_ext_v1` (WP-7) | Per-rule fallback: `hf12k7_ext_v1`, T-N2, stop at report-only |
| G-B (program value) | WP-8 on C-B top 20 | **GO HF-aware search** (WP-9/10) if any: ≥ 20 % of top 20 have material HF failure; or top-3 by draft `F_hf` ≠ top-3 by `fit_w1_v1` (any member differs); or Spearman(`fit_w1_v1`, `F_hf`) over the top 20 < 0.85 | **HF tier = verification only**: no fitness change; `hf_audit` mandatory for top-10 before promotion; WP-9/10 cancelled |
| G-C (search value) | WP-10 | Owner adopts `home_w1_hf_v1` for new Home campaigns | Keep `home_w1_v1` + mandatory audit |
| S-1 stop | Any HF job with WDDM spill > 0 | Rerun once one EPW step lower | Stop band; report |
| S-2 stop | > 10 % of HF evaluations in a run `hf_seam_fail` | — | PAUSE that night (`runs\nights\<night>\PAUSE`), H-C investigates |
| S-3 stop | > 15 % of a run's candidates `hf_band_refused_dof` | — | PAUSE; size bias would corrupt selection; owner told |
| S-4 budget | Any WP exceeds its GPU-h cap by 25 % | — | Stop at the next job boundary; report |
| G-R rough BEM | §13.2 Gate R | `rough_full_v1` frozen; arm C eligible | R1 rejected, recorded |
| G-F FDTD | §13.3 F-1..F-4, then the Gate R rank test | `rough_fdtd_v1` eligible for arm C | FDTD rejected with measured reason |
| G-S speed | §13.4 rules | WP-11a / S2 / S3 triggered | Recorded; no fork work |
| S-5 rough drift | Rough-vs-confirmed residual of the generation best above the Gate R/F tolerance on 3 consecutive generations | — | Arm C hands over to its resolved phase immediately |

---

## 7. Resources, budgets and rules

| Block | Resource | Cap | Gate to start |
|---|---|---|---|
| WP-0..4 | CPU, offline pytest | 2 extra workers; five BLAS caps = 1; free RAM ≥ 8 GiB; sustained CPU < 70 % | O-0 |
| WP-5 E0 | CPU meshing | ≤ 2 CPU-h; same guard | O-0 |
| WP-6A/M/D/T | GPU | 0.25 + 2.0 + 1.0 GPU-h | O-1, queue finished/released, lock free |
| WP-6X | CPU bempp | ≤ 6 CPU-h, free RAM ≥ 16 GiB, no concurrent heavy CPU | O-1 |
| WP-8 | GPU | ≤ 4.0 GPU-h | G-V, O-1 |
| WP-10 | GPU nights | pilot 2 × 6 GPU-h; escalation 4 × 6 GPU-h | G-B, WP-9, O-5 |
| WP-11 | per branch | per branch | trigger + owner |
| WP-R | GPU | + 0.5 GPU-h in WP-6M, + 0.5 GPU-h in WP-8 | O-1 |
| WP-S1 | GPU | 0.5 GPU-h | O-1 |
| WP-F | GPU + isolated venv | 2.0 GPU-h; two attempts per blocker | O-7, after G-R |

Never two GPU jobs; never `gpu-clean` or a lock edit while a queue owns the GPU; never kill
`julia.exe`; never edit `.venv`; never delete or rewrite cache entries, runs or records.
`HORNLAB_GPU_LOCK=refuse` for every GPU job. Record VRAM baseline + dedicated and shared peaks
for every measurement. No installs except via O-4 (NumCalc) or O-6 (none needed: D1 uses the
installed pin). No cloud uploads.

---

## 8. Owner decisions (only these)

| ID | Decision | Default recommended | Blocks |
|---|---|---|---|
| O-0 | Start offline implementation WP-0..5 now (CPU only, no imported-code edits) | Yes | everything |
| O-1 | Exclusive GPU research window after the live queue (≈ 3.5 GPU-h for WP-6, ≈ 4 GPU-h for WP-8) plus ≤ 6 CPU-h bempp on a quiet machine. O-1b: continue if 6T shows > 3.5× | Yes | WP-6, WP-8 |
| O-2 | HF product rule: (a) the same one angle held to 17.96 kHz, scored at `W_HF = 0.5`, `COLLAPSE_WEIGHT = 2.0`; (b) scored to 12.7 kHz, 12.7–18 kHz report-only; (c) report-only everywhere. All HF claims are ideal-source | (a) | WP-9 |
| O-3 | Sanction `search.fitness: home_w1_hf_v1` by AGENTS.md amendment (like D-21), opt-in, never ranked against J or `home_w1_v1` | Yes, after G-B pass | WP-9 |
| O-4 | Acquire NumCalc (only if T-N1/T-N2 fires) | Decide when triggered | WP-11b |
| O-5 | Contest budget: pilot 2 × 6 GPU-h; escalation 4 × 6 GPU-h | Pilot yes | WP-10 |
| O-6 | Sanction `solve.quadrature_order` (only if WP-11a is triggered) | Decide when triggered | WP-11a |
| O-7 | FDTD bake-off (WP-F): install `k-wave-python` (LGPL-3.0; Windows CUDA binaries, needs compute capability ≥ 7.5) and `trimesh` (MIT) into an isolated research venv; confirm that using an external FDTD code with HornFab adapters, plus bempp-cl potential operators for the far field, is consistent with hard rule 2 | Yes, after WP-R so both rough passes are compared on the same cohort | WP-F |
| O-8 | BEAT fork work S2/S3 (topic branches under `docs/guides/FORKS.md`) | Decide when S1 triggers it | WP-S2/S3 |

The reviewer has already settled the architecture, thresholds, EPW rules, frequency grids,
cohorts and fallbacks; none of them is an owner question.

---

## 9. Reconciliation with other plans (no duplication)

- **Close-out / live campaign:** no edits to imported modules, campaign configs or queue files
  while r2→system8→r3→r4 run; WP-9 waits for the queue to go idle. `home_w1_v1` and
  `J_v11` semantics untouched (D-21, D-25). Uses close-out's strict-resume guard instead of
  adding one.
- **Scientific AI Rev 5.2:** owns all learning on archived 8 kHz pools (GP, TabPFN/TabICL,
  PySR). This plan adds no model. It delivers a data contract: per design, the legacy response id
  + HF band response ids + `hf_report` + profile id + `lib_shas` + family/lineage, so Rev 5.2's
  successor can run C1 once ≥ 100 paired HF rows exist. Rev 5.2's "future smallest matched BEM
  proposal" can reuse `hf_band_audit.py`.
- **Solver speed program (2026-11-13):** reuses A1/A2/A4/A5 and pin `38e5b1f`; activates its
  deferred D1 as WP-11a and its deferred D2 ("verify a frequency range") as `hf_band_audit`.
- **CPU workflow acceleration:** uses its two-worker policy and BLAS caps; adds no scheduler.
- **Design Intelligence / Explorer:** WP-8 groups HF failures by family and mechanism
  descriptors (read-only use of `design_intelligence/descriptors.py`). Explorer display of
  `hf_report` is a later GUI task (not in this plan).
- **GUI unification:** no GUI work. HF rows show through existing run/verify identity later.
- **System block:** unaffected. HF complex pressures become available to `system/` later; no
  change to its contracts.
- **HF16K throat-mechanism program:** its p60/p65 finalists are directional and quarter-refused
  at HF; they enter this pipeline only via WP-11e or WP-11b.

---

## 10. Rollback

All new code is additive and opt-in. Profiles and the fitness are inert unless a config selects
`home_w1_hf_v1`; removing that value from configs restores today's behaviour bit-for-bit (WP-9
test). HF cache entries are new keys under the existing namespace and harm nothing; they are
never deleted. No pin changes in the main path. WP-11a/11d are reverted by the FORKS.md step 8
procedure (reinstall the previous SHA, restore the `pyproject.toml` line). A night using the HF
fitness is paused with `runs\nights\<night>\PAUSE`; its records stay valid under their own
fitness id.

---

## 11. Risks

| Risk | Guard |
|---|---|
| EPW that passes at 12 kHz fails at 18 kHz (pollution, throat) | 6M ladder + convergence sanity; `hf12k7_ext_v1` fallback |
| FP32 fused path loses accuracy at high k / N | 6X double-precision same-mesh cross-solve; 6A analytic |
| Narrow HF defects between 6-pts/oct samples | 6D dense audit rule → 8 pts/oct |
| Size bias: big horns refused at band B | DOF guard is typed; S-3 stop; E0 rule |
| Ideal-source optimism above 11.6 kHz | `above_cuton_frac` on every row; claims limited to geometry comparison |
| HF fitness rewards wide-and-wandering beams | Deviation is about the low-band one angle (OWNER RULE), both planes, worst-plane first |
| Timing model wrong by > 2× | 6T measures it before WP-8/10 budgets; O-1b |
| Contest underpowered | Pilot then 3 paired seeds; reported per seed, no significance claim |

---

## 12. Sources (local; external register is the dossier §8)

`docs/evidence/SPEED_ADOPTION_2026-11-14.md` (pin, ceiling, batching rejection);
`docs/evidence/FUSED_CUDA_2026-10-24.md` (assembly/solve split);
`docs/plan/HF16K_TIER_PROPOSAL_2026-11-29.md` (per-frequency anchors, plane guard, half-model
sizes); `docs/evidence/screen_12k_2026-11-23/ADOPTION_DECISION.md` (6 pts/oct, EPW 6 vs 8,
detection ≠ demotion); `docs/plan/HF_SCREEN_10K_PROPOSAL_2026-11-28.md`;
`docs/throughput/SOLVER_SPEED_IMPLEMENTATION_PLAN_2026-11-13.md` (A1–A5, D1, D2);
`docs/plan/closeout_2026-12-10/01_DECISIONS.md` (D-05, D-16, D-21, D-25);
`hornlab_search/search/home_fitness.py`; `hornlab_search/metrics/home_measurement.py`;
`hornlab_search/search/evaluate.py:882-1440`; `hornlab_search/config.py:29-95, 1763, 2118-2199`;
fork `hornlab_beat_bem/julia/src/BeatEngineDenseSolve.jl` (GMRES iteration ladder, routing),
`hornlab_beat_bem/capabilities.py` (quadrature orders); `runs/20261210T081511Z-screen-cb8e6f`
(leader mesh/solve timing); `scratch/ceiling_memwatch/*.json`;
`docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/` (WP4 cut-on, source basis).

---

## 13. Addendum 2026-12-11 PM — rough passes and solver speed

Prompted by the owner's question "is anything significantly faster, even a rough optimizer
pass?". Research record: Marburg 2024 frequency-sweep review (IJAV 29(3); full text read);
Huybrechs & Opsomer asymptotic compression (arXiv 1606.09178; 2D/research-stage, does not reduce
DOF, stays rejected); JAX-BEM (arXiv 2604.21431 v2; full text read); HELIOS README (GPU FDTD horn
optimizer); PFFDTD, Strata-FDTD and k-wave-python READMEs. BERIM (interior BEM + mouth Rayleigh
integral) was not readable (403); it is **rejected** anyway for these horns. It assumes an infinite
baffle at the mouth, which removes the lip and rear diffraction that rolled-lip and freestanding
Home designs are optimized for.

### 13.1 Speed menu (estimates; full-band 250 Hz–18 kHz per candidate on the 4,462-DOF leader)

| Route | Fidelity role | Est. s/candidate | vs resolved full band | Install | Status |
|---|---|---|---|---|---|
| Today, HF-blind (≤ 8 kHz, EPW 8) | legacy | ≈ 60 | — (no HF) | none | running |
| Resolved full band (legacy + `hf_ext`) | score | ≈ 115–180 | 1× | none | plan §4–5 |
| R1 coarse full-band BEM, EPW 4 (3 at the floor), HF 6 pts/oct, no balloon | rough steering | ≈ 20–35 | 4–6× faster | none | **WP-R** |
| F FDTD, quarter domain, 10–12 PPW at 18 kHz | rough steering | ≈ 5–25 (≈ 80 at 20 PPW) | 6–30× (tie at 20 PPW) | O-7 | **WP-F** |
| S1–S3 BEAT assembly speedups | all fidelities (new identities) | 1.3–2.5× per solve if gates pass | — | fork (O-8) | **WP-S** |
| Adjoint gradients | local polish | 3–10× fewer solves to converge locally | — | large R&D | DEFER |

R1 arithmetic: low band 1.1k DOF × 24 frequencies, band A 2.8k × 5, band B 5.6k × 4 with
`t(N)` of §4.6 and a ≈ 0.4 s per-frequency floor. F arithmetic: leader quarter box plus 15 mm
gap and 12-cell CFS-PML on the four open faces → 146 × 104 × 185 ≈ 2.8 M cells at 1.9 mm;
dt = dx/(c√3) = 3.2 µs; 25 ms = 7,800 steps → 2.2·10¹⁰ updates → ≈ 5 s at 4.4 Gcell/s (≈ 0.7× the
HELIOS 5060 Ti figure) plus voxelization; 15 PPW ≈ 25 s; 20 PPW ≈ 80 s.

### 13.2 WP-R — coarse full-band BEM rough pass (inside the GPU window O-1; no new code)

- Extend WP-6M with **EPW 3 and EPW 4 arms for all three bands**, including a coarse re-mesh of
  the ≤ 8 kHz band. This reuses `hf_band_audit.py` plus `mesh_acoustic_ab.py --f-max-hz` (WP-3)
  for the low band. Add ≤ 0.5 GPU-h.
- In WP-8, solve the whole C-B cohort a second time at the rough fidelity (≈ 30 s × ≤ 30 designs
  ≤ 0.5 GPU-h). Record per-frequency wall time and test `HORNLAB_FREQ_BATCH_SIZE` 4 and 12 at
  these small N (the 2026-11-14 rejection was measured at 6–8k DOF), via
  `tools/bench/throughput_matrix.py --batch-sizes 1,4,12`.
- **Gate R (pre-registered), on ≥ 20 C-B designs:** Spearman(rough `F_hf`, resolved `F_hf`)
  ≥ 0.85; ≥ 4 of the resolved top 5 inside the rough top 10; every material HF failure of §4.3
  flagged by the rough pass (recall 100 % on known collapses, ≥ 90 % overall); median |ΔBW| ≤
  4° and no systematic H-vs-V bias (|mean ΔH − mean ΔV| ≤ 1.5°). EPW 4 is tried first; EPW 3 is
  adopted only if it also passes. Pass → fidelity `rough_full_v1` (frozen EPW, grid,
  `balloon: false`) for arm C. Fail → R1 rejected and recorded.

### 13.3 WP-F — FDTD rough-pass bake-off (O-7; isolated venv; after WP-R)

- **Engine choice (settled):** `k-wave-python` with the k-Wave C++/CUDA binaries on Windows,
  because it is the only maintained, licensed GPU code found with a PML and Windows CUDA.
  PFFDTD (MIT, FCC low-dispersion grid, effective-surface-area boundaries) is the fallback under
  WSL2 if k-Wave's density-contrast walls fail F-2. It has no PML and outputs room impulse
  responses only, so it costs more adapter work. HELIOS (no license) and Strata-FDTD
  (unreliable docs, point sources only, no far field) are not used. Writing our own FDTD kernel
  is **not** proposed (hard rule 2).
- **Adapters (new, isolated, `tools/fdtd/`):** mirror the quarter mesh and voxelize it with
  `trimesh` (rigid = high-density voxels, ≥ 1 solid cell across the 3 mm wall). Throat velocity
  plane source matched to BEAT's ideal piston. Kirchhoff box sampled two cells inside the PML
  (p and normal velocity). FFT, then far field at 10 m on the HornFab cuts through
  **bempp-cl potential operators** (installed). Random sub-cell grid offset per evaluation.
- **Matrix:** C-M designs × {8, 10, 12, 15} PPW at 18 kHz; outputs 1–18 kHz H/V cuts at the
  HornFab angles; GPU cap 2.0 GPU-h; engineering timebox: two attempts per blocker (rule 8).
- **Gates:** F-1 pulsating-sphere far field within 0.5 dB to 18 kHz at the chosen PPW.
  F-2 vs resolved BEAT on C-M: median |ΔBW| ≤ 3°, max ≤ 8°, and every known collapse detected.
  F-3 grid-offset robustness: |ΔBW| between two random offsets ≤ 1.5° median. F-4 the chosen
  PPW costs ≤ 25 s per candidate measured end-to-end (voxelize + solve + far field). Pass all →
  extend Gate R's rank test to the C-B cohort; pass → fidelity `rough_fdtd_v1` competes with
  `rough_full_v1` for arm C (the faster passing one wins). Fail any → FDTD stays rejected for
  this program with the measured reason.

### 13.4 WP-S — BEAT solve speed

- **S1 (bench only, GPU 0.5 h, inside O-1):** new `tools/bench/beat_quadrature_bench.py` takes the `SolveConfig` from
  `BeatBackend.make_config`, replaces only `quadrature_order`, and calls the library directly on saved C-M band meshes with `quadrature_order` 1, 2, 4. It
  records the assembly/solve/field split from native diagnostics and the §5.6 6M metrics vs
  order 4. No production mapping.
- Order 2 passes all 6M screening bars on every C-M band mesh AND saves ≥ 25 % of band wall →
  WP-11a (O-6) for HF bands. Order 2 fails but far-pair-only error is within bars (computed by
  the bench from pairwise entry differences) → S3 trigger. Assembly ≥ 50 % at band-B N → S2
  trigger. Otherwise S2/S3 are not pursued.
- S2/S3 are fork topic branches under `docs/guides/FORKS.md` (opt-in env flag, default
  byte-identical, Julia testsets, FORKS step-6 validation, ceiling re-measure). Each is adopted
  only with ≥ 25 % saving at FORKS parity.

### 13.5 What stays out, and why

> **Correction 2026-12-29:** the first two of these builds are not needed for rigid walls. Two wall pressures give the
> gradient, and the mesh is simply rebuilt after each step ([adjoint method](../knowledge/ADJOINT_METHOD.md), KH-052).

Adjoint gradients (C4) are the largest lever for 18-knob local convergence, but need three
research builds (BEAT shape derivatives with singular terms, fixed-topology morphing in every
generator, a smooth W1 surrogate). JAX-BEM, the only open horn example, is at 948 elements and
≈ 100 GB per iteration, without validation. Revisit only if WP-10 shows that resolved and rough
arms both plateau. Neural operators, asymptotic compression, HNA/ray methods and BERIM stay
rejected for the reasons above. A Webster/transmission-matrix pre-screen (HELIOS uses one) is
loading-only and adds nothing to the existing `home_w1_v1` load term.
