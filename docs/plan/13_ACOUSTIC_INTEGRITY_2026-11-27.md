# HornFab Acoustic Integrity — Implementation Handoff Plan

**Controlling documents:** `HornFab_Acoustic_Integrity_Integrated_Implementation_Blueprint_v2.md` (dispatch authority), `HornFab_Throat_Loading_and_Driver_Coupling_Implementation_Blueprint.md` (retained intent/source ledger), local `AGENTS.md`, `docs/plan/01_CONTRACTS.md` (frozen).

**Release scope for this pass:** A/B/C + WP6 R0 only.
A = WP0; B = WP1/WP2; C = WP3/WP4; WP6 R0 = retrospective reflection diagnostics.
**Deferred and gated:** WP5 solve lanes, WP6 R1/R2, WP7, WP8, optimizer changes, production scoring changes.

---

## 0. Mission

Implement additive, CPU-only acoustic-integrity diagnostics for throat loading, source/port semantics, driver coupling, gate policy and retrospective reflection. Preserve all historical J values, score identities, gate verdicts and stored evidence. Do not make `bb_h=0.65` pass. Determine whether its failure is physically significant, a policy-definition difference, or a sampling-resolution issue.

**Expected deliverables**

1. Reproducible bb_h case report.
2. Additive loading/source-port measurement contract with quality checks.
3. Verified driver and exit registry for all 15 anchor drivers.
4. Research-only gate-policy evaluator with exact legacy adapters.
5. CPU driver-coupling pilot and matched comparison study.
6. WP6 R0 retrospective reflection diagnostics.
7. Bounded verification proposal and deferred-lane ledger.
8. Tests, docs, commits, evidence with explicit provenance labels.

---

## 1. Non-negotiable constraints

### Repository and process

- Work only in `C:/Users/hunte/Hrns/hornlab-search`.
- Branch: `hornfab-all-2026-11-18`. Do not create worktrees or branches. Do not switch branches.
- Use `.venv\Scripts\python.exe`. Never bare `python`.
- No GPU jobs. No `hornlab-search` solve, no BEM/FEM/mesher run, no `gpu-clean` (stale lock stays untouched).
- No commit/push by subagents. Parent integrator performs all git mutations.
- Every pushed commit updates `docs/CONTINUITY.md` and `docs/ISSUES.md`.
- Commit only files changed by this task. Never stage:
  - `docs/evidence/screen_12k_2026-11-23/experiment/`
  - root `scratch_*` folders
  - existing uncommitted research-M1 files (`hornlab_search/gui/data_sources.py`, `research/*`, etc.)
- Do not modify `.venv`, installed HornLab packages, frozen `01_CONTRACTS.md`, or another lane’s files.
- Paste real terminal output for every checkpoint. A checkpoint without bytes is not done.

### Code boundaries

- Do not rewrite historical scoring: no edits to `scalar_v7.py` `_load_v7`, `scalar_v9/v10/v11`, `gate_audit.py` behavior, or `acoustic_v2._sustained_onset`.
- Do not change production defaults, objective weights, gate thresholds, or briefs.
- Do not add `tools/__init__.py`.
- Do not add a solver, mesher, gmsh writer, Green’s function, or plotting library.
- Do not use `np.interp` outside the sampled support.
- Do not clip negative resistance or `T` outside `[0,1]` to hide passivity errors.
- Do not infer missing driver parameters from nominal size, coil diameter, power rating, frequency range, or another driver.
- Do not rank raw J across objective/brief identities.
- Do not claim measured acoustic performance, standards compliance, safe SPL, or calibrated driver coupling from this CPU work.

---

## 2. Verified local truth set

### 2.1 Workspace state

| Item | Value |
|---|---|
| Branch | `hornfab-all-2026-11-18` |
| Local HEAD | `d2273848` |
| v2 snapshot | `626a7c65`; ancestor of HEAD |
| v1 SHA-256 | `1617680a24b9789249f597c0f44d944579a4e383fd8ca325c0ffb4eac68058c3` |
| Canonical checkout | `C:/Users/hunte/Hrns/hornlab-search` |
| Unrelated dirty files | research-M1 files; do not stage |
| GPU state | no GPU job planned; stale 11-26 lock untouched |

### 2.2 bb_h experiment

Evidence root: `docs/evidence/cd_backbone_2026-11-25/`
Predeclared rules: `PREDECLARED.md`; implementation: `analyze.py`; report: `README.md`.

**Critical implementation fact:** `analyze.py:129` defines:

```python
min_re_z_from_900 = float(re[f >= 880].min())
```

So the study rule named “from 900 Hz” actually filters at **880 Hz and has no upper cap**. Pass rule 5 is:

```text
min Re(z) over f >= 880  >=  control_min_re_z - 0.1
```

The v11 objective uses `[F_X, min(band_hi, f11)]` with an **absolute 0.5 floor**. `gate_audit.gate_loading` uses the same window but its own missing-data handling and hard-coded constants. These are three different policies.

### 2.3 Exact h065 result

| Quantity | h065 | control | h065_th025 |
|---|---:|---:|---:|
| Run dir | `runs/20261125T131111Z-verify-1f727a` | `runs/rolled_lame_anchor_verify_2026-11-24/rolled` | `runs/20261125T153942Z-verify-eff909` |
| Design hash | `aaccb6c1b730` | `fa5b207bca6d` | `a155f19db56e` |
| Exact v11 replay J | **4.6755183089792665** | **8.120908895342117** (with matched brief) | **4.678685677764932** |
| v11 `load` term | 0.0 | 0.0 | 0.0 |
| Study min Re z `f>=880` | **0.8638432119292511 @ 896.28 Hz** | **0.9908789007709835 @ 2036.74 Hz** | **0.9928** |
| Study floor `control - 0.1` | 0.8908789007709835 | — | — |
| Study violation | **+0.0270356888417324** | — | pass |
| Re z exact 900 Hz log-interp | 0.8743 | — | 1.0991 |
| v11 window `[900,5600]` min | 0.9948894300149006 | 0.9908789007709835 | 0.9928 |
| `gate_audit.gate_loading` | **PASS** | PASS | PASS |

**Interpretation to encode, not overclaim:** h065’s J is exact and lowest among the primary sweep. Its study-rule failure is a narrow 896.28 Hz near-cutoff dip against a control-relative floor, not an objective load penalty. The 900 Hz interpolated value is still below the study floor. There is no dense LF grid. Physical significance remains `[unresolved]`. Do not change J or the historical verdict.

**Control-run caveat:** the control run has no `config.yaml`. `replay_run_dir` returns `additional_data_or_solve_required` with reason `missing_target` unless given the matched v11 brief. Replay it with:

```python
brief = brief_from_config(Path("runs/20261125T131111Z-verify-1f727a/config.yaml"))
replay_run_dir(control_run, "fa5b207bca6d", brief=brief)
```

Record `brief_source = "reconstructed_from_matched_run"`.

### 2.4 bb_h sweep manifest for WP0

| Job | Run dir | Design hash | J |
|---|---|---:|---:|
| control | `runs/rolled_lame_anchor_verify_2026-11-24/rolled` | `fa5b207bca6d` | 8.120908895342117 |
| h050 | `runs/20261125T005748Z-verify-576beb` | `5d7e895fb799` | 5.406979987985896 |
| h100 | `runs/20261125T005859Z-verify-a8c159` | `7ccb8ca2d05f` | 5.559357432168108 |
| lame_h050 | `runs/20261125T010025Z-verify-9884a8` | `5356b7b8ff3b` | 7.856915856839918 |
| lame_h100 | `runs/20261125T010117Z-verify-31638b` | `b95a5bd14d89` | 7.9943012212322575 |
| h050_epw9 | `runs/20261125T010331Z-verify-972a9e` | `5d7e895fb799` | 5.377030809139798 |
| h035 | `runs/20261125T130851Z-verify-38c04e` | `987d88259433` | 6.473473808745943 |
| h045 | `runs/20261125T131005Z-verify-1cac90` | `a211fd8aec61` | 5.7429473498970385 |
| h065 | `runs/20261125T131111Z-verify-1f727a` | `aaccb6c1b730` | 4.6755183089792665 |
| h065_th025 | `runs/20261125T153942Z-verify-eff909` | `a155f19db56e` | 4.678685677764932 |
| h065_th030 | `runs/20261125T154048Z-verify-727459` | `9e540821574a` | 5.005758989471142 |
| h065_ri022 | `runs/20261125T154149Z-verify-d92d5e` | `b4e499b42a45` | 4.348819331702018 |
| h065_ri038 | `runs/20261125T154255Z-verify-07c9c4` | `47790d111bf1` | 5.232931088347361 |
| h050_th025 | `runs/20261125T154402Z-verify-94038c` | `cda0da0fe14f` | 5.2719479184923745 |
| h080_th030 | `runs/20261125T154554Z-verify-4a2a3b` | `c9c809221014` | 4.874625938572689 |
| h065_th025_epw9 | `runs/20261125T154757Z-verify-9417e2` | `a155f19db56e` | 4.662802279420937 |

