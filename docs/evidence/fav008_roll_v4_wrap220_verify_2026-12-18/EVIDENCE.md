# v4 `wrap220` - verify and 8-16 kHz evidence (2026-12-18/22)

**Status: EVIDENCE ONLY. No promotion, no new objective, no threshold change.** This note
consolidates the owner-lane verification of the v4 `wrap220` design and its 8-16 kHz diagnostic.
The campaign queue is separate and still gated on B's `g_k`/`spk12l` artifacts.

## Identity

| item | value |
|---|---|
| design | `b2d354d3d0f6` |
| config | `examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_wrap220_e12.yaml` (v4 wrap 220/220, epw 12 screen) |
| screen run | `runs/20261214T050951Z-screen-586226` (screen J 3.49000) |
| verify output | `runs/20261214T050951Z-screen-586226/verify` (verify J 2.99452) |
| HF config | `examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_wrap220_hf16k.yaml` (same geometry, epw 6, 31-point 250-16000 Hz `solve.screen_grid`) |
| HF run | `runs/20261218T205217Z-screen-b6be2a` (J 16.9567, report-only) |
| verify night | `owner_verify_2026-12-17` (13:32-13:40, 3/3 exit 0) |
| HF night | `owner_hfdiag_v4b_2026-12-18` (15:52-15:57, exit 0) |

## Commands

```powershell
.venv\Scripts\python.exe -m hornlab_search.cli verify `
  --run runs/20261214T050951Z-screen-586226 --designs b2d354d3d0f6

.venv\Scripts\python.exe -m hornlab_search.cli run `
  --config examples/typologies/rolled_family_2026-12-12/fav008_roll_v4_wrap220_hf16k.yaml --mode screen
```

## Verified low-band comparison (same verify fidelity)

| design | screen J | verify J | delta vs seed verify |
|---|---:|---:|---:|
| Roll V2 seed `cc2df68522be` | 3.59288 | **3.15547** | - |
| CMA best `933f443cba78` | 3.55855 | **3.04569** | -0.110 (-3.5 %) |
| v4 `b2d354d3d0f6` (`v4_wrap220`) | 3.49000 | **2.99452** | **-0.161 (-5.1 %)** |

The verify command reports: "with the current band/caps the verify mesh equals the screen mesh;
only the frequency count and balloon size differ." These are same-fidelity comparisons, not a
mesh-refinement check. DI source: balloon; 0 failed designs.

## 8-16 kHz diagnostic (J not comparable to the 900-8000 scored brief)

Run `20261218T205217Z-screen-b6be2a`, 12,919 dofs, epw 6, 31 points 250-16000 Hz, J **16.9567**.

| band | H mean/RMS/range | V mean/RMS/range | DI |
|---|---|---|---|
| 900-8000 Hz | 80.1 / 3.4 / 74.7-85.6 | 56.2 / 2.7 / 50.3-62.0 | 11.96 +/- 0.35 dB |
| 9 kHz | 71.5 | 55.2 | 12.01 |
| 10 kHz | 66.7 | 53.0 | 12.34 |
| 11.2 kHz | 57.4 | 48.3 | 13.70 |
| 12.5 kHz | 48.9 | 43.5 | 15.24 |
| 14 kHz | 42.1 | 39.8 | 16.48 |
| 16 kHz | **36.8** | 36.2 | 17.67 |

Full per-frequency rows: `scratch/beak_hybrid_queue/report_candidates.py runs/20261218T205217Z-screen-b6be2a`
(or the run's `search.ndjson` metrics).

## Verdict and caveats

- **Low band:** the v4 `wrap220` design is the best verified candidate in this cohort, **-5.1 %**
  against the Roll V2 seed at the same verify fidelity. It keeps the 900-8k angle corridor
  (H 80.1 +/- 3.4, V 56.2 +/- 2.7, DI 11.96 +/- 0.35, LFP20 553 Hz, min Re(z) 0.961).
- **HF:** it **does not hold angle above ~11 kHz**; H falls from 74.7 deg at 8 kHz to 36.8 deg at
  16 kHz. This joins the A10 finding (uniform H collapse on the 21-design audit cohort): the v4
  winner does not change the HF behaviour, and the "HF fail" reading should not be treated as a
  shape verdict until the A10 metric/criterion question is reviewed independently.
- **No promotion:** the screen row, the verify row and the HF row are different fidelities/bands.
  Do not rank them across identities. The verify row is the strongest low-band evidence; the HF row
  is diagnostic only.
- **Mesh policy warning:** `rear_res_factor 1.5` (policy 3) is inherited from the v4 parent; the run
  proceeded and is recorded here, not changed after the fact.

## Next

1. Independent HF metric review (`horn-verifier`/`horn-acoustics`): is the uniform H collapse a
   design property or a metric/source property above ~11.6 kHz?
2. If the owner wants a build candidate, use the v4 `wrap220` verified low-band result and state the
   HF limitation plainly; do not present the 8-16 kHz J as a score.
3. Campaign: B's `g_k` widening for `spk12h` and the `spk12l` decision are still the gate for the
   speaker child.
