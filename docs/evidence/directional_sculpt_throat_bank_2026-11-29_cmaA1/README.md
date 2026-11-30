# Throat wave cmaA1 (2026-11-29) — screening evidence only

First production CMA → lane wave (runbook §12 after-tranche). Everything on this page is
screening evidence; only the 4–12 kHz sweep gates (§3G) can produce a `CANDIDATE`.

- Spec: `examples/typologies/directional_sculpt_throat_bank_2026-11-29/cmaA1.yaml` (12 variants = top 4 per run × 3 runs)
- Bank: `runs/directional_sculpt_throat_bank_2026-11-29_cmaA1` (12/12 meshed, 0 refused)
- Screen night: `ds_cmaA1_screen_2026-11-29` (12 jobs, exit 0, 2026-11-29 12:34–12:46)
- Ladder: `runs/directional_sculpt_throat_bank_2026-11-29_cmaA1_ladder` (12 × `__epw10_ts0.75`; EPW 6 rebuilds `identical_to_screen_mesh: true`)
- Sweep night: `ds_cmaA1_sweep_2026-11-29` (12 jobs, exit 0, 12:52–13:16)

## Source CMA runs (tranche 1, campaign A_honly, OLD box z 20–48 / curv 0.003–0.02)

| run | config | valid rows | best J | note |
|---|---|---:|---:|---|
| `runs/20261129T062217Z-screen-d5ea9e` | `dt_A_honly_s1` (start H_only_r10p5) | 49 | 7.5238 | paused 27/40 by owner, resumed +13 (tranche1b resume had the wrong budget semantics: increment vs cumulative cap → strict-resume refusal, fixed in tranche1c with cumulative 40) |
| `runs/20261129T064621Z-screen-f5621c` | `dt_A_honly_s2` (mild) | 40 | 7.5091 | clean |
| `runs/20261129T070953Z-screen-c438ae` | `dt_A_honly_s3` (deep_late) | 35 | 7.4953 | watchdog **bound-pinned**: 3/6 of top 6 at the curvature hi 0.02 → owner widened the box |

## Gate 1 (screen vs E6, `gate.json` in this folder)

All 12 `PROMOTE_TO_LADDER`, ΔJ −0.461…−0.497. The 12 finalists are one tight design family
(CMA converged: cohort compare shows near-identical deltas, HF on-axis width +2.2…+2.3° vs E6,
H 45° +0.2…+0.37°, mid-band widths −0.17…−0.19°).

| case | source run | J | dJ | verdict |
|---|---|---:|---:|---|
| cma_c438ae_e15 | s3 | 7.6247 | −0.495 | PROMOTE_TO_LADDER |
| cma_c438ae_e28 | s3 | 7.6324 | −0.488 | PROMOTE_TO_LADDER |
| cma_c438ae_e31 | s3 | 7.6265 | −0.494 | PROMOTE_TO_LADDER |
| cma_c438ae_e32 | s3 | 7.6234 | −0.497 | PROMOTE_TO_LADDER |
| cma_d5ea9e_e30 | s1 | 7.6591 | −0.461 | PROMOTE_TO_LADDER |
| cma_d5ea9e_e32 | s1 | 7.6578 | −0.462 | PROMOTE_TO_LADDER |
| cma_d5ea9e_e39 | s1 | 7.6457 | −0.474 | PROMOTE_TO_LADDER |
| cma_d5ea9e_e45 | s1 | 7.6527 | −0.467 | PROMOTE_TO_LADDER |
| cma_f5621c_e24 | s2 | 7.6525 | −0.468 | PROMOTE_TO_LADDER |
| cma_f5621c_e27 | s2 | 7.6461 | −0.474 | PROMOTE_TO_LADDER |
| cma_f5621c_e36 | s2 | 7.6325 | −0.488 | PROMOTE_TO_LADDER |
| cma_f5621c_e6 | s2 | 7.6390 | −0.481 | PROMOTE_TO_LADDER |

## Gate 2 (4–12 kHz sweep, EPW 10 / ts 0.75, solve 14daeb1450c9)

**0 CANDIDATE — all 12 fail G3 only** (`gate_sweep.json`, gate run 2026-11-29 ~15:50).
Every arm is **node-free to 12 kHz** (G1: no neck node — the H-only family holds),
G4 DI 16.5 dB and G5 axis 0.39–0.47 dB pass; the failure is **new/deeper H beaming at
8–10 kHz: H min 52.4–53.1° vs E6 57°**. G2 gain +4.6…+5.0°.

| case | G1 neck | G2 gain | G3 H/V min (E6 57/34) | G4 DI | G5 axis | verdict |
|---|---|---:|---:|---:|---:|---|
| 12 × `cma_<run>_e<n>__epw10_ts0.75` | None | +4.6…+5.0° | 52.4–53.1 / 32.1–32.6 | 16.5 | 0.39–0.47 | fail G3 |

Mechanism: the 8 kHz-topped CMA J buys H gain (+4.8° over wave 1's H_only +3.5°) by
narrowing the 8–10 kHz H beam below E6 — the same trade wave 1 showed, pushed further.
The screen-only ranking cannot see it; only this sweep does.

Incumbent after this wave: unchanged (no gate-2 CANDIDATE). Next: tranche 2 in the
owner-widened box (z 68 / curv 0.035 / radius 12.5, + diagonal) and the vocab-pilot wave.

## Local-only files

`report/*.json` (12 case reports + E6 control) are committed; no `.npz`, no videos.

Failures/oddities: the tranche1b `ds_vchannel_sweep` job failed twice on hygiene (stale BEAT host
`WorkerReleaseError`, then the leftover case dir blocked re-solve) — requeued as
`ds_vchannel_sweep3_2026-11-29`, which solved and gated **fail G1,G2,G3,G4,G5, node 8482.26 Hz**
(decisive: the V channel alone carries the neck mode).