Note: `h065_ri022` has the lowest J in the sweep but fails the study loading rule. Do not let a J-only table imply it is the winner.

### 2.5 Existing code behavior to preserve

| File | Behavior |
|---|---|
| `objective/scalar_v7.py::_first_crossing_hz` | First ascending log2-f crossing; linear in z; first sample above threshold returns grid start as upper bound; no bracket → `None`. |
| `objective/scalar_v7.py::_load_v7` | `raw = max(0, log2(1.6*LFP20/F_X)) + max(0, 0.5 - min Re z over [F_X, min(band_hi, f11)])`; unmeasurable → `NAN_TERM_FILL`. |
| `objective/scalar_v7.py::_resolve_f11_hz` | `loaded_hi_hz` explicit → driver-exit f11 → stored design f11 → `band_hi`. |
| `tools/rescore/gate_audit.py::gate_loading` | Hard-coded `LFP_RE_Z=0.2`, ratio `1.6`, floor `0.5`; own crossing semantics; `hi = min(band_hi, f11)`; missing z unresolved. |
| `tools/analysis/xo_loading_report.py` | `balloon_power_per_accel` assumes theta-phi `sin(theta)` quadrature and full sphere; `input_power_per_accel` uses `0.5 rho c Re(z) S / ω²`; `rel_db` NaN outside grid; CLI summary hard-codes 828 Hz. |
| `metrics/acoustic_v2.py::_sustained_onset` | Requires all subsequent samples to pass + dwell count; historical; do not migrate callers. |
| `metrics/loudness.py::throat_area_m2` | Tag area × quadrant factor; missing → NaN; not a shape check. |
| `driver/compression.py::drive` | Engineering convention; conjugates BEM z; `vt` complex but returns `np.abs(vt)`; `p_axis` magnitude-only; `compression_ratio=Sd/area` is an assumption. |
| `solve/beat.py` | `z = imp * (-jω)/(ρc)`; `imp` is area-weighted mean cap pressure per unit acceleration; `exp(-iωt)`; meta has `source_motion`, no `medium`. |
| `solve/bempp.py` | Same z formula with `RHO_AIR/C_AIR`; `velocity_sources={SOURCE_TAG:1.0}`; meta says unit normal acceleration; `source_motion` absent; do not infer. |
| `solve/phasor.py` | `OURS = exp(-iωt)`, `BOUNDARY_LAB = exp(+iωt)`; conversion is conjugation. |
| `compare/hornfab_side.py::accel_to_canonical` | `conj(p * (-jω))` = pressure per 1 m/s in `exp(+jωt)`; canonical `H_v^+`. Reuse this. |
| `system/contracts.py::SourceBasis` | `per_input = V_rms` or `normal_velocity_mps`; `exp(+jωt)`; phase-once; `compatible_for_sum_with`. |
| `system/combine.py` | Refuses magnitude-only; coherent sum; no extra propagation phase. |
| `metrics/spinorama.py` | Cuts ±90°, not full ER. |

---

## 3. Architecture

### 3.1 Layering rule

```
solve/ + metrics/loudness  ->  metrics/loading.py  ->  objective/loading_policy.py
compare/hornfab_side       ->  metrics/loading.py
driver/compression.py      ->  driver/coupling.py  ->  tools/analysis/driver_coupling_report.py
metrics/loading.py         ->  metrics/reflection.py -> tools/analysis/reflection_retrospective.py
driver/catalog.py          ->  driver/coupling.py
```

- `metrics/loading.py` must not import `objective/`.
- `objective/loading_policy.py` may import `metrics/loading.py` and `objective/scalar_v7.py`.
- `driver/coupling.py` may import `driver/compression.py`, `driver/catalog.py`, `metrics/loading.py`, `meh/dsp.py`.
- `tools/analysis/*.py` are thin CLIs; reusable logic lives in modules.
- No solver imports in WP0–WP4 diagnostics.

### 3.2 New modules and tools

| Path | Purpose |
|---|---|
| `hornlab_search/metrics/evidence.py` | Evidence grades, origin labels, deterministic IDs, atomic JSON sidecars. |
| `hornlab_search/metrics/loading.py` | SourcePortSpec, LoadingMeasurementSpec, LoadingResult, crossings, onset, deficits, power, passivity, quadrature, closure, reflection proxy. |
| `hornlab_search/objective/loading_policy.py` | LoadingPolicySpec, GateOutcome, legacy profiles, aggregate semantics. |
| `hornlab_search/driver/catalog.py` | DriverSpec/InterfaceSpec/DriverModelSpec loader, validation, P12 adapter, cache/interface matching. |
| `hornlab_search/driver/coupling.py` | Tier B coupling wrapper, complex transfer, same-voltage/equal-target metrics, filters, unresolved flags. |
| `hornlab_search/metrics/reflection.py` | WP6 R0 plane-wave reference, proxy, port reflection, spherical counterexample. |
| `tools/analysis/throat_loading_case.py` | WP0 bb_h case report. |
| `tools/analysis/loading_policy_audit.py` | WP4 sensitivity/policy audit over stored runs. |
| `tools/analysis/driver_coupling_report.py` | WP3 driver-coupled comparison report. |
| `tools/analysis/reflection_retrospective.py` | WP6 R0 retrospective reflection report. |
| `drivers/catalog/*.yaml` + `INDEX.md` | Verified driver registry. |
| `docs/evidence/throat_loading_coupling_2026-11-27/**` | All evidence, CSV/JSON/Markdown/plots. |

### 3.3 Artifact identity and evidence grades

Implement in `metrics/evidence.py`:

```python
EvidenceGrade = Literal[
    "sampled", "interpolated_bounded", "converged_model",
    "measured_calibrated", "unsupported",
]
EvidenceOrigin = Literal[
    "published", "repo_reported", "replayed", "new_solve", "inferred", "unresolved",
]
```

Functions:

```python
canonical_json(obj) -> str          # sorted keys, allow_nan=False, numpy-safe
artifact_id(kind: str, payload: dict) -> str   # domain-separated SHA-256[:16]
write_sidecar(path, payload) -> None           # atomic temp + os.replace
```

Rules:

- Missing values are `null` + `reason`, never zero.
- Every diagnostic result carries `source_port_id`, `measurement_id`, `algorithm_version`, `evidence_grade`, `provenance`.
- Duplicate physical solves count once; keep per-policy scores.

---

## 4. Binding physical and mathematical contract

### 4.1 Source normalization

- Native storage: `H_a^-` = complex Pa per unit normal acceleration, `exp(-jωt)`.
- Canonical analysis: `H_v^+ = +jω conj(H_a^-)` in Pa/(m/s), `exp(+jωt)`. Reuse `compare.hornfab_side.accel_to_canonical`.
- Compatible uniform source: `p_RMS^+ = H_v^+ v_RMS^+`.
- Do not multiply complex pressure by `|ω|` when phase is needed.
- Do not apply an output phase reference twice.
- Peak stored fields: power uses `1/2`; RMS uses no `1/2`.
- Transfer per unit amplitude does not itself require `sqrt(2)`; convert actual amplitudes consistently.

### 4.2 Power

- Peak: `P_in = 0.5 ρ c S Re(z) |v|²`.
- RMS: `P_in = ρ c S Re(z) |v_rms|²`.
- `Z0 = ρc/A`; `z = Z_ac/Z0`; `Γ=(z-1)/(z+1)`; `T=1-|Γ|²` only for a validated plane-wave port.
- `Γ` on a spherical cap is `plane_wave_reference_mismatch`, not measured reflectance.
- General basis: `v_n(x)=Σ b_j(x) q_j`, `e_i=∫ conj(b_i) p dS`, `P=Re(qᴴe)` RMS.
- Uniform normal: `b=1`, `e=S p_mean`, `q=v`.
- Axial motion: `b=n·axis`, generalized effort weighted accordingly.
- A surface cap area is not automatically a planar port area. Do not derive `Q` or compression ratio from nominal inch class or cap area alone.
- Passive multiport: `(Z+Zᴴ)/2` positive semidefinite within tolerance.

### 4.3 Counterexamples and limits

- Matched straight duct: `z=1`, `R=1`, `X=0`, `Γ=0`, accepted=1.
- Rigid/lossless reactive termination: `R=0`, `|Γ|=1`, accepted=0.
- Outgoing spherical wave at radius `r`:
  `z=(kr)²/(1+(kr)²) + j kr/(1+(kr)²)` (engineering).
  At `kr=0.5`: `R=0.2`, `X=0.4`, proxy `|Γ|²=0.5`, despite no incoming spherical mode.
