# Fewer knobs, each with a known job (wide R-OSSE horns)

- **Status: PROVISIONAL, 2026-12-16.** Owner direction: use only the knobs we need, but keep control of everything that matters, and make each knob move a real acoustic result.
- Evidence: 1,873 solved horns of `sculpted_rosse_dir_v2p` (FAV-010 line, 16 runs) read at 1-inch scale. Code `docs/evidence/reference_speaker_2026-12-14/scripts/knob_value.py`, data `data/shape_study/v2p_knobs.csv`. Validation is on runs left out of the fit.

## What each knob does (change across the middle 70 % of its searched range)

| Knob | Main effect | Fit on unseen runs (R2) | Keep? |
|---|---|---|---|
| Width | H at 1.2 kHz: -12 degrees | 0.87 | yes |
| Side angle | H 2.5-8 kHz: +6; H near 10 kHz: +5 | 0.80, 0.64 | yes |
| Top/bottom angle and 45 degree angle | V 2.5-8 kHz: +2.5 and +3.8 | 0.76 | yes, as **one** knob |
| Side flare start | H 1.5-2.5 kHz: -5 when later (midrange narrowing) | 0.59 | yes |
| Top/bottom flare start | V at 2 kHz: -6 when later | 0.59 | yes |
| Flare shape `q` | loading at 900 Hz, H near 10 kHz: -1.5 | 0.62 | yes |
| Height | small here; it sets the vertical low limit and woofer spacing | - | yes |
| Side lip radius | H 2.5-8 kHz: +4, overlaps with side angle and flare start | 0.80 | locked |
| Top/bottom lip radius, throat rate `k` | small | - | locked |
| Mouth squareness, cut-off | practically nothing | - | locked |

Loading at 900 Hz hardly moves with any of them. That is why two controls were added: **throat length** and **pinch**.

## The ten knobs: `rosse_lean_v3`

`w`, `h`, `a_h`, `a_v`, `flare_h`, `flare_v`, `q`, `waist`, `throat`, `front`.
Research module `scripts/proven_family.py`, in-process only. At its seed values it is the proven horn `088231143735` (largest wall distance 0.09 mm). 0 of 120 random horns in the box were refused.

- `waist`: half-width of the narrowest place, mm. The wall narrows from the driver face; the start angle varies as cos^4 round the axis and is solved for the asked width. It fades out by 90 % of the depth. 12.7 = none.
- `throat`: extra length, spread over the first 80 mm of the throat curve (v1 and v2 put a straight tube there; since 2026-12-29 allowed only with a [fine sweep](throat_constriction.md#rules-for-a-correct-build)).
- `front`: 0 keeps the natural front edge (corners 43 mm ahead of the top); 1 gives the owner's front edge (top and bottom 14 mm ahead of the sides).

A search needs about 25 solves per knob to be worth comparing: 250 for ten knobs, against 500 or more for the 21-knob wall law.

## First results (one solve each, 2026-12-16)

`throat` works as intended (loading x2.7, angles kept). `waist` helps loading a little and does not widen the top octave. `front` at 1 ruins the horizontal angle (92-138 degrees at 3-6 kHz), because it squeezes the corner walls; keep it near 0 until it is tied to the wall angles. Details: [geometry log](../GEOMETRY_LOG.md).

With the ATH-style throat (v3): `throat` 25 mm gives loading 0.60; 45 mm is resonant, so stay near 15-30. A waist needs a smaller `a_h` (about 28-33 instead of 37) to hold H near 80 degrees, and a smaller `a_h` moves the side lips forward. The v1 and v2 modules are in `scripts/frozen/`; N01-N10 are v1, N11-N14 v2, N15-N20 v3.

## Wider knobs (2026-12-16 evening)

`wide_family.py` and `hf_family.py` (research only) replace `waist` with `open`, the signed side-wall angle at the driver, and free `a_d` (45-degree corner angle), `k` (throat rate) and `n` (mouth squareness). `k` was judged weak inside the P1 cluster, where it hardly varied; between P1 and P3 it is one of the main differences and goes with the high-frequency hold. **A knob that looks dead inside one cluster may not be dead outside it.** Added throat length costs about 6 degrees of H at 12.6 kHz per 25-30 mm.

## Rules

1. Start from a solved good horn. The seed must reproduce it.
2. Before a search, check that every knob moves the wall, and lock those that do not (`wall_configs.py`, `dead`).
3. Merge knobs that do the same job. Lock knobs with no measured effect.
4. Size and shape wishes are **score costs, never refusals** (owner, 2026-12-16): a design is not thrown away for being too wide.
5. Do not add a knob without naming the result it should move.

The 21-knob wall law (`directional_wall_v1`) fits the proven horn only to about 4 mm, because it cannot open the sides early enough. Use it for new shapes, not for refining this one.
