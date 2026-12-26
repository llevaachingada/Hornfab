# Interface freeze — horn + woofer next-day sprint, 2026-11-30

> **Finished, kept as history.** Status checked 2026-12-26: [register](README.md).

Parent-owned. Frozen before parallel implementation. Source handoff:
`docs/handoffs/HORN_WOOFER_NEXT_DAY_2026-11-30.md`. This file records the interface agreement
only; it grants no solve authorization and changes no frozen contract.

Baseline inspected at dispatch (parent, 2026-11-30):

- branch `hornfab-all-2026-11-18`, HEAD `02999343`, 200 dirty entries from prior/other work.
- one `.claude/worktrees/hungry-sinoussisi-4bc609` worktree exists (provenance; not used).
- live compute: `hornlab-search ath_benchmark stageB_screen` holds `runs/.gpu.lock` (pid 46212,
  started 2026-11-30T22:52:31) and a CPU cohort job is running. **Not touched.**
- baseline offline tests over the 15 target files: **236 passed, 8 skipped, 0 failed**
  (skips = real-BL gated + one stale `hornlab-woofer-system-wt` mesh path).
- real solved two-channel cases available without new compute:
  `system_runs/system/hf_overhang_2026-11-22/` — 4 cases at 21 frequencies 400–2500 Hz,
  excitations `vented/voltage` + `excitation:horn`, 5 probes at 2 m, plus one 3-frequency smoke.
  `system_runs/system/hf_c4_mesh_2026-11-22/` — three recorded mesh levels.

## Rules that apply to all three lanes

- Canonical checkout only. No worktree, no branch switch, no git mutation, no `git add`.
- No GPU, no BEM/solver invocation, no mesh generation. Offline unit tests only.
- BLAS thread caps 1; `.venv\Scripts\python.exe`; no installs.
- Edit only files in your own lane list. A file owned by another lane or already dirty from other
  work: append the exact requested change to `NOTES_FOR_SENIOR.md`, do not edit.
- Existing dirty and out of scope for everyone: `system/horn_assets.py`,
  `system/horn_full_domain.py`, `tools/system/audit_saved_horns.py`, their tests,
  `system/reference.py`, `system/dsp.py`, `gui/server.py`, `gui/static/app.js`.
- Never loosen a tolerance, skip a test, or widen an assertion. Never claim measured performance.
- Deliver a bounded ledger: PASS/FAIL/BLOCKED per item, exact command + tail output, changed
  files, contract notes, limitations.

## A — calibrated response adapter (`system` layer, CPU only)

New module `hornlab_search/system/calibration.py`, owned by A. Additive; no second system schema.

```python
CALIBRATION_DOMAIN = "system.calibration_v1"

@dataclass(frozen=True)
class CalibrationRecord:
    kind: str                                 # "driver_informed" | "user_complex"
    channels: Mapping[str, Mapping[str, Any]] # excitation -> {input_unit, output_unit,
                                              #   freq_hz: [...], transfer_re: [...], transfer_im: [...],
                                              #   (optional) delay_ms, gain_db}
    frequencies_hz: tuple[float, ...]
    reference_v_rms: float
    polarity: int                             # +1 / -1
    time_convention: str                      # must equal contracts.TIME_CONVENTION
    validity_band_hz: tuple[float, float]
    quality: str                              # "DRIVER_INFORMED" | "APPROXIMATION" | "MEASURED"
    provenance: Mapping[str, Any]             # source method, driver id, impedance provenance
    identities: Mapping[str, str]             # case_id, project_id, solve_id,
                                              #   source_geometry_hash, domain_id
    assumptions: Mapping[str, Any]            # delay/gain/baffle non-ideality, declared
    interpolation: str = "exact"              # "exact" | "bounded_linear_complex"
    def to_dict(self) -> dict; @classmethod from_dict(cls, data) -> "CalibrationRecord"

def calibration_id(record: CalibrationRecord) -> str          # domain_sha16(CALIBRATION_DOMAIN, ...)
def validate_calibration(response, record, *, expected_identities=None) -> None
def apply_calibration(response, record, *, target_per_input="V_rms") -> SystemResponse
def driver_informed_record(*, drive_result, frequencies_hz, driver_id, response,
                           validity_band_hz, provenance, identities) -> CalibrationRecord
```

Semantics (frozen):

- `apply_calibration` returns a NEW `SystemResponse`: `p_by_excitation[n] = p_stored[n] * T_n`,
  `excitation_bases[n]` replaced by a basis in `target_per_input` carrying the SAME
  `distance_m`, `origin_xyz_m`, `angular_frame`, `source_geometry_hash` as the stored field, with
  the original `per_input` preserved in `physics_provenance["calibration"]["input_basis"]`.
- `physics_provenance["calibration"]` must carry `calibration_id`, `quality`, `validity_band_hz`,
  `reference_v_rms`, `polarity`, `time_convention`, `assumptions`, `identities`.