- `f11 = 1.84118 c/(π d)` with actual diameter. It is a possible propagation cut-on, not a maximum operating frequency or universal validity cutoff.
- LFP20 assumes asymptote near 1. No universal 1.6 multiplier or 0.5 floor.

### 4.4 Gate semantics

For violation-positive margin `g`:

- Constraint PASS: `g_hi <= 0` and all required data/validity/coverage conditions hold.
- Constraint FAIL: `g_lo > 0`.
- Otherwise UNRESOLVED.
- Aggregate: any robust required failure → FAIL; all required pass → PASS; otherwise UNRESOLVED.
- NOT_APPLICABLE only by explicit policy exclusion, never because data are missing.
- Record separate common evaluation band and source/model validity band; show coverage fraction and missing segments.
- A rank winner may fail a gate; weighted-objective compensation is not a contradiction.

---

## 5. Work packages

### WP0 — bb_h case report (Agent A)

**Goal:** Reproduce exact historical J and every loading policy interpretation; determine mismatch category without solving.

**Files**

- Create `tools/analysis/throat_loading_case.py`.
- Create `docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case/manifest.json`.
- Create `.../bb_h_case/candidates.csv`.
- Create `.../bb_h_case/case.json`.
- Create `.../bb_h_case/README.md`.
- Create `.../bb_h_case/z_rx.png` (optional but required for report completeness).

**Steps**

1. Hard-code/replay the manifest from §2.4. For each row:
   - Resolve response path from run-relative path, not design hash alone.
   - Replay J with `replay_run_dir(run, design_hash, brief=...)`.
   - For control, supply the matched brief from the h065 run and record reconstruction.
   - Capture `status`, `j`, `stored_j`, `parity_delta`, `physical_id`, `score_id`, `terms`, `diagnostics`.
2. Reproduce v11 `load` pieces with `_load_v7`/`_first_crossing_hz` and actual resolved constants from the run config.
3. Reproduce study rule 5 exactly:
   - `min Re(z)` over `f >= 880`, **no upper cap**.
   - floor = control min − 0.1.
   - binding frequency and margin.
4. Compute exact-XO R:
   - If 900.0 Hz is a stored sample: `support="measured"`.
   - Else log-f interpolation: `support="interpolated"`, record bracket.
   - If 900 outside grid: `support="missing"`.
5. Compute objective window `[900, min(5600, f11)]` and `gate_audit` window `[900, min(8000,5600)]` separately.
6. Compute `J_minus_load = J - w_load * terms["load"] * tol_load` (diagnostic only).
7. Deduplicate by `physical_id`; record duplicates.
8. Write `candidates.csv` with every required column:
   `bb_h, geometry_hash, solve_hash, source_id, mesh_id, J, weighted_terms, J_minus_load, fX, f_actual_xo, gate_thresholds, upper_bound, LFP20, LFP20_bracket, LFP20_support, R_at_fX, X_at_fX, R_at_fX_support, min_R, min_R_hz, min_R_window, binding_violation, deficient_band_width, status, gate_margin`.
9. Write README with:
   - `[repo reported]`, `[replayed]`, `[inferred]`, `[unresolved]` labels;
   - the three-policy mismatch;
   - the exact h065 numbers;
   - the statement that dense-grid significance is unresolved;
   - the statement that `h065_ri022` has lower J but fails loading;
   - no claim that h065 is “good” or “bad” acoustically.

**Tests**

- `tests/test_tools_throat_loading_case.py`:
  - exact replay J for h065 and h065_th025;
  - control replay with matched brief;
  - study rule returns fail at 896.28 with margin ≈0.0270;
  - exact-900 interpolation support flag;
  - objective/gate_audit pass;
  - no solver import and no writes outside `--out`.

**Acceptance**

- Re-running the tool produces byte-identical CSV/JSON for the fixed manifest and store state.
- README states all three policies side by side.
- No historical file written.

**Dependencies:** none. Can start immediately.

---

### WP1 — additive loading/source-port contract (Agent B)

**Goal:** Implement pure physical metrics and quality checks over a stored `Response`, with no solver and no score rewrite.

**Files**

- Create `hornlab_search/metrics/evidence.py`.
- Create `hornlab_search/metrics/loading.py`.
- Create `tests/test_metrics_evidence.py`.
- Create `tests/test_metrics_loading.py`.

**API contract (exact names are mandatory for downstream lanes)**

```python
@dataclass(frozen=True)
class SourcePortSpec:
    source_tags: tuple[str, ...]
    reference_plane: str | None
    normal_convention: str
    source_basis: Literal[
        "uniform_normal_velocity", "uniform_axial_motion",
        "modal_coefficients", "measured_field", "unknown",
    ]
    native_excitation: str | None
    native_time_convention: str
    canonical_basis: SourceBasis | None
    phasor_basis: Literal["peak", "rms"]
    rho_kg_m3: float
    c_m_s: float
    medium_source: Literal["response_meta", "repo_default_unverified"]
    driven_area_m2: float | None
    projected_interface_area_m2: float | None
    shape: str | None
    diameter_mm: float | None
    cap_radius_mm: float | None
    cap_angle_deg: float | None
    adapter: str | None
    symmetry_multiplier: int
    validity_band_hz: tuple[float, float] | None
    provenance: dict
    missing: tuple[str, ...]
    source_port_id: str

    @classmethod
    def from_response(cls, resp, **overrides) -> "SourcePortSpec": ...
    def to_system_basis(self) -> SourceBasis: ...
```

```python
@dataclass(frozen=True)
class LoadingMeasurementSpec:
    algorithm_version: str = "loading-v1"
    lfp_thresholds: tuple[float, ...] = (0.2, 0.5, 0.7)
    r_min: float = 0.5
    evaluation_band_hz: tuple[float, float] | None = None
    weighting: Literal["equal_log", "custom"] = "equal_log"
    weights: np.ndarray | None = None
    sustained_onset: dict = field(default_factory=dict)
    smoothing: dict = field(default_factory=dict)
    phasor_basis: Literal["peak", "rms"] = "peak"
    power_floor_w: float = 1e-12
    reflection_mode: Literal["proxy", "port"] = "proxy"
    port_mode_verified: bool = False
    evidence_grade: EvidenceGrade = "sampled"
    provenance: dict = field(default_factory=dict)
```

```python
@dataclass(frozen=True)
class CrossingResult:
    threshold: float
    hz: float | None
    bracket_hz: tuple[float, float] | None
    support: Literal["measured", "interpolated", "censored_low", "unresolved_above", "missing"]
    note: str

@dataclass(frozen=True)
class SustainedOnsetResult:
    onset_hz: float | None
    bracket_hz: tuple[float, float] | None
    status: Literal["valid", "censored_low", "not_reached", "unresolved_gap", "missing"]
    hi_hz: float | None
    min_dwell_octaves: float
    max_gap_octaves: float
    first_pass_hz: float | None
    largest_gap_octaves: float | None

@dataclass(frozen=True)
class LoadingResult:
    freqs_hz: np.ndarray
    z: np.ndarray
    r: np.ndarray
    x_eng: np.ndarray
    crossings: dict[float, CrossingResult]
    min_r: dict
    sustained_onset: SustainedOnsetResult
    first_contiguous_interval: dict
    duration_below_octaves: float | None
    integrated_deficit: float | None
    worst_deficit: float | None
    quantile_deficit: dict
    reflection_mismatch: np.ndarray | None
    accepted_power_proxy: np.ndarray | None
    power: dict
    quality: dict
    source_port_id: str
    measurement_id: str
    algorithm_version: str
    evidence_grade: EvidenceGrade
    missing: tuple[str, ...]
    warnings: tuple[str, ...]
```

**Functions**

```python
validate_frequency_grid(freqs_hz) -> np.ndarray
first_crossing(freqs_hz, values, threshold) -> CrossingResult
sustained_onset_bounded(freqs_hz, mask, hi_hz, min_dwell_octaves, max_gap_octaves) -> SustainedOnsetResult
first_contiguous_interval(freqs_hz, mask, min_dwell_octaves=0.0) -> dict
integrated_deficit(freqs_hz, r, lo_hz, hi_hz, r_min, weights=None) -> dict
duration_below(freqs_hz, r, threshold, lo_hz, hi_hz) -> dict
deficit_quantiles(freqs_hz, r, lo_hz, hi_hz, r_min, quantiles=(0.5,0.9,0.95)) -> dict
ripple_flags(freqs_hz, r, smooth_fraction=0.1, max_width_octaves=0.1) -> dict
power_uniform_normal(area_m2, z, velocity, phasor_basis) -> np.ndarray
power_generalized(q, e, phasor_basis) -> np.ndarray
passivity_margin(z_matrix, tolerance=1e-9) -> dict
plane_wave_mismatch(z) -> np.ndarray
accepted_power_proxy(z) -> np.ndarray
spherical_wave_impedance(kr) -> np.ndarray
balloon_quadrature(resp) -> dict
energy_closure(resp, source_spec, spec) -> dict
measurement_id(source_port_id, spec, freq_mask) -> str
build_loading_result(resp, source_spec, spec) -> LoadingResult
```

