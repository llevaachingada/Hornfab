# Proposal: screen the regular optimizer to 10 kHz (Home-700 v11 family)

> **Proposal, never approved.** Status checked 2026-12-26: [register](../handoffs/README.md).

**Status: PROPOSAL for the owner's decision, 2026-11-28. Nothing in the code or brief defaults is changed by this document.**

Owner request (2026-11-28): "we need to really increase these screens up to 10 kHz on the regular optimizer run".

## 1. Why now (measured)

From [directional_sculpt_photo_screen_2026-11-28](../evidence/directional_sculpt_photo_screen_2026-11-28/README.md):

| | |
|---|---|
| Current screen | The Home-700 v11 brief screens 18 frequencies **up to 8 kHz** (`target.band_hi_hz: 8000`). The repository default `FREQ_GRIDS["screen"]` reaches 10 kHz, but this brief overrides it. |
| What it missed | The throat sculpt V_channel_H_round won the screen by ΔJ −0.65, mesh-converged. A 4–12 kHz sweep then showed a real gain at 5.3–7.5 kHz, but the horn's 9–10 kHz beaming moved down to **8.5–9 kHz** and got deeper (V −6 dB 27°, DI 17.9 dB at 9 kHz). An 8 kHz-topped screen cannot see it. |
| Prior study | The 2026-11-23 pre-registered 12 kHz study ([ADOPTION_DECISION](../evidence/screen_12k_2026-11-23/ADOPTION_DECISION.md)) found the same. Higher screens *detect* HF beam collapse (6/6 at 29 points), but **J does not demote it** ("detection is not demotion"). |
| Root cause in J | 8–12 kHz is about 6 % of a per-frequency mean. The optional `hf_floor` judges only the **last** solved sample at or below its `hz`, so a notch or beam between samples escapes it. |

**Conclusion:** raising the screen top alone is necessary but not sufficient. It must come with a term that sees the whole HF band.

## 2. Proposed change: a new score identity, not an edit of v11

Make a brief variant, e.g. `room_landscape_80x50_700_hf1440_v11cd_hf10.yaml`. Every v11 run keeps its meaning.

1. `target.band_hi_hz: 10000`. Extend the `coverage_profile` anchors to 10 kHz, and extend v11 `objective.cd.band_hz` and `cd.offaxis.band_hz` to 10 kHz. Without the band extensions about 47 % of v11's weight ignores the new samples (2026-11-23 audit).
2. Screen grid: `solve.screen_grid: {lo_hz: 500, hi_hz: 10000, points_per_octave: 6}`, about 27 points, plus the brief's `screen_extra_hz`.
   - The 6-points-per-octave arm was the only one in the 12 kHz study that caught every defect with no false alarms. The 4-points-per-octave arm missed one and raised one false alarm.
   - Mesh `f_max` becomes 10 kHz at EPW 6.
3. **HF band floor.** Replace the single-sample `hf_floor` reading with the *minimum* −6 dB H and V widths over all solved samples in 6–10 kHz, plus a DI excursion guard.
   - This is a scorer change (a v11 successor or a new opt-in key). It needs its own tests and a replay of saved responses.
   - It is a **new score identity**: J from this brief variant is not comparable with v11 J.

## 3. Expected cost (from this session's measurements on the E6 family; RTX 4060)

| | P1 DOF | Frequencies | Solve s |
|---|---:|---:|---:|
| Today's screen (8 kHz mesh, EPW 6) | 4195 | 18 | 48.5 |
| 10 kHz mesh ≈ (10/8)² × DOF | ≈ 6.5k (measured L2: 6385) | 18 | 67 (measured, L2) |
| Proposed: 10 kHz mesh, ~27 frequencies | ≈ 6.5k | ~27 | ≈ 100 (estimate; HF frequencies cost more) |

Estimated wall time is ≈ **2×** per candidate. That sits at the 2.0× bar the 12 kHz study used; its 12 kHz arm was 3.65×. A 10 kHz top is the cheapest point that covers the 8.5–10 kHz beaming band seen here.

## 4. Before adopting (pre-registered checks, as in 2026-11-23)

1. Re-score the saved 12 kHz-study responses truncated at 10 kHz: rank correlation against the dense reference, and HF defects caught vs false alarms.
2. Run the HF band floor on the photo-throat cohort and the 2026-11-23 defect set. It must demote the known beam-collapse designs and must not flag E6-like controls.
3. Run one cohort night under the variant brief, with a measured per-candidate cost ≤ 2.0×.

## 5. Owner decisions needed

- [ ] Adopt a 10 kHz screen as a **new brief variant** for the v11 home/CD lane? (recommended)
- [ ] Authorize an HF band-floor term (scorer change, new identity)? Without it, the 10 kHz screen informs but does not change winners.
- [ ] Run the §4 checks first (CPU re-score plus one GPU cohort night)?
