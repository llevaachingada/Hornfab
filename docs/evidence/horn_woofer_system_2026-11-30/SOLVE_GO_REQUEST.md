# Solve GO request — horn + woofer sprint, 2026-11-30

Status: **NOT AUTHORIZED. Nothing in this file has been run.** It exists so the owner can grant a
bounded compute envelope in one reply, per handoff §7 G3 ("a user request for this handoff is not
itself a solve token").

## What already works without any new solve

Four installed two-channel cases are solved, validated and readable (no compute needed):

| label | case | pose | freqs | status |
|---|---|---|---|---|
| P1 above | `system_runs/system/hf_overhang_2026-11-22/20261122T212531Z-assembly-21700-98b4310e` | (0, 369.673, 0), above | 21, 400–2500 Hz | solved |
| P3 overhang fwd | `.../20261122T212630Z-assembly-36576-7dee2536` | (0, 268.674, 40) | 21, 400–2500 Hz | solved |
| P1 variant | `.../20261122T221414Z-assembly-24200-0f425b7b` | recorded in manifest | 21, 400–2500 Hz | solved |
| N-series class | `.../20261122T230403Z-assembly-57912-77467bec` | recorded in manifest | 21, 400–2500 Hz | solved |

All carry excitations `vented/voltage` + `excitation:horn`, 5 probes at 2 m, and a shared
observation frame (distance 2.0 m, origin (0,0,0), one source-geometry hash) on both channels.
The only normalisation difference is `per_input` (V_rms vs normal_velocity_mps), which the new
calibration adapter converts. **The sprint's paired comparison is therefore achievable with zero
new solve.** Mesh-control data also already exists: `hf_c4_mesh_2026-11-22` (L0/L1/L2 + one 4-point
control).

## What a GO would add (optional, in priority order)

### R1 — second distinct driver model, same cabinet and horn (highest value)

Reason: the sprint needs two distinct woofer models staged and compared, and the recorded cases
share one woofer geometry.

- cases: 2 (one per driver model, e.g. existing 12PR300 area-equivalent proxy and one 10PR300/10PR320)
- excitations per case: 2 (`vented/voltage`, `excitation:horn`)
- frequency count: 3 per case (700 / 1000 / 1400 Hz) for a smoke screen, or the 21-point 400–2500 Hz
  grid if the smoke passes
- backend: `beat_cpu` only
- reference cost, measured on the same mesh class: ~27 s per 3 frequencies, ~190–224 s per 21 points
- mesh: reuse L0 (`mesh_size_m` 0.030, `detail_size_m` 0.0090)
- hard stops: abort on non-finite complex result, port-id mismatch, geometry/horn-sha mismatch,
  clearance failure; one case at a time, sequential

### R2 — crossover-band refinement (only if the null near 1077 Hz must be resolved)

- 1 case, 4 frequencies (1050 / 1100 / 1150 / 1250 Hz), 2 excitations, `beat_cpu`, L0 mesh
- purpose: bracket the null that 1000/1096 Hz can only locate, never shape
- ~90–120 s estimated

### R3 — mesh control at the crossover band (only if ranking needs it)

- 1 case, 4 sensitive frequencies, mesh L1 (`0.021` / `0.0063`), 2 excitations
- cost: L1 measured 331 s for 10 frequencies, so allow up to 480 s/frequency as a hard stop
- failure label if it does not converge: `SINGLE_MESH` / `unstable`; no fine ranking

### Proposed ceiling

At most 6 smoke + 4 refinement + 4 mesh-control frequency-case points, times 2 excitations,
≤ 4 CPU-lane hours total, ≤ 480 s per frequency, `HORNLAB_GPU_LOCK=refuse` not applicable (no CUDA
job), one case at a time. Any launch must name the exact case ids and pass an `authorized_by`
string; no reuse of the 2026-11-22 authorization text for new cases.

## What remains forbidden without a separate decision

- any GPU solve (the GPU lane is held by a live `ath_benchmark stageB_screen` run)
- physical combined SPL, sensitivity, dB/W, or "measured" claims from these per-excitation solves
- crossover *ranking* presented as product performance
- changes to a frozen contract, or a new solver/optimizer/job engine

## Reply format that authorises work

```
GO R1 <driver models> <freq count> <backend beat_cpu> <max wall minutes> authorized_by "<record>"
```
or `NO GO` to proceed with the recorded cases only. Absent that line, this sprint ships the
replay + calibration + two staged candidate packets and reports R1–R3 as ready requests.