**Implementation notes**

- Use `compare.hornfab_side.accel_to_canonical` for `H_v^+`.
- Use `loudness.throat_area_m2`; do not derive area from diameter.
- `SourcePortSpec.from_response`:
  - `source_motion` from `meta.source_motion`; if absent → `None`, not “normal”.
  - `medium` from `meta.medium` if present; else repo defaults with `medium_source="repo_default_unverified"`.
  - `canonical_basis = SourceBasis(per_input="normal_velocity_mps", distance_m=..., angular_frame="hornfab_cuts_hv", source_geometry_hash=...)`.
  - `shape/diameter/reference_plane/adapter` unknown unless explicitly supplied; list them in `missing`.
- `validate_frequency_grid` rejects nonpositive, nonfinite, unsorted, duplicate frequencies with a clear `ValueError`. Do not silently average duplicates.
- Crossings must not bridge NaN samples. A NaN inside a candidate bracket → `unresolved_above`/`missing`, not interpolation.
- `sustained_onset_bounded`: all samples in `[onset, hi]` must pass; span in octaves ≥ dwell; every consecutive gap ≤ max gap; if a gap is larger → `unresolved_gap`; end-of-band-only pass cannot qualify.
- `integrated_deficit`: trapezoid in `ln f` only across consecutive finite samples; denominator over covered intervals; report coverage fraction; no interpolation over NaNs.
- `balloon_quadrature`: detect `meta.balloon_grid=[n_theta,n_phi]` and regular theta/phi; weights `sin(theta) dtheta dphi` normalized to `4π`; validate sum; arbitrary point grids → `unsupported`.
- `energy_closure`: peak power uses `1/2`; RMS no `1/2`; mask denominators below `power_floor_w`; return absolute W error and relative error; do not turn invalid into zero.
- `passivity_margin`: `eigvalsh((Z+Zᴴ)/2).min()`; negative beyond tolerance → invalid; no clipping.
- `accepted_power_proxy`: `1 - mismatch²`; if outside `[0,1]`, flag inconsistency; do not clip.

**Tests (minimum)**

1. Straight duct `z=1` → R=1, X=0, mismatch=0, accepted=1.
2. Spherical outgoing at `kr=0.5` → R=0.2, X=0.4, proxy power 0.5; label synthetic.
3. Rigid reactive `z=1j` → R=0, mismatch=1, accepted=0.
4. Negative R → flagged, not clipped.
5. Peak vs RMS power factor 2.
6. Doubling area at fixed v doubles power; fixed Q halves it.
7. Missing area → unresolved, not nominal substitution.
8. Grid: unsorted, duplicate, nonpositive, NaN, single point.
9. Crossing: initial above, never crossing, one NaN, bracket interpolation, no extrapolation.
10. Onset: end-of-band-only, short dwell, large gap, censored low, first contiguous interval.
11. Integrated deficit analytic: constant R below threshold; interior gap coverage; quantiles.
12. Quadrature: analytic sphere, directional field, missing balloon, near-zero denominator, arbitrary grid unsupported.
13. Passivity: PSD valid; negative eigenvalue invalid.
14. Deterministic IDs; null+reason JSON; no NaN.
15. `SourceBasis` adapter round-trip.

**Acceptance**

- All tests pass.
- No solver import in `loading.py` (test by import graph or monkeypatch).
- Every unresolved field appears as `None` + reason.
- `LoadingResult` can be built from the h065 response without error.

**Dependencies:** none, but B must publish the dataclass field names early because D/E/F depend on them.

---

### WP2 — verified driver and exit registry (Agent C)

**Goal:** Build the registry schema and verify all 15 anchor drivers/variants from primary sources.

**Files**

- Create `drivers/catalog/INDEX.md`.
- Create `drivers/catalog/*.yaml` (one per driver/variant).
- Create `hornlab_search/driver/catalog.py`.
- Create `tests/test_driver_catalog.py`.
- Create `docs/evidence/throat_loading_coupling_2026-11-27/driver_catalog/{README.md,provenance.csv}`.

**YAML schema**

```yaml
schema: hornfab_driver_catalog_v1
identity:
  manufacturer: FaitalPRO
  model: HF1440
  variant: HF1440-8
  impedance_ohm: 8
  architecture: single_diaphragm_annular   # or single_diaphragm_dome, coaxial_multiport, ...
  source_url: https://...
  source_retrieved_utc: "2026-11-27"
  source_revision: "web page, 2026-11-27"
  evidence_grade: published
interface:
  nominal_exit: "1.4 in"
  actual_exit_diameter_mm: 35.8
  exit_angle_deg: null
  exit_angle_convention: combined_exit   # half | full | combined_exit | unknown
  adaptation_throat: none                # none | conical | ...
  adaptation_throat_length_mm: null
  mounting: "4 x M6 on 102 mm PCD"
  reference_plane: "driver exit"
  port_velocity_basis: unknown
model:
  published: {}
  fitted: {}
  assumed: {}
  unavailable: [sd_cm2, bl_tm, mmd_g, fs_hz, qms, cms_mm_per_n]
  p12_complete: false
limits:
  min_crossover_hz: 700
  min_crossover_filter: "12 dB/oct or higher high-pass"
  min_crossover_condition: "measured on FaitalPRO LTH142 horn"
  power_aes_w: 120
  power_condition: "2 h AES 2-1984 Rev. 2003"
  sensitivity_db: 109
  sensitivity_condition: "1 W / 1 m, averaged within frequency range, LTH142 horn"
  frequency_range_hz: [500, 20000]
  xmax_mm: null
  calibrated_validity_band_hz: null
notes: ""
```

**Catalog API**

```python
load_catalog(root: Path = DRIVERS_CATALOG) -> dict[str, DriverSpec]
load_driver(path: Path) -> DriverSpec
validate_driver_spec(spec: DriverSpec) -> None
class DriverSpec:
    identity: DriverIdentity
    interface: InterfaceSpec
    model: DriverModelSpec
    limits: DriverLimitSpec
    def as_compression_driver(self) -> CompressionDriver: ...
    def interface_matches_response(self, resp) -> InterfaceMatch: ...
def cache_reusable(previous: DriverSpec, current: DriverSpec, interface_unchanged: bool) -> tuple[bool, str]
def f11_hz(actual_exit_diameter_mm: float, c_m_s: float = 343.0) -> float
```

**Behavior**

- `as_compression_driver()` maps only published P12 fields. If any required field is missing, raise `DriverModelIncomplete` listing missing keys. Never fill from another driver or bracket.
- `architecture` values:
  - `single_diaphragm_dome`
  - `single_diaphragm_annular`
  - `coaxial_multiport`
  - `unknown`
- Coaxial/multiport → `UnsupportedArchitecture` for scalar coupling.
- `interface_matches_response`: use `actual_exit_diameter_mm` vs `SourcePortSpec.diameter_mm` if known; else area-equivalent diameter with `shape_verified=False`; never use nominal inch class.
- `cache_reusable`: same geometry/mesh/solve/source/mount/medium/fidelity/interface → reusable; different motor parameters on same exact interface → reusable; new diameter/angle/adapter/cap/nonuniform source → not reusable.
- 8 Ω and 16 Ω variants are separate identities; no mixing.

**Research annex — verified starting values**

Agents must re-open each source and record exact condition text. Do not copy values without provenance.

