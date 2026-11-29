# Throat wave 1 (2026-11-29) — screening evidence only

Wave 1 asked one question: can the 5.3–7.5 kHz H gain of `V_channel_H_round` be kept **without** its 8.5–9 kHz neck
mode trap? It is an attribution wave: seven arms add one coordinate each to the same parent, plus the H-only
attribution arm. Nothing on this page is a result beyond the gates below — the vocabulary is
`PROMOTE_TO_LADDER` / `fail G…` / `CANDIDATE`.

- **Spec:** `examples/typologies/directional_sculpt_throat_bank_2026-11-29/wave1.yaml`
- **Bank:** `runs/directional_sculpt_throat_bank_2026-11-29_wave1` — **8 meshed, 2 refused**
  (`W__radius11_lift0`, `W__radius11.4_lift0`: `ValueError: the V channel moved inward or reversed the axial
  flare` — the outward-only V guard refused them, as designed; the refused arms stay in the ledger).
- **Parent / control:** E6_replay, screen J **8.120054** (solve `ca3243f60c10`, 18 frequencies, 250–8000 Hz,
  16×32 balloon at 10 m). Never re-solved.
- **Screen night:** `ds_throat_wave1_screen_2026-11-29` (`runs/nights/`, all jobs exit 0).
- **Ladder:** `runs/directional_sculpt_throat_bank_2026-11-29_wave1_ladder`, EPW 10 / throat scale 0.75;
  every `__epw6` rebuild is `identical_to_screen_mesh: true`, so the route is proven.
- **Sweep night:** `ds_throat_wave1_sweep_2026-11-29` (solve `14daeb1450c9`, 4–12 kHz, 23 frequencies).

## Gate 1 — screen vs E6 (ΔJ, predeclared S1 = −0.1)

All 8 arms are `PROMOTE_TO_LADDER` (ΔJ −0.40 … −0.74). Gate 1 files: [`gate_screen.json`](gate_screen.json).

| case | single change vs E6 | neck `aspect_max` | J | ΔJ | gate 1 |
|---|---|---:|---:|---:|---|
| `H_only_r10p5` | H waist r 10.5 mm, **no V channel** | 2.467 | 7.7181 | −0.4020 | PROMOTE_TO_LADDER |
| `Hr10p5_z24` | waist earlier (z 24; knots 8/24/60) | 2.327 | 7.6020 | −0.5181 | PROMOTE_TO_LADDER |
| `Hr10p5_z44` | waist later (z 44; knots 8/44/80) | 2.771 | 7.3819 | −0.7381 | PROMOTE_TO_LADDER |
| `Hr10p5_diag_p1` | diagonal +1.0 mm around the neck | 2.467 | 7.7043 | −0.4157 | PROMOTE_TO_LADDER |
| `Hr10p5_diag_m1` | diagonal −1.0 mm (paired −) | 2.467 | 7.5849 | −0.5351 | PROMOTE_TO_LADDER |
| `Hr10p5_ext1p5` | clean H extension 1.5 mm (z 70→160) | 2.467 | 7.5200 | −0.6000 | PROMOTE_TO_LADDER |
| `W__radius11_lift0.8` | waist r 11.0 + V channel lift 0.8 | 2.366 | 7.4824 | −0.6377 | PROMOTE_TO_LADDER |
| `W__radius11.4_lift0.8` | waist r 11.4 + V channel lift 0.8 | 2.293 | 7.5272 | −0.5928 | PROMOTE_TO_LADDER |

ΔJ is not a result on its own: the 8 kHz-topped screen cannot see the mode trap (hard-won rule 1).

## Gate 2 — 4–12 kHz sweep (EPW 10 / ts 0.75, solve `14daeb1450c9`)

**0 CANDIDATE.** Gate 2 files: [`gate_sweep.json`](gate_sweep.json). Thresholds (predeclared 2026-11-29, unchanged):
G1 node ≤ 10 kHz, G2 H gain 5.3–7.5 kHz < +2°, G3 new/deeper beaming 8–10 kHz, G4 DI 8–10 kHz > E6 + 0.5 dB,
G5 on-axis deviation ≤ 1.5 dB at 4–10 kHz. E6 reference: H min 57.2°, V min 34.4°, DI 16.15 dB.

| case | rung | first node Hz | G2 gain ° | G3 H / V min ° | G4 DI dB | G5 axis dB | verdict |
|---|---|---:|---:|---|---:|---:|---|
| `H_only_r10p5` | `__epw10_ts0.75` | **none ≤ 12 k** | +3.52 | 54.12 / 32.20 | 16.54 | 0.43 | **fail G3** (by 0.1°) |
| `Hr10p5_z24` | `__epw10_ts0.75` | 8482.26 | +3.70 | 46.55 / 26.03 | 18.10 | 2.20 | fail G1,G3,G4,G5 |
| `Hr10p5_z44` | `__epw10_ts0.75` | 8482.26 | +6.29 | 42.29 / 26.98 | 17.88 | 2.24 | fail G1,G3,G4,G5 |
| `Hr10p5_diag_p1` | `__epw10_ts0.75` | 8482.26 | +2.21 | 42.89 / 26.93 | 18.05 | 2.35 | fail G1,G3,G4,G5 |
| `Hr10p5_diag_m1` | `__epw10_ts0.75` | 8482.26 | +5.67 | 51.51 / 26.84 | 17.74 | 2.11 | fail G1,G3,G4,G5 |
| `Hr10p5_ext1p5` | `__epw10_ts0.75` | 8482.26 | +4.61 | 47.20 / 27.34 | 17.91 | 2.24 | fail G1,G3,G4,G5 |
| `W__radius11_lift0.8` | `__epw10_ts0.75` | 8482.26 | +3.93 | 47.18 / 27.00 | 17.86 | 2.20 | fail G1,G3,G4,G5 |
| `W__radius11.4_lift0.8` | `__epw10_ts0.75` | 8482.26 | +3.85 | 47.21 / 27.11 | 17.79 | 2.14 | fail G1,G3,G4,G5 |

