# Local reconciliation of the biradial senior handoff (Lane A / integrator, 2026-12-12)

Source: `C:\Users\hunte\Downloads\HornFab_Biradial_Senior_Handoff\hornfab_biradial_handoff` (two files,
37 KB). Copied here verbatim on 2026-12-12; nothing in `README.md` or `biradial_reference.py` was edited
so the handoff stays a clean provenance record.

## What was checked in this checkout before any mutation

- Every path the handoff names exists: `design/generators/{profiles,_crowe_section_v2,rolled_family,
  registry}.py`, `tools/geometry/throat_sections.py`, `tools/shape_check.py`, `tools/render/{render_views,
  compose}.py`, `examples/catalog.gui.yaml`, the three family cards, `docs/favorites/FAVORITES.yaml`,
  `scratch/biradial_visual_audit_2026-12-12/targets.json`.
- Every run it names exists: `20261211T162622Z-screen-d7304f`, `20261115T205453Z-screen-32f7c4`,
  `20261116T020629Z-screen-0d29d7`, `20261116T001222Z-screen-b25d61`, `20261116T022328Z-screen-87354c`,
  `20261120T185832Z-verify-e5de4a`, `20261201T225935Z-screen-386765`,
  `rcf_hf950_reconstruction_2026-12-01`, `20261211T142129Z-screen-fcaaa2`.
- `profiles.py:793` is exactly `def throat_blend(...)`, as the handoff states.
- `biradial_reference.py --self-test` → `PASS: independent mathematical smoke tests (not
  acoustic/mesh validation)`, exit 0, production `.venv`.

## Independent reproduction of the stopped-arm overshoot

```
.venv\Scripts\python.exe docs/handoffs/BIRADIAL_SENIOR_HANDOFF_2026-12-12/biradial_reference.py \
  --design runs/20261211T162622Z-screen-d7304f/designs/08ab973b5fff/design.json
```

| plane | peak wall | peak at | end wall | overshoot | mean slope | endpoint slopes |
|---|---:|---:|---:|---:|---:|---|
| H | **46.572°** | 16.525 mm | 37.909° | **8.663°** | 0.7536 | 0.0349 → 0.7787 |
| V | **35.624°** | 16.792 mm | 28.277° | **7.347°** | 0.5076 | 0.0349 → 0.5379 |

This reproduces the handoff's numbers (it quoted 46.55° at 16.49 mm and 35.67° at 16.71 mm). The defect
is real in this checkout and is a saved-anchor diagnostic, not a mesher surface measurement.

## Where this handoff is challenged

1. **"A monotone-slope bridge is nearly impossible" is not what the endpoints say.** The diagnostic
   reports `monotone_slope_bridge_possible: true` in both planes. Substituting the endpoint values into
   the bridge exponent `p = 1/q − 1`, `q = (avg − m0)/(m1 − m0)`:
   - H: q = 0.9662 → **p ≈ 0.035**
   - V: q = 0.9398 → **p ≈ 0.064**

   So a monotone bridge *exists* for this body, but it is degenerate: it holds the throat tangent for
   essentially the whole 25 mm and then turns almost all of the angle in the last few percent of the
   length. That is a huge curvature spike at the downstream join, not a usable transition. The precise
   statement is "feasible but ill-conditioned here, because the classical endpoint slope is already
   ≈ 97 % of the required mean slope" — which is the same conclusion by a sharper route, and it tells
   the implementer exactly what to measure (curvature at the join, not just the sampled angle).
2. **The fix therefore cannot live inside a 25 mm blend of fixed endpoints.** Either the body is
   refitted jointly (virtual throat / moved intersection / longer coupled entrance), or the transition
   becomes a family-level law with its own constrained spline. Anything that only swaps the blending
   polynomial will move the overshoot, not remove it.
3. **Identity wording.** The handoff is right that independent H/V power-series profiles are not a
   complete Keele Bi-Radial. This repo's `biradial_*` configs must therefore stop being described as
   biradial geometry in agent-facing text; the construction identity is a profile loft unless it has
   the two wall pairs, the sweep/intersection and the connector.

## What this handoff does not establish

- No acoustic causality for the overshoot (its own words); the saved resistance figures and the
  `f_load_hz` criterion are algorithmic, not a first-0.5 crossing.
- No verified OEM internals for HF950, and no public Crowe equation set — ES work stays
  drawing-based/labelled as ES-inspired.
- No GPU authorization. Every count in it is a proposal.