| Model | Actual exit | Imp. | Published min XO | Power | Sensitivity | Notes / primary source |
|---|---:|---:|---:|---|---|---|
| FaitalPRO HF1440 | 35.8 mm | 8 Ω | 700 Hz, ≥12 dB/oct | 120 W AES / 240 W max | 109 dB | Radial plug; “Combined Exit”; no adaptation throat; LTH142. |
| FaitalPRO HF108 | 25.4 mm | 8 Ω | 1300 Hz, ≥12 dB/oct | 60 W AES / 120 W max | 109 dB | Dome; annular plug; 31° conical adaptation; 1" 50×40 horn. |
| FaitalPRO HF146-16 | 35.6 mm | 16 Ω | 900 Hz, ≥12 dB/oct | 80 W above 0.9 kHz; 40 W above 0.65 kHz | 109 dB | Dome; annular; 29° conical adaptation; LTH142. |
| FaitalPRO HF200 | 50.8 mm | 8 Ω | 900 Hz, ≥12 dB/oct | 70 W above 0.9 kHz; 50 W above 0.65 kHz | 109 dB | Ti dome; annular; 24° conical adaptation; 2" 90×40 horn. |
| FaitalPRO HMF200 | 50.8 mm | 8 Ω | 450 Hz, ≥12 dB/oct | 40 W AES / 80 W max | 108 dB | Paper double-edge cone; annular; combined exit; no adaptation throat. |
| B&C DE250 | 25 mm | 8 Ω | 1600 Hz | 60 W nominal / 120 W continuous | 108.5 dB | Polyimide; 0.11 mH; 1.85 T; 2×M6 180°/76 mm + 3×M6 120°/57 mm. |
| B&C DE1090TN-16 | 36 mm | 16 Ω | 800 Hz, ≥12 dB/oct | 120 W nominal / 240 W continuous | 109 dB | Ti; 0.18 mH; 1.9 T; ME90; 4 V for 16 Ω. |
| B&C DE1085TN-8 | 50 mm | 8 Ω | 800 Hz, ≥12 dB/oct | 140 W nominal / 280 W continuous | 109 dB | Ti; 0.18 mH; 1.95 T; ME60; 2.83 V for 8 Ω. |
| 18 Sound ND1460A-16 | 35 mm | 16 Ω | 800 Hz, ≥12 dB/oct | 80 W nominal / 160 W continuous | 110 dB | Al dome + PEN surround; 75 mm VC; 1.9 T; 2.83 V condition is for 8 Ω; record exact 16 Ω condition. |
| 18 Sound HD1480T | 35.5 mm (PDF) / 35 mm (page) | 8 Ω | 800 Hz page; description says 1.2 kHz | 100 W AES above 1.2 kHz / 200 W program | 109 dB | Ti-Pen; 1.8 T; ferrite; **conflict**: published recommended XO 800 Hz vs description “lowers minimum crossover to 1.2 kHz”. Record both, do not choose silently. |
| Celestion CDX1-1412 | 25 mm | 8 Ω | 2000 Hz, 12 dB/oct | 35 W AES / 70 W continuous | 106 dB | Polyimide; 35 mm VC; 2×M5 52 mm PCD; 16 Ω variant available. |
| Celestion CDX14-3050 | 36 mm | 8 Ω | 1000 Hz, 12 dB/oct | 75 W AES / 150 W continuous | 106.5 dB | Ti; 75 mm VC; 4×M6 102 mm; 16 Ω variant available. |
| Celestion CDX20-3000 | 50 mm | 8 Ω | 800 Hz, 12 dB/oct | 75 W AES / 150 W continuous | 107 dB | Ti; 75 mm VC; 4×M6 102 mm; 16 Ω variant available. |
| Celestion Axi2050 | 50 mm | 8 Ω | **none published** | 150 W AES / 300 W continuous | 108 dB | 300–20 kHz is a frequency range, not a minimum crossover; 125 mm VC; Ti; PWT power; compatible-horn sensitivity. |
| BMS 4590 | 50.8 mm | 8/16 Ω | 300 Hz published | MF 150 W AES above 400 Hz; HF 80 W AES; peaks 1000/450 W | 118 dB on 2242 horn | Coaxial/multiport; separate MF/HF diaphragms; internal XO 6300 Hz; MF 300–7000; HF 6000–22000; scalar coupling refused. |
| JBL 2451H/J | 38 mm per blueprint; verify PDF | 8 Ω H / 16 Ω J | verify from primary PDF | 100 W continuous program above 500 Hz; 150 W above 1 kHz | 111 dB on 2352 horn | 100 mm Ti radial-rib diaphragm; Coherent Wave plug; parse `2451_original.pdf` and record exit/XO; no silent 38 mm if PDF differs. |

**Actual vs nominal table for f11** (use actual diameter; c=343):

| Actual diameter | f11 |
|---:|---:|
| 25.0 mm | 8.04 kHz |
| 25.4 mm | 7.91 kHz |
| 35.5 mm | 5.66 kHz |
| 35.6 mm | 5.65 kHz |
| 35.8 mm | 5.61 kHz |
| 36.0 mm | 5.58 kHz |
| 38.0 mm | 5.29 kHz |
| 50.0 mm | 4.02 kHz |
| 50.8 mm | 3.96 kHz |

**Tests**

- Schema rejects unknown keys; preserves nulls.
- HF1440 actual 35.8, combined exit, no adaptation throat, 700 Hz condition, P12 incomplete, `as_compression_driver()` missing-list.
- HF200 actual 50.8, 24° conical adapter, separate lower-band power.
- HD1480T conflict recorded; no silent choice.
- Axi2050 min crossover null; frequency range not used as min XO.
- BMS 4590 coaxial refusal.
- JBL 2451 variant separation.
- 8/16 Ω no mixing.
- No coil diameter → Sd; no nominal inch → actual.
- Cache reuse cases.

**Acceptance**

- All 15 anchors verified and present.
- `provenance.csv` has source URL, retrieval date, variant, field, value, condition, evidence grade.
- No fabricated parameter; every missing field is null with reason.

**Dependencies:** none; C can run in parallel with A/B. D waits for C’s `InterfaceSpec` fields.

---

### WP3 — driver-coupled CPU pilot (Agent D)

**Goal:** Add complex coupling outputs and a matched Tier B comparison without changing existing magnitudes.

**Files**

- Modify `hornlab_search/driver/compression.py` (additive keys only).
- Create `hornlab_search/driver/coupling.py`.
- Create `tools/analysis/driver_coupling_report.py`.
- Create `tests/test_driver_coupling.py`.
- Add tests to `tests/test_driver_compression.py`.
- Create `docs/evidence/throat_loading_coupling_2026-11-27/coupling_pilot/**`.

**Additive `drive()` outputs**

Keep existing keys unchanged. Add:

```python
"throat_velocity_mps_complex": vt,                 # complex m/s RMS, engineering
"throat_volume_velocity_m3s": ut,                  # complex m^3/s RMS
"current_a_rms_complex": i,                        # complex A RMS
"diaphragm_velocity_mps_complex": v,               # complex m/s RMS
"p_axis_pa": p_axis_complex,                       # complex Pa per volt RMS at ref distance
"electrical_power_w": p_in,                        # real W
"apparent_power_va": abs(volts_rms * conj(i)),
"power_factor": p_in / apparent,
"coupling_assumptions": {...},
```

Complex pressure formula:

```python
H_v = accel_to_canonical(resp.p_h[:, resp.axis_index], f)  # Pa per 1 m/s
p_axis_complex = H_v * vt * (r / ref_distance_m)
```

Parity requirement: `20*log10(abs(p_axis_complex)/REF_P)` must equal existing `spl_onaxis_db` within float tolerance.

**Coupling API**

```python
@dataclass(frozen=True)
class CouplingAssumptions:
    cap_area_used_as_port_area: bool
    adapter_geometry: str | None
    phase_plug_model: str
    piston_model: bool
    modal_source: bool
    nonlinear_model: bool
    thermal_model: bool
    interface_match: str

@dataclass(frozen=True)
class CoupledResult:
    driver_id: str
    response_id: str
    interface_match: str
    same_voltage: dict
    same_target: dict
    filters: dict
    assumptions: CouplingAssumptions
    unresolved: tuple[str, ...]

def couple(driver: CompressionDriver, resp, interface: InterfaceSpec, source: SourcePortSpec,
           *, volts_rms=2.83, ref_distance_m=1.0) -> CoupledResult
def same_acoustic_target(result, target_spl_db, angle_deg=0.0, distance_m=1.0) -> dict
def filtered_transfer(result, crossover_hz, alignment="LR4") -> dict
def headroom_scenarios(result, targets_db=(95,105,110)) -> dict
```

**Behavior**

- Refuse scalar coupling for coaxial/multiport drivers.
- Refuse if interface diameter mismatch beyond explicit tolerance; area-equivalent match must be labeled `shape_verified=False`.
- Use complex LR2/LR4/LR8 via `meh.dsp.lr`; separate electrical and acoustic slopes.
- Same-voltage: complex current, input real power, Q, excursion, pressure at angles, acoustic power, efficiency, driver-side impedance.
- Same-target: required voltage/current/excursion/EQ boost at declared angle/distance; 95/105/110 dB are scenarios, not safe limits.
- Peak signal: apply declared crest factor (e.g. 12 dB) to RMS; never claim safe SPL without calibrated limits.
- Missing `xmax`, power, front/rear chamber, or calibrated two-port → explicit `unresolved`.

**Report**

- Candidates: bb_h control, h050, h065_th025; Gate A fold_warm, ext_throat, R-OSSE.
- Drivers: bracket scenarios for HF1440-class and HF200-class; verified registry drivers where P12-complete (likely none; record refusal).
- Outputs: `same_voltage.csv`, `same_target.csv`, `summary.json`, `REPORT.md`, heatmap `candidate x driver`.
- Label every bracket result `[inferred]`; no probability.

**Tests**

- Magnitude parity with existing `spl_onaxis_db`.
- 1 ms delay phase-once synthetic response.
- Conjugation/no double conjugation.
- Electrical/acoustic power conservation.
- Peak vs RMS factor.
- 8/16 Ω isolation.
- Coaxial refusal.
- Interface mismatch refusal.
- LR4 `lp + hp` all-pass unit magnitude.
- No safe-SPL claim when limits missing.