`H_only_r10p5` fails only G3, by 0.1° of H beaming width, while passing G1, G2, G4 and G5.

## Mechanism (corrected by this wave; supersedes the 00:10 "neck ellipticity" reading)

- **Measured:** the 8.48 kHz neck node comes with the **outward V channel, not the H waist**.
  - All **7** arms that carry the channel have the node at **8482 Hz**, at every waist radius (10.5 / 11.0 / 11.4
    mm), waist z (24 / 32 / 44 mm), diagonal (−1, +1) and with the clean extension.
  - `H_only_r10p5` has the **same** 10.5 mm waist and the **same** neck aspect (2.467, `r_h_min_over_r0` 0.583)
    and **no node** up to 12 kHz.
  - The aspect ratio therefore does not predict the node; the channel does (`v_channel` z 4–36 mm, ≤ 3.1 mm
    outward). Later confirmed decisively: `V_channel` alone, swept on `__epw10_ts1`
    (`ds_vchannel_sweep3_2026-11-29`), **node 8482.26 Hz, fail G1,G2,G3,G4,G5**.
- **Inferred, open:** the near-cylindrical outward V section (slope 0.035 between 18 and 28 mm) behaves like a
  short resonant duct segment or step that couples a transverse mode near 8.5 kHz.
- **Design consequence (what the lane did next):** drop the V channel from RX candidates and run the H-only family
  first — production CMA campaign A (`dt_A_honly_*`), whose lane conversion is `cmaA1`
  (`docs/evidence/directional_sculpt_throat_bank_2026-11-29_cmaA1/README.md`). V relief returns only in forms a
  sweep proves node-free.

## Cohort deltas vs E6 (same 18-frequency screen, from [`report/`](report))

`directional_report` per screen response + `directional_cohort_compare --control E6_replay` (the reports and
[`report/cohort.png`](report/cohort.png) are in this folder; `report/E6_replay.json` is copied from the photo-screen
evidence dir).

- Below ~1.2 kHz the wave-1 arms are acoustically identical to E6 (xo band: Δ widths 0.00°, Δ DI 0.00 dB); in the
  mid band (1.2–4 kHz) the largest change is 0.32° of H width and 0.02 dB of DI. The sculpting therefore acts only
  in the HF band — consistent with hard-won rule 1 (the throat's first non-plane mode sets the lower bound of any
  throat sculpt's authority).
- HF band (4–8 kHz) H-width Δ: `H_only_r10p5` +1.74°, `Hr10p5_z44` +2.53°, `Hr10p5_diag_m1` +3.57°; V-width Δ:
  +0.06 to +3.73°. DI −0.1 to −0.64 dB. The H gain is real and lives in the 5.3–7.5 kHz band; the cost is exactly
  the 8–10 kHz narrowing that G3/G4 measure.

## Files

| file | content |
|---|---|
| `gate_screen.json` | gate 1 (ΔJ vs E6) for the 8 arms — verbatim copy of `runs/…_wave1_screen/gate.json` |
| `gate_sweep.json` | gate 2 (G1–G5) for the 8 swept rungs — verbatim copy of `runs/…_wave1_ladder_hf_sweep/gate.json` |
| `report/<case>.json` | `directional_report` output per screen response (+ the E6 control report) |
| `report/table.csv`, `report/summary.json`, `report/cohort.png` | `directional_cohort_compare` cohort table/plots |

No `.npz`, mesh or trace files are copied here; they stay in `runs/`.

Reproduce the gate tables:

```powershell
.venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate screen --dir runs\directional_sculpt_throat_bank_2026-11-29_wave1_screen
.venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate sweep --dir runs\directional_sculpt_throat_bank_2026-11-29_wave1_ladder_hf_sweep
```

## Incumbent and next

- **Incumbent after this wave:** `H_only_r10p5` — the only arm that is node-free to 12 kHz, and the best §4 ranking
  among the node-free arms (fail G3 only). It is also the CMA campaign A seed.
- **Next (per runbook §14 D2):** the production CMA tranche (H-only waist radius / z / curvature) and its lane wave
  `cmaA1`. A hand-written `wave2.yaml` around `H_only_r10p5` is prepared but held: it overlaps CMA campaign A on
  radius/z/curvature, and only runs if the CMA tranche produces no gate-2 CANDIDATE.
- Ledger: `docs/evidence/directional_sculpt_ledger/ledger.jsonl` (rows `…/wave1/<case>`), rebuilt with
  `.venv\Scripts\python.exe -B -m tools.analysis.directional_ledger build`.

## Failures / oddities

- The 2 `lift_mm: 0` arms were refused by the builder (`ValueError: the V channel moved inward or reversed the
  axial flare`). Recorded, not worked around: inward V is not an RX candidate (owner correction; study-only arms
  need the `STUDY_` prefix).
- The wave-1 sweep rung is `__epw10_ts0.75` (screen-sized mesh at EPW 10), which meets the 12 kHz sizing rule; it is
  not the same rung as the E6 reference `__epw10_ts0.75` in name only — the E6 reference *is* that rung, so the gate
  comparison is matched.
- No numerical replicate was run in wave 1; the mesh-ladder drift budget used by the gates (0.23° width / 0.03 dB DI
  / 0.02 dB axis) comes from the photo-cohort ladder, not from a wave-1 replicate.
