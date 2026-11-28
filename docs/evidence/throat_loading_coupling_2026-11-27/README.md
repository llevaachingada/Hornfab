# Throat loading and driver coupling — acoustic-integrity release (2026-11-27)

Scope: **A/B/C + WP6 R0 only**. CPU-only, read-only over stored `response.npz` / `metrics.json`
files. No solve, mesher, GPU job, calibration or production score/gate change occurred. Historical
J values, score identities, gate verdicts and stored evidence are unchanged.

Controlling execution document: [docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md](../../plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md).
Deferred lanes: [DEFERRED_LANES.md](DEFERRED_LANES.md). Owner/senior decisions:
[QUESTIONS_FOR_SENIOR.md](QUESTIONS_FOR_SENIOR.md). Verification proposal:
[VERIFICATION_PROPOSAL.md](VERIFICATION_PROPOSAL.md).

## What this release establishes

### WP0 — bb_h case report

The frozen 16-row bb_h sweep replays exactly, including h065 J `4.6755183089792665`, h065_th025
`4.678685677764932` and the control `8.120908895342117` with the matched brief reconstructed from
the h065 config. The study rule named “from 900 Hz” actually filters at **`f >= 880`, no upper cap**
(`docs/evidence/cd_backbone_2026-11-25/analyze.py:129`). h065 fails that rule by
**+0.027035688841732464** at **896.28 Hz**, against the control-relative floor
`0.8908789007709835`. The v11 `load` term is 0.0 and `gate_audit.gate_loading` passes because both
windows start at 900 Hz and exclude the 896.28 Hz sample. The 900 Hz value is log-frequency
interpolated (`R = 0.8743265431342389`, support `interpolated`), not measured. `h065_ri022` has a
lower J (`4.348819331702018`) but also fails the study rule; a J-only ranking is therefore not a
loading winner. Dense-LF physical significance remains `[unresolved]`.

Evidence: [bb_h_case/README.md](bb_h_case/README.md), `candidates.csv`, `case.json`, `manifest.json`,
`z_rx.png`.

### WP1 — additive loading and source-port contract

`hornlab_search/metrics/evidence.py` provides deterministic IDs and atomic JSON sidecars;
`hornlab_search/metrics/loading.py` provides `SourcePortSpec`, `LoadingMeasurementSpec`,
`LoadingResult`, strict grid validation, NaN-safe crossings, bounded sustained onset, ln-frequency
deficits and quantiles, explicit peak/RMS power, generalized power, passive-multiport checks,
validated balloon quadrature, energy closure and passivity without clipping. The module imports no
solver or objective code. Building a `LoadingResult` from the h065 response reproduces the v11 window
minimum `0.9948894300149006` and LFP20 `540.2390163088302` Hz.

### WP2 — verified driver and exit registry

`drivers/catalog/` covers every one of the **16 model rows** in the plan annex; JBL 2451H/J and BMS
4590 are split into separate 8 Ω / 16 Ω identities, giving **18 YAML entries**. The plan text says
“15 anchors”; the count discrepancy is recorded, not forced. All 18 are P12-incomplete (no anchor
publishes `sd_cm2`), so `as_compression_driver()` refuses them with an explicit missing list; BMS is
refused as coaxial/multiport. HD1480T’s 0.8 kHz table value and 1.2 kHz description are both
recorded; Axi2050 has no minimum crossover; JBL 2451 exit 38 mm and the 8/16 Ω split were read from
the primary PDF. `provenance.csv` has 315 rows with source URL, retrieval date, condition and grade.

Evidence: [driver_catalog/README.md](driver_catalog/README.md), `provenance.csv`,
[drivers/catalog/INDEX.md](../../../drivers/catalog/INDEX.md).

### WP3 — driver-coupled CPU pilot

`drive()` gains additive complex keys (`p_axis_pa`, complex throat/diaphragm velocity, current,
volume velocity) and power keys, with existing magnitude keys unchanged. `driver/coupling.py` adds
complex same-voltage / same-target comparisons, complex LR2/LR4/LR8 filters and explicit
unresolved/refusal records. Over six stored candidates, complex pressure parity with
`spl_onaxis_db` is **2.84e-14 dB** maximum and the power-conservation residual is **6.35e-16 W**
maximum. The HF200-class bracket is refused against 1.4-inch sources (interface mismatch); all 18
registry drivers are refused (P12 incomplete or coaxial). Every bracket result is `[inferred]`;
`safe_spl_claimed` is always false.