**Dependencies:** B (`SourcePortSpec`), C (`InterfaceSpec`). Do not edit `driver/compression.py` concurrently with any other lane.

---

### WP4 — research-only loading policy evaluator (Agent E)

**Goal:** Make legacy and new policies explicit, auditable and comparable without production wiring.

**Files**

- Create `hornlab_search/objective/loading_policy.py`.
- Create `tools/analysis/loading_policy_audit.py`.
- Create `tests/test_loading_policy.py`.
- Create `tests/test_tools_loading_policy_audit.py`.
- Create `docs/evidence/throat_loading_coupling_2026-11-27/policy_audit/**`.

**API**

```python
@dataclass(frozen=True)
class LoadingPolicySpec:
    policy_id: str
    name: str
    physical_intent: str
    provenance: dict
    crossover_hz: float
    evaluation_band_hz: tuple[float, float]
    source_validity_band_hz: tuple[float, float] | None
    onset_rule: Literal["first", "sustained", "none"]
    lfp_threshold: float | None
    onset_ratio: float | None
    r_floor: float | None
    r_floor_mode: Literal["absolute", "relative_control"]
    control_min_r: float | None
    upper_bound_policy: Literal["explicit", "driver_f11", "stored_f11", "band_hi"]
    upper_bound_hz: float | None
    sustained: dict
    uncertainty: dict
    driver_model_tier_required: str | None
    driver_model_tier_available: str | None
    output_protection_assumptions: dict
    legacy_profile: Literal["v7_load", "gate_audit", "bb_h_rule5", "research_bounded"]

@dataclass(frozen=True)
class GateOutcome:
    status: Literal["PASS", "FAIL", "UNRESOLVED", "NOT_APPLICABLE"]
    margin_lo: float | None
    margin_hi: float | None
    observed: float | None
    threshold: float | None
    unit: str
    binding_hz: float | None
    support: str
    coverage: dict
    data_quality: dict
    policy_id: str
    reasons: tuple[str, ...]

def evaluate_loading_policy(result: LoadingResult, policy: LoadingPolicySpec) -> GateOutcome
def aggregate_outcomes(outcomes: list[GateOutcome]) -> GateOutcome
def legacy_v7_policy(target, params) -> LoadingPolicySpec
def legacy_gate_audit_policy(f_x, band_hi, f11_hz, ...) -> LoadingPolicySpec
def legacy_bb_h_rule5_policy(control_min_r) -> LoadingPolicySpec
def research_bounded_policy(...) -> LoadingPolicySpec
```

**Legacy adapters**

- `legacy_v7_policy`: actual `loaded_re_z`, `lfp_re_z`, `lfp_crossover_ratio`, `loaded_hi_hz`; delegate LFP20 to `_first_crossing_hz`; delegate raw penalty to `_load_v7`; assert equality on stored rows.
- `legacy_gate_audit_policy`: separate `_gate_crossing` matching `gate_audit.crossing_freq` (all-finite requirement, resolved-low note); `band_hi = min(8000, brief band_hi)`; explicit `loaded_hi` precedence; test by loading `gate_audit.py` via `importlib.util.spec_from_file_location` (do not add `tools/__init__.py`).
- `legacy_bb_h_rule5_policy`: `window_lo=880`, no upper cap, relative floor `control_min_r - 0.1`; margin `floor - minR`.
- Do not merge these into one “canonical” gate; keep verbatim legacy semantics.

**Margin semantics**

- Positive margin = violation.
- `margin_lo = g - uncertainty`, `margin_hi = g + uncertainty`; if no uncertainty, equal.
- PASS only if `margin_hi <= 0` and all required data/validity/coverage conditions hold.
- FAIL if `margin_lo > 0`.
- Otherwise UNRESOLVED.
- Missing driver tier/full-band validity → UNRESOLVED for driver-coupled claims; horn-only Re z may still pass with label.

**Audit tool**

- Legacy exact.
- R floors 0.3/0.4/0.5/0.6/0.7.
- Onset ratios 1/1.25/1.4/1.6/2.
- First vs sustained.
- Weighted integrated vs worst-band.
- Matching proxy only where valid.
- Report survival counts, J term contributions, rank stability, Pareto sets (loading vs non-load directivity vs size), driver scenario robustness, false rejects/passes vs independent validation (none available → `[unresolved]`).
- Use common band for cross-diameter comparisons; report each source model’s validity coverage; do not reward a shorter window.

**Tests**

- Exact parity with `_load_v7` on h065/h065_th025/control.
- Exact parity with `gate_audit.gate_loading` on stored rows.
- bb_h rule 5 fail margin ≈0.0270357.
- Boundary, small miss, severe miss.
- Uncertainty straddle → UNRESOLVED.
- Missing data → UNRESOLVED, not PASS.
- Explicit exclusion → NOT_APPLICABLE.
- Aggregate fail + unknown → FAIL.
- Lower f11 is not a better common-band result.
- Policy hash deterministic; nondefault thresholds honored.
- Null+reason serialization.

**Dependencies:** B. No edits to `scalar_v7.py` or `gate_audit.py`.

---

### WP5 + WP6 R0 — verification proposal and retrospective reflection (Agent F)

**Files**

- Create `hornlab_search/metrics/reflection.py`.
- Create `tools/analysis/reflection_retrospective.py`.
- Create `tests/test_metrics_reflection.py`.
- Create `docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0/**`.
- Create `docs/evidence/throat_loading_coupling_2026-11-27/VERIFICATION_PROPOSAL.md`.
- Create `docs/evidence/throat_loading_coupling_2026-11-27/DEFERRED_LANES.md`.

**R0 API**

```python
def plane_wave_mismatch(z) -> np.ndarray
def accepted_power_proxy(z) -> np.ndarray
def spherical_wave_impedance(kr) -> np.ndarray
def port_reflection(p_total, q_total, area_m2, rho, c) -> np.ndarray
def translate_reflection_phase(gamma, freqs_hz, distance_m, c, *, plane_mode_verified: bool) -> np.ndarray
def reflection_result(resp, source: SourcePortSpec, spec) -> dict
```

**R0 behavior**

- Output R/X, mismatch proxy, accepted-power proxy, velocity/power spectra, ripple candidates, coverage flags.
- Label `proxy_only=True`, `port_mode_verified=False`, `sparse_grid=True`, `impulse_available=False`.
- No IFFT, no group delay, no causal localization, no “first bounce”.
- Do not claim measured reflectance or physical reflection.

**Verification proposal content**

- Archived cases: Gate A reference trio (fold_warm, ext_throat, R-OSSE), FAV-001 variants, bb_h sweep, matched families.
- Choose candidates spanning gate margins before inspecting new metric rankings.
- Dense LF: 1/24 octave 450–1800 Hz (49 points); extend below 450 to 250 if LFP bracket missing.
- Linear LF pilot: 91 bins, 250–2500 Hz at 25 Hz.
- Broadband: 471 bins, 250–12000 Hz at 25 Hz, selected cases only.
- Fixed mesh for frequency tests; exact frequencies for mesh tests; same medium/source/frame for backend checks.
- Diagnostic targets: R difference ≤0.02 near threshold; LFP bracket ≤1/24 octave with stable onset; ≤0.25 dB velocity-power change near XO; ≤5% energy balance only where adequately radiating. Tighten from actual convergence, never silently.
- Solve-count proposal (not authorization): 3 designs × 49 LF = 147 frequency cases; 2-design 91-bin pilot = 182; selected 471-bin = 471–942. Benchmark actual throughput before queue.
- Exit geometry study: 4 matched 1/1.4/1.5/2-inch geometries, same envelope/mouth/depth/mount where possible, explicit entrance change, C1/C2 transitions, actual diameter; prioritize 1.4/2 for 700 Hz; CPU reduced-order only for proposal; BEM verification later; print/measure winner + runner-up.
- Measurement: impedance tube at actual reference plane, Schurer comparison, Makarski two-port, ISO 10534-2 as method reference, IEC 60268-21/22 and AES75 guidance. No compliance claim.
- Stop conditions: owner authorization, one GPU solve at a time, no active-job interruption, no large campaign until WP0–WP2 validated.

**Tests**

- Straight duct, reactive termination, outgoing sphere at kr=0.5.
- Port reflection formula and denominator floor.
- Phase translation magnitude unchanged; flaring port refused without `plane_mode_verified`.
- No extrapolation; missing data unresolved.
- No impulse claim in R0 output.

**Dependencies:** B. Do not implement R1/R2.

---

## 6. Deferred lanes

Write these in `DEFERRED_LANES.md`; do not implement.