- Original response object and its arrays are untouched (assert byte identity in tests).
- Refuse with the existing exception types only: `DataQualityError`, `IncompatibleBasis`,
  `PhaseUnavailable`. Refusal classes: missing channel, nonfinite/zero transfer, phase-less data,
  mismatched frequency grid (unless `bounded_linear_complex` and every target inside the band),
  extrapolation outside `validity_band_hz`, mismatched identity/source-geometry/domain, non-unit
  or non-finite `reference_v_rms`, wrong `time_convention`.
- `driver_informed_record` converts ONCE using `driver.compression.drive`: horn field is
  Pa per `normal_velocity_mps`; multiply by `throat_velocity_mps_complex / volts_rms` to reach
  Pa/V_rms. It must check complex-velocity parity and record any docstring-vs-code discrepancy in
  its ledger instead of editing `driver/compression.py`.
- `SourceBasis.compatible_for_sum_with` must compare VALUES: equal `distance_m`, equal
  `origin_xyz_m` (abs tol 1e-9 m), equal `source_geometry_hash`, not merely their presence.
  If an existing test asserts the old lax behaviour, do not weaken it: mark it BLOCKED with the
  exact file:line and continue.

## B — validated stage plan (staging / GUI placement, CPU prep)

New module `hornlab_search/system/stage_plan.py`, owned by B.

```python
STAGE_PLAN_DOMAIN = "system.stage_plan_v1"

@dataclass(frozen=True)
class StagePlanV1:
    candidate_id: str; asset_id: str
    horn_physical_solve_id: str; horn_mesh_sha256: str; horn_design_hash: str
    horn_mesh_path: str; source_group: str
    full_domain_mesh_path: str | None; full_domain_group: str | None
    cabinet: Mapping[str, float]        # external_width_mm, external_height_mm, external_depth_mm,
                                        # wall_mm, net_volume_l, port_length_mm, port_area_m2
    cabinet_overrides: Mapping[str, float]
    pose: Mapping[str, Any]             # AssemblyPose.to_dict() verbatim
    pose_geometry_id: str
    driver: Mapping[str, Any]           # driver_yaml, model_fidelity, sd_cm2, frame_od_mm,
                                        # area_equivalent: bool, throat_driver
    bl_validation: Mapping[str, Any]    # case-level validate result / clearance status
    case_dir: str; spec_id: str
    def to_dict(self); @classmethod from_dict(cls, data); def plan_id(self) -> str
    def write(self, path); @classmethod load(cls, path)
```

- `plan_id` = `domain_sha16(STAGE_PLAN_DOMAIN, self.to_dict() minus kind)`; deterministic.
- `pose` is copied from `AssemblyPose.to_dict()`; `pose_geometry_id` must equal
  `pose["geometry_id"]`, else refusal.
- `gui/data_hw_stage.stage_argv` accepts a `pose` (mapping or store-relative path) and/or explicit
  `dx_mm`/`dy_mm`/`dz_mm`. Because the GUI `stage` verb is `reference prepare`
  (`tools/system/gui_system_job.py:73`), the resolved pose must be forwarded as `--pose <path>`,
  which `reference prepare` records verbatim in the case manifest; emit `--translation-mm x y z`
  only when no pose artifact exists. A pose plus a conflicting translation is REFUSED. Legacy
  `translation_z_mm` still works (x=y=0, reported as legacy) and must not override a pose.
  Pose files must resolve inside the store root: no traversal, no arbitrary mesh path.
- Preview and staged argv must be the same validation path (single function).

## C — pairing funnel, metrics, CPU DSP, crossover comparison

No new schema. Reuse `funnel`, `portfolio`, `score`, `balloon_metrics`, `dsp.filter_bank`,
`combine.combine` / `combine.recombine_with_dsp`. One new module
`hornlab_search/system/crossover_study.py` owned by C is the only permitted addition:

```python
@dataclass(frozen=True)
class CrossoverStudyV1:
    candidate_id: str; plan_id: str; calibration_id: str
    frequencies_hz: np.ndarray; observation_labels: tuple[str, ...]
    points: tuple[CrossoverPointV1, ...]          # per (fc, order, polarity, gain, delay)
    ranking: Mapping[str, Any]                    # metrics + Pareto, validity-flagged
    validity: Mapping[str, Any]                   # band, angular window, calibration quality
def run_crossover_study(response_calibrated, plan, *, crossovers_hz=(700,800,900,1000,1200),
                         levels=(...), top_k=...) -> CrossoverStudyV1
def study_to_report_markdown(study) -> str
```

- Candidate scoring is CPU-only, never starts a solver, and never mutates a case/physics hash:
  `system_analysis_id` covers DSP; DSP edits must not change the case or physical solve id.
- `gui/data_hw_dsp.hw_dsp_preview` unlocks the physical-sum preview only for a validated
  `CalibrationRecord` from A; otherwise returns the existing honest disabled state with the
  reason. No nominal-sum fallback may reach a physical result or a ranking.
- Report must distinguish `SCREEN` / installed proxy / driver-informed / measured, and must not
  present a nominal per-input sum as SPL.

## Integration order

A → B → C. C develops against frozen synthetic fixtures until A's adapter and B's plan land, then
switches to the real case replay. Parent owns: `system/reference.py` nominal-fallback
reconciliation, shared CLI, docs/registry updates, final test batch, git state.
