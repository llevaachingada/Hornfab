# cmaA2v2 addendum — 8 converged CANDIDATEs from the unlocked 9-knob campaign (2026-11-30)

Tranche 1 of campaign `A2_v2` (`directional_throat_v2`, 9 searched knobs, box radius 8.0–13.5 /
waist z 15–90 / curv 0.002–0.05 / width 25–75° / soften 0–0.9 / diag ±4 / ext 0–3 / fourfold ±1 rot 0–45,
σ0 0.117): s17 best J **7.0921**, s18 best J **7.3517**. All 8 exported finalists passed gate 2 and
**§5 L2 convergence** (L2 = `__epw8` at ts 0.5, `__epw8_ts1` for the two mirror-plane-refused cases;
convergence nights `ds_cmaA2v2_conv_screen/sweep(_s2)_2026-11-30`, exit 0). Every L2/L3 delta is
≤ 0.1° / 0.1 dB — none mesh-sensitive.

| case | screen J | ΔJ | G2 gain L3/L2 | G3 H/V min L3/L2 (E6 57/34) | G4 DI | G5 axis | node ≤ 10 kHz | knobs that moved |
|---|---:|---:|---|---|---:|---:|---|---|
| cma_b5869a_e42 | 7.0921 | −0.919 | +11.6 / +11.6° | 59.2/33.8 · 59.3/33.9 | 15.6 | 0.80/0.81 | yes (none found) | r 11.6, z 37.3, **width 53.6°**, **diag −1.80**, fourfold +0.19 rot 3.4° |
| cma_b5869a_e44 | 7.0999 | −0.912 | +11.5 / +11.5° | 61.4/34.2 · 61.4/34.2 | 15.5 | 1.03/1.02 | yes | **r 12.0**, z 35.6, **width 53.2°**, **diag −2.47**, fourfold +0.35 |
| cma_b5869a_e12 | 7.1045 | −0.908 | +8.8 / +8.7° | 60.0/34.2 · 59.9/34.1 | 15.6 | 0.76/0.75 | yes | **r 12.25**, z 37.4, width 40.1°, **diag −2.77** |
| cma_b5869a_e39 | 7.1217 | −0.891 | +9.7 / +9.6° | 58.9/33.2 · 58.9/33.1 | 15.8 | 0.65/0.64 | yes | r 10.8, z 36.6, width 46.8°, **diag −2.11**, fourfold +0.24 |
| cma_8d3da4_e25 | 7.3517 | −0.661 | +3.6 / +3.6° | 57.1/32.3 · 57.1/32.3 | 16.3 | 0.63 | **10088.96 Hz** (thin 0.3–0.5 dB) | r 10.5, z 28.4, width 43.2°, **diag −1.41** |
| cma_8d3da4_e38 | 7.3616 | −0.651 | +9.0 / +9.0° | 55.9/32.8 · 56.0/32.9 | 16.0 | 0.50/0.51 | yes | z 44.5, width 43.3°, **diag −1.81**, fourfold +0.27 |
| cma_8d3da4_e35 | 7.4409 | −0.572 | +7.8 / +7.8° | 54.5/33.0 · 54.4/33.0 | 16.1/16.2 | 0.40/0.39 | yes | r 11.3, z 39.6, curv 0.0178, **diag −0.79** |
| cma_8d3da4_e40 | 7.4459 | −0.567 | +6.1 / +6.1° | 56.3/32.7 · 56.2/32.7 | 16.2 | 0.47/0.47 | yes | r 10.6, z 34.2, **ext 0.71** (unique), diag −0.66 |

## What the campaign learned (all 8)

- **The diagonal is the primary gain lever** (−0.7…−2.8 mm on every finalist; s8/s14 found it first at J 7.138–7.146).
- **Angular width 40–54° + small fourfold (0.06–0.35 mm) hold the beam wide** — the three widest-beam arms
  (e42/e44/e12) pair width ≥ 53° with beams 59–61.4°, *wider than E6*, at +8.8…+11.6° gain.
- follow_waist = true everywhere; soften amp stays near the v1 default (0.34–0.51) — not a lever, a keeper.
- **h_extension ≈ 0 and waist z ≤ 44.5, curv ≤ 0.018** — the optimizer pulled back from the widened box's
  extremes on its own (no bound-pinning anywhere in the top 8; the watchdog never fired for pinning).
- Cost of the DI: 15.5–16.3 dB vs E6 16.1 — the widest-gain arms pay 0.3–0.6 dB DI (G4's guard passed).

## Honest limits (unchanged from the packet)

- The ~10.09 kHz node margin is 0.3–0.5 dB where present; G1 (≤ 10 kHz) passes but the 12–16 kHz tier is
  outside this mesh's honest range (owner: 16 kHz tier + DOF cap decision, WP5 proposal).
- V-side G3 margin 0.6–0.8° on the vocab arms; cmaA2v2 V minima are 32.3–34.2 (at/above E6's 34 for the top arms).
- J identity: all rows are v11 8 kHz-topped J — the sweep gates are what make these CANDIDATEs meaningful.