| Lane | Prerequisite | What is deferred |
|---|---|---|
| WP5 solves | Owner compute authorization, WP0–WP2 validated | Dense LF, mesh/backend convergence, exit geometry BEM, measurement pilot |
| WP6 R1 | Owner solve authorization, WP5 LF grid | 91-bin linear LF, resonance Q/delay |
| WP6 R2 | R1 pass, budget/mesh assessment | 471-bin broadband transient, impulse/ETC/CSD, return-time claims |
| WP7 | WP1 basis/medium, WP2 interface, WP3 complex coupling, calibrated system data | Installed horn, coherent crossover, ER/SPDI, CTA-2034-style metrics |
| WP8 | WP7 calibrated transfer | First-order room image paths, boundary feedback, GUI room tab |
| Optimization | Held-out physical discrimination, fixed-budget comparison, owner decision | New score/gate/CMA/BO constraints |

Reference local files for WP7/WP8 reconnaissance:
- `docs/handoffs/HANDOFF_SYSTEM_CLOSEOUT_2026-11-21.md`
- `docs/research/TIME_DOMAIN_RINGING.md`
- `docs/research/favorites_2026-11-20/ROOM_TARGETS.md`
- `system/contracts.py`, `system/combine.py`, `metrics/spinorama.py`, `solve/traces.py`.

---

## 7. Parallel execution plan

### Lanes and ownership

| Lane | Agent | Owns | Can start | Blocks |
|---|---|---|---|---|
| A | WP0 | `tools/analysis/throat_loading_case.py`, `.../bb_h_case/**`, its test | immediately | none |
| B | WP1 | `metrics/evidence.py`, `metrics/loading.py`, their tests | immediately | D, E, F |
| C | WP2 | `drivers/catalog/**`, `driver/catalog.py`, its test, driver evidence | immediately | D |
| D | WP3 | `driver/coupling.py`, additive `driver/compression.py`, report, tests | after B/C | none |
| E | WP4 | `objective/loading_policy.py`, policy tool, tests | after B | none |
| F | WP6 R0 | `metrics/reflection.py`, reflection tool, tests, proposal | after B | none |
| G | Integration | `docs/evidence/.../README.md`, `VERIFICATION_PROPOSAL.md`, `DEFERRED_LANES.md`, `QUESTIONS_FOR_SENIOR.md`, docs links | after A–F | none |
| P | Parent | `docs/CONTINUITY.md`, `docs/ISSUES.md`, `docs/INDEX.md`, `docs/CODE_MAP.md`, `docs/TOOLS.md`, `docs/evidence/CATALOG.md`, git | always | final commits |

**Concurrency cap:** 3 writers. No two agents edit the same file. Parent is the only git mutator.

### Integration order

1. A + B + C in parallel.
2. D + E + F in parallel after B/C interface fields are published.
3. G writes cross-evidence.
4. Parent runs full checks, commits, pushes.

### Interface freeze points

- Agent B must land dataclass/function signatures first (stubs with `NotImplementedError` allowed), then implementation.
- Agent C must land `InterfaceSpec` and `load_catalog()`/`as_compression_driver()` signatures before D starts.
- Agent D must not change `SourcePortSpec` or `InterfaceSpec`; if it needs a new field, request it from B/C and wait.
- Agent E/F consume `LoadingResult` exactly; no private reimplementation.

---

## 8. Commit, test and push protocol

### Commit sequence

Each commit updates `docs/CONTINUITY.md` and `docs/ISSUES.md`.

1. `feat(analysis): reproduce bb_h loading case and exact historical verdict` — WP0.
2. `feat(metrics): additive loading and source-port contract with quality checks` — WP1.
3. `feat(driver): verified compression-driver catalog and interface matching` — WP2.
4. `feat(driver): complex coupling pilot and matched comparison` — WP3.
5. `feat(objective): research-only loading policy evaluator and offline audit` — WP4.
6. `feat(analysis): retrospective reflection diagnostics and bounded verification proposal` — WP5/6 R0.

Do not push until all tests in the executed scope pass. If a later commit fails, fix with a new commit; do not amend a pushed commit.

### Commands

```powershell
git status --porcelain=v1
git log --oneline -5

$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe -m compileall -q hornlab_search tools tests

.venv\Scripts\python.exe -m pytest tests/test_metrics_evidence.py tests/test_metrics_loading.py tests/test_driver_catalog.py tests/test_driver_coupling.py tests/test_driver_compression.py tests/test_loading_policy.py tests/test_tools_loading_policy_audit.py tests/test_metrics_reflection.py tests/test_tools_throat_loading_case.py -q -p no:cacheprovider

.venv\Scripts\python.exe -m pytest -m "not slow and not gpu and not crosscheck" -n 6 --dist loadscope -p no:cacheprovider
```

If the full suite has pre-existing failures, compare to the known baseline in `docs/CONTINUITY.md`/`ISSUES.md` and report exact failures. Do not weaken tests.

### Evidence generation commands

```powershell
.venv\Scripts\python.exe tools/analysis/throat_loading_case.py --out docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case
.venv\Scripts\python.exe tools/analysis/loading_policy_audit.py --out docs/evidence/throat_loading_coupling_2026-11-27/policy_audit ...
.venv\Scripts\python.exe tools/analysis/driver_coupling_report.py --out docs/evidence/throat_loading_coupling_2026-11-27/coupling_pilot ...
.venv\Scripts\python.exe tools/analysis/reflection_retrospective.py --out docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0 ...
```

Every evidence README must state:
- exact inputs/run dirs/design hashes;
- exact command;
- actual terminal output or tool summary;
- evidence labels `[published]`, `[repo reported]`, `[replayed]`, `[inferred]`, `[unresolved]`;
- what was not done (no new solves, no calibration).

---

## 9. Acceptance checklist

### WP0

- [ ] Exact J replay for h065, h065_th025, control.
- [ ] Study rule 5 reproduced with `f>=880`, no upper cap.
- [ ] h065 fail margin ≈0.0270357 at 896.28 Hz.
- [ ] Exact-900 interpolation flagged, not claimed as measured.
- [ ] v11 objective and `gate_audit` results shown separately.
- [ ] Dense-grid significance marked `[unresolved]`.
- [ ] No solver calls; no historical files written.

### WP1

- [ ] `LoadingResult` built from stored h065 response.
- [ ] Strict grid validation; no extrapolation; no NaN bridging.
- [ ] Bounded onset semantics implemented.
- [ ] Integrated deficit and quantiles implemented.
- [ ] Power basis peak/RMS explicit; area/projected area separate.
- [ ] Passive multiport check.
- [ ] Balloon quadrature validated or unsupported.
- [ ] Evidence IDs deterministic; null+reason JSON.
- [ ] All analytic tests pass.

### WP2

- [ ] All 15 anchors verified from primary sources.
- [ ] Actual vs nominal exit diameters recorded.
- [ ] 8/16 Ω variants separate.
- [ ] Coaxial/multiport refused by scalar coupling.
- [ ] HD1480T conflict recorded.
- [ ] Axi2050 frequency range not used as min XO.
- [ ] JBL PDF parsed; no silent 38 mm if unsupported.
- [ ] No fabricated parameters.
- [ ] Cache/interface rules tested.

### WP3

- [ ] Existing `drive()` magnitudes unchanged.
- [ ] Complex pressure parity with `spl_onaxis_db`.
- [ ] 1 ms delay phase-once test.
- [ ] Power conservation test.
- [ ] Same-voltage and same-target tables.
- [ ] LR2/LR4/LR8 complex filters.
- [ ] Missing limits → unresolved, no safe-SPL claim.
- [ ] Coaxial/interface mismatch refusal.

### WP4

- [ ] Exact legacy `_load_v7` parity.
- [ ] Exact `gate_audit.gate_loading` parity on stored rows.
- [ ] bb_h rule 5 profile fails h065.
- [ ] Margin interval semantics; PASS/FAIL/UNRESOLVED/NOT_APPLICABLE.
- [ ] Missing data never becomes PASS.
- [ ] Lower f11 not counted as better common-band result.
- [ ] No production wiring.

### WP5/6 R0

- [ ] R0 only; no impulse/localization claim.
- [ ] Straight duct, sphere, reactive termination tests.
- [ ] Port reflection requires verified plane mode.
- [ ] Phase translation magnitude test.
- [ ] Bounded verification proposal includes grids, counts, targets and owner gates.
- [ ] Deferred lanes documented; no R1/R2/WP7/WP8 implementation.

### Integration

- [ ] Only intended files staged.
- [ ] Unrelated research-M1 files untouched.
- [ ] `screen_12k_.../experiment/` and root `scratch_*` untouched/untracked.
- [ ] `CONTINUITY.md` and `ISSUES.md` updated in every commit.
- [ ] `INDEX.md`, `CODE_MAP.md`, `TOOLS.md`, `evidence/CATALOG.md` updated.
- [ ] No GPU job, no `gpu-clean`, stale lock untouched.
- [ ] Real command output pasted in handoff.

---

