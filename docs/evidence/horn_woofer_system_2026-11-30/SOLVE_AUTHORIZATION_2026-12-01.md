# Solve authorization — R1 + R2, 2026-12-01

Scoped authorization for bounded CPU solves. `reference.solve` refuses to start without an
`authorized_by` string; this is not a blanket permission and does not extend to any other case.

## Who / why

**Requester:** owner, in session on 2026-12-01, answering the delivery questions for
`docs/handoffs/HORN_WOOFER_NEXT_DAY_2026-11-30.md`.

Verbatim answer, compute envelope: **"GO R1 + R2"**, selected from these advertised options:

- *GO R1 only* — "Second driver model on the same cabinet/horn: 2 cases x 3 freqs x 2 excitations,
  beat_cpu, ~27 s per 3 frequencies, mesh L0. Gives the two distinct woofer models the sprint
  asked for."
- *GO R1 + R2* — "R1 plus 4 crossover-band frequencies (1050/1100/1150/1250 Hz) to bracket the
  1077 Hz null instead of only locating it."

Verbatim answer, gain range: **"Widen research gain range"** — "Raise the spec's
dsp.gain_db_range for research specs so an interior optimum becomes expressible".

**Executing agent:** parent orchestrator (this session). Workers A/B/C ran no solves.

## Scope approved here

- Backend: **`beat_cpu` only**. The GPU lane is held by a live search run
  (`hornlab-search run --config runs/p2_v11_finalists_2026-12-01/configs/p2_v03__hf16_e8.yaml`,
  pid 79808, started 2026-12-01T00:40:17). No CUDA job is authorized or attempted.
- Mesh: **L0** (`mesh_size_m` 0.030, `detail_size_m` 0.0090), the November 22 reference mesh class
  for this cabinet.
- One case at a time, strictly sequential, one `blab project solve` at a time.

### Case 1 — 12PR300 area-equivalent proxy (assembly packet 1)

- pose `system_runs/stage_plans_2026-11-30/poses/pose_e103801d9faca608.json` — (0, 328.674157, 13) mm,
  `seated_overhang`, exact clearance 10.440306 mm, support `unmodeled_cantilever`
- cabinet: D 420×620×420 mm, wall 18 mm, net 85.689 L, port 220 mm total / 204 mm neck / 28.2743 cm²
- driver: 12PR300 **Sd area-equivalent installed proxy**, moving diameter 0.2605066 m,
  frame 315.2 mm OD, 140.6 mm deep, y 98 mm
- frequencies (7): **700, 1000, 1400** (R1 smoke) + **1050, 1100, 1150, 1250** (R2 null bracket)
- excitations: 2 — `vented/voltage`, `excitation:horn`

### Case 2 — 10PR320 own T/S (assembly packet 2)

- pose `system_runs/stage_plans_2026-11-30/poses/pose_9df8f3839c94f4f1.json` — (0, 328.674157, 40) mm,
  exact clearance 37.121422 mm
- same cabinet and port; driver 10PR320, moving diameter 0.2101937 m, frame 261 mm, y 179 mm
- frequencies (3): **700, 1000, 1400**
- excitations: 2

Totals: **10 frequency samples × 2 excitations**, well inside the advertised R1+R2 envelope
(R1 = 2 cases × 3 freqs, R2 = 4 freqs).

## Hard stops

Abort the case (keep the partial run dir, never delete) on: any single frequency exceeding
**480 s**; a non-finite complex result; a port-id mismatch; a geometry/mesh-sha or pose mismatch
against the packet; a clearance failure at stage time. Stop the campaign if two cases fail for the
same reason (AGENTS hard rule 8).

## What the results may and may not be used for

- **May**: per-excitation installation comparison of the two driver systems; crossover-band
  bracket of the ~1077 Hz null; whether the driver model changes the required level offset; feed
  the existing calibration + crossover study.
- **May not**: physical combined SPL, sensitivity, dB/W, crossover *ranking*, room response, or
  any measured-speaker claim. The horn channel remains a prescribed 1 m/s surface and the woofer
  channel an electrical drive; deflected handling stays `APPROXIMATION` until a real compression
  driver model exists.

## Authorization string passed to `reference.solve`

```
owner grant 2026-12-01 GO R1+R2: hf_assemblies_2026-12-01, two packets (12PR300 area-equiv px / 10PR320), beat_cpu, mesh L0, 7+3 freqs, per-excitation only, no system ranking
```

Signed by the executing agent against the owner answer above.

---

# R1b addendum — 10PR320 at the full grid, 2026-12-01

Owner grant: **`R1b`** (session follow-up: "do itr"), approving the ready request recorded in
`docs/evidence/horn_woofer_system_2026-11-30/README.md` after R1+R2 completed.

- case: `hf_assemblies_2026-12-01/20261201T061344Z-assembly-56560-6db07e17`
- inputs: identical to case 2 — pose `pose_9df8f3839c94f4f1.json` (0, 328.674157, 40) mm,
  10PR320, `overrides_case3_l0.json`, mesh L0
- frequencies: **700, 1000, 1050, 1100, 1150, 1250, 1400** — the whole 7-point grid rather than
  only the 4 new samples, because a case owns exactly one run directory and the completed
  3-frequency result must not be mutated. The three overlapping frequencies serve as an
  independent repeatability control.
- backend `beat_cpu`, one case, ~34 s/frequency, hard stop 480 s/frequency.

Authorization string passed:

```
owner grant 2026-12-01 R1b: hf_assemblies_2026-12-01 10PR320 pairing at the full 700-1400 7-freq grid, beat_cpu, mesh L0, per-excitation only, no system ranking
```

Result: BL `valid: true`, 7/7 solved, exit 0. Same restrictions as above: no physical combined
SPL, no sensitivity, no ranking, no GPU.