Evidence: [coupling_pilot/REPORT.md](coupling_pilot/REPORT.md), `same_voltage.csv`,
`same_target.csv`, `summary.json`, `heatmap.png`.

### WP4 — research-only loading-policy evaluator

`hornlab_search/objective/loading_policy.py` keeps the three legacy semantics separate and adds an
explicit research policy. `tools/analysis/loading_policy_audit.py` audits the 16-row manifest plus
16 additional stored verify rows: **32 rows, 480 policy results**. Legacy parity is exact on h065 /
h065_th025 / control. Survival: `legacy_v7_load` 32 PASS, `legacy_gate_audit` 32 PASS,
`legacy_bb_h_rule5` 17 PASS / 15 FAIL. R-floor, onset-ratio, first-vs-sustained, worst-vs-integrated
and common-band sensitivity are reported with ranks within one brief/objective identity and Pareto
sets; raw J is never ranked across identities. Driver-coupled robustness and independent validation
remain `[unresolved]`.

Evidence: [policy_audit/README.md](policy_audit/README.md), `policy_table.csv`, `ranks.csv`,
`pareto.csv`, `summary.json`.

### WP5/WP6 R0 — retrospective reflection diagnostics and proposal

`hornlab_search/metrics/reflection.py` re-exports the verified loading references and adds
`port_reflection` (ndarray), a diagnostic companion, phase translation with an explicit plane-mode
refusal, and `reflection_result`. Every R0 output is labelled `proxy_only=True`,
`port_mode_verified=False`, `sparse_grid=True`, `impulse_available=False`. The retrospective tool
resolves **26/26 stored cases** across the Gate A trio, the bb_h sweep and FAV-001 variants. There is
no IFFT, group delay, ETC/CSD, “first bounce” or measured-reflectance claim. The verification
proposal lists the dense-LF grids, solve counts, diagnostic targets, exit-geometry study and
measurement plan; none of it is authorized or executed.

Evidence: [reflection_r0/README.md](reflection_r0/README.md), `reflection_table.csv`,
`summary.json`, `rx_reference_cases.png`.

## Exact commands

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe tools/analysis/throat_loading_case.py --out docs/evidence/throat_loading_coupling_2026-11-27/bb_h_case
.venv\Scripts\python.exe tools/analysis/loading_policy_audit.py --out docs/evidence/throat_loading_coupling_2026-11-27/policy_audit
.venv\Scripts\python.exe tools/analysis/driver_coupling_report.py --out docs/evidence/throat_loading_coupling_2026-11-27/coupling_pilot
.venv\Scripts\python.exe tools/analysis/reflection_retrospective.py --out docs/evidence/throat_loading_coupling_2026-11-27/reflection_r0
.venv\Scripts\python.exe -m pytest tests/test_metrics_evidence.py tests/test_metrics_loading.py tests/test_driver_catalog.py tests/test_driver_coupling.py tests/test_driver_compression.py tests/test_loading_policy.py tests/test_tools_loading_policy_audit.py tests/test_metrics_reflection.py tests/test_tools_throat_loading_case.py -o addopts="" -p no:cacheprovider
```

Per-component terminal output and byte counts are in each subdirectory README.

## Evidence labels

- `[published]` — manufacturer datasheet/page, recorded in `driver_catalog/provenance.csv`.
- `[repo reported]` — a historical J or gate value frozen in the plan/bb_h evidence.
- `[replayed]` — recomputed here from stored `response.npz` + `metrics.json`.
- `[inferred]` — bracket driver models, common bands, ranks and Pareto frontiers.
- `[unresolved]` — dense-LF significance, measured reflectance, driver-tier robustness,
  independent validation and any missing source/validity band.

## What was not done

- No new BEM/FEM/mesher/GPU solve, no `gpu-clean`, no GPU-lock change.
- No production score, weight, threshold, brief or `gate_audit` behavior change.
- No calibrated driver coupling, measured reflectance, safe-SPL claim or standards-compliance claim.
- No WP5 solve lane, WP6 R1/R2, WP7, WP8 or optimizer integration.
- No inference of missing driver parameters, nominal-inch-to-actual conversion, or cap-area-as-port
  assumptions.