## 10. Open owner/senior decisions

Record in `QUESTIONS_FOR_SENIOR.md`; do not resolve silently.

1. Whether the bb_h study rule should remain `f>=880`/no cap or be revised. Requires WP5 dense LF data.
2. Whether `UNRESOLVED` may ever become a production gate state (currently a semantic change to `gate_audit`).
3. Approval of additive `drive()` complex-output keys (owner-visible diff; no magnitude regression).
4. Catalog completeness bar for `as_compression_driver()` and bracket-scenario labeling.
5. Whether a surface-cap impedance may be used as a planar-port approximation; currently Tier B only, never calibrated.
6. Authorization for WP5 solves, WP6 R1/R2, WP7/WP8 and any optimizer integration.

---

## 11. Source ledger

### Academic/technical references

Use the v2 §15–16 ledger as the authoritative full list. Key references:

1. Bängtsson, Noreland, Berggren (2003), horn shape optimization — `https://www.sciencedirect.com/science/article/abs/pii/S0045782502006564`
2. Noreland thesis — `https://www.logosfoundation.org/instrum_gwr/hunt/datasheets/Noreland_2003.pdf`
3. Noreland et al. (2010), experimental horn — `https://webapps.cs.umu.se/uminf/index.cgi?number=1&year=2010`
4. Udawalpola/Wadbro/Berggren, variable mouth — `https://doi.org/10.1002/nme.2982`
5. Multimodal horn optimization (2020) — `https://pubmed.ncbi.nlm.nih.gov/32359259/`
6. Directivity/radiation efficiency (2021) — `https://pubmed.ncbi.nlm.nih.gov/33765791/`
7. Multimodal rectangular horn (2023) — `https://www.sciencedirect.com/science/article/pii/S0003682X23004176`
8. Gu/You/Shen (2025) — `https://pubmed.ncbi.nlm.nih.gov/40928147/`
9. Rectangular horns finite enclosures (2026) — `https://aes.org/publications/elibrary/elibrary-page/?id=23139`
10. Isogeometric horn optimization (2020) — `https://www.sciencedirect.com/science/article/abs/pii/S0167839620300686`
11. Behler & Makarski (2003), two-port — `https://aes.org/publications/elibrary/elibrary-page/?id=12202`
12. Behler & Makarski (2004), velocity distribution — `https://aes.org/publications/elibrary/elibrary-page/?id=12743`
13. Makarski (2004), higher-order modes — `https://aes.org/publications/elibrary/elibrary-page/?id=12845`
14. Makarski thesis — `https://publications.rwth-aachen.de/record/61507/files/Makarski_Michael.pdf`
15. Schurer et al., impedance methods — `https://aes.org/publications/elibrary/elibrary-page/?id=12119`
16. Matrix analysis of horn impedance (2019) — `https://aes.org/publications/elibrary/elibrary-page/?id=20574`
17. Dodd & Oclee-Brown, concentric annular plugs — `https://aes.org/publications/elibrary/elibrary-page/?id=14316`
18. Dodd & Oclee-Brown, radial plugs — `https://aes.org/publications/elibrary/elibrary-page/?id=14684`
19. Oclee-Brown thesis — `https://eprints.soton.ac.uk/348798/`
20. Oclee-Brown, narrow channels — `https://aes.org/publications/elibrary/elibrary-page/?id=17488`
21. Frequency-dependent area identification — `https://aes.org/publications/elibrary/elibrary-page/?id=17487`
22. Nonlinear distortion comparison — `https://aes.org/publications/elibrary/elibrary-page/?id=12849`
23. Nonlinearity in horn drivers (2002) — `https://aes.org/publications/elibrary/elibrary-page/?id=11243`
24. Reflectance validation using horns (2015) — `https://pmc.ncbi.nlm.nih.gov/articles/PMC4617734/`
25. Kolbrek, horn theory — `https://pearl-hifi.com/06_Lit_Archive/14_Books_Tech_Papers/Kolbrek_Bjorn/Intro_Horn_Theory.pdf`
26. ATH Opus 12 LFP20 — `https://at-horns.eu/opus12.html`
27. COMSOL circular duct cut-on — `https://doc.comsol.com/6.4/doc/com.comsol.help.aco/aco_ug_pipe.12.18.html`
28. IEC 60268-21 — `https://webstore.iec.ch/en/publication/28687`; IEC 60268-22 — `https://webstore.iec.ch/en/publication/60560`; AES75 — `https://aes.org/standards/aes75/`; ISO 10534-2:2023 — `https://www.iso.org/standard/81294.html`
29. BoTorch constraints — `https://botorch.org/docs/v0.17.1/constraints`
30. Rasetshwane et al. 2012 — `https://pmc.ncbi.nlm.nih.gov/articles/PMC3316681/`
31. Kolbrek/Svensson 2015 — `https://dael.euracoustics.org/landing_pages/aaua/52078.html`
32. Allen/Berkley 1979 — `https://doi.org/10.1121/1.382599`
33. Spherical-harmonic image-source 2018 — `https://pubmed.ncbi.nlm.nih.gov/30424652/`
34. Room modeling review 2015 — `https://doi.org/10.1121/1.4926438`
35. CTA-2034-B — `https://www.cta.tech/standards/ansicta-2034-b/`
36. Klippel NFS docs — `https://docs.klippel.de/db-lab/latest/directivity-roomcorrection/nfs/nfs.html`

### Manufacturer primary references

| Driver | URL |
|---|---|
| FaitalPRO HF1440 | `https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020185` |
| FaitalPRO HF108 | `https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502010170` |
| FaitalPRO HF146-16 | `https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020174` |
| FaitalPRO HF200 | `https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502030150` |
| FaitalPRO HMF200 | `https://faitalpro.com/en/products/HF_Drivers/product_details/?id=502030090` |
| B&C DE250 | `https://www.bcspeakers.com/en/products/hf-driver/1/8/DE250` |
| B&C DE1090TN-16 | `https://www.bcspeakers.com/en/products/hf-driver/1.4/16/DE1090TN` |
| B&C DE1085TN | `https://www.bcspeakers.com/en/products/hf-driver/2/8/DE1085TN` |
| 18 Sound ND1460A-16 | `https://www.eighteensound.com/en/products/hf-driver/1-4/16/nd1460a%2016ohm` |
| 18 Sound HD1480T | `https://www.eighteensound.com/en/products/hf-driver/1-4/8/HD1480T` |
| Celestion CDX1-1412 | `https://celestion.com/product/cdx1-1412/` |
| Celestion CDX14-3050 | `https://celestion.com/product/cdx14-3050/` |
| Celestion CDX20-3000 | `https://celestion.com/product/cdx20-3000/` |
| Celestion Axi2050 | `https://celestion.com/product/axi2050/` |
| BMS 4590 | `https://bmsspeakers.com/product/2-coaxial-compression-driver/` |
| JBL 2451H/J | `https://jblpro.com/en-US/products/2451h-j`; PDF `https://adn.harmanpro.com/product_documents/documents/7604_1574030805/2451_original.pdf` |

### Repo evidence anchors

- `docs/evidence/cd_backbone_2026-11-25/` — bb_h experiment.
- `scratch/fable_architecture/xo_loading_gateA_2026-11-19/REPORT.md` — Gate A withdrawal.
- `docs/research/favorites_2026-11-20/THROAT_LOADING_LEVERS.md` — FAV-001 screening.
- `docs/evidence/cd_variants_2026-11-25/` — non-CD CD-hybrid negative result.
- `docs/knowledge/typologies/cd_backbone.md` — family card.
- `docs/knowledge/SCORING_REFERENCE.md` — score identities.
- `docs/handoffs/HANDOFF_SYSTEM_CLOSEOUT_2026-11-21.md` — system closeout.
- `docs/research/TIME_DOMAIN_RINGING.md` — transient proposal.
- `docs/research/favorites_2026-11-20/ROOM_TARGETS.md` — room example.

---

## 12. Subagent handoff template

Every subagent must return:

```text
Task: WP<N> <name>
Status: complete | blocked | partial
Files changed: <exact paths>
Commands run: <exact commands>
Terminal output: <pasted bytes, not summary>
Tests: <passed/failed counts, exact failing names>
Evidence generated: <paths>
Legacy parity: <exact J/gate values if applicable>
Unresolved items: <exact questions/unknowns>
Did not touch: <confirmation of unowned files>
```

**Block immediately and report if:**

- Legacy J or gate parity fails.
- A required source field is unpublished and another agent is about to invent it.
- A file conflict arises.
- A test needs weakening.
- An implementation would require a solver/GPU run.
- A production score/gate change is proposed.

**Parent integrator only:**

- edits `CONTINUITY.md`/`ISSUES.md`;
- stages explicit paths;
- runs `git diff --check`;
- commits/pushes;
- verifies no unrelated files staged;
- posts final checkpoint with actual command output.
