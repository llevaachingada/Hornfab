# B4 mechanism tranche - M-A and M-B preregistration and status

Lane B, 2026-12-11. App. A.7; parents are the speaker parents (Home `7b8c0a55d1f3`,
Compact `ffef21b39989`), not the CL/HL search children. Nothing here launches a solve; the GPU
belongs to Lane A. Configs are single-design `hornlab-search run --mode verify` inputs.

## M-A - per-plane roll timing at matched aperture

**Hypothesis.** The v2p family records that an earlier H rollback (`g_apex_shift` lower) removes
the 0.8-1.1 kHz H waistband on FAV-010. At matched mouth width and height, moving the H roll
timing should move the in-band H widths toward 80 deg without changing the mouth; the V knob
(`g_apex_shift_v`) should act on the V plane with little cross-talk. A cross term would show a
plane interaction the 2x2 is designed to detect.

**Design (fixed by A.7).** 2x2 + centre in (`g_apex_shift`, `g_apex_shift_v`) = seed ± 0.04,
inside 0.70-0.89; width and height fixed at the seed values. Ten new solves (5 per parent).

| parent | centre (H, V) | arms |
|---|---|---|
| `7b8c` Home | 0.7776, 0.8086 | pp 0.8176/0.8486, pm 0.8176/0.7686, mp 0.7376/0.8486, mm 0.7376/0.7686 |
| `ffef` Compact | 0.7773, 0.7279 | pp 0.8173/0.7679, pm 0.8173/0.7000, mp 0.7373/0.7679, mm 0.7373/0.7000 |

CL-1's V low corner at seed-0.04 would be 0.6879, outside the A.7 0.70-0.89 range; it is clamped
to **0.70** (a -0.0279 step, not -0.04). Stated, not hidden.

Configs: `examples/typologies/campaign_rev6_2026-12-12/mechanisms/ma_{7b8c,ffef}_{centre,pp,pm,mp,mm}.yaml`.
All ten pass `tools/shape_check.py` (dofs 3771-4644, round coupling, matched W x H per parent).
Depth changes with roll timing (Home 279 -> 299 mm, Compact 238 -> 273 mm); mouth aperture is
matched, the path length is part of the mechanism, so depth is reported, not constrained.

**Predicted sign.** Lower `g_apex_shift` -> earlier H roll -> H widths near 0.8-1.1 kHz widen
toward the 80 deg window -> H RMS down. Higher shift -> H RMS up or unchanged. For the V knob the
same in the V window (onsets 1600 Hz), with the H plane unchanged. The cross arms test whether the
two planes are separable.

**Confound (owner-flagged): depth changes with roll timing.** Mouth W x H is matched per parent,
but the apex shift moves the path length: Home depth spans 279-299 mm (centre 279) and Compact
238-273 mm (centre 253). An arm that improves RMS therefore also changes depth, mouth flare
distribution and loading; no arm may be credited to "roll timing alone" without reporting its
depth and Re z beside the RMS. If a depth-matched control is wanted later, it needs its own
predeclaration (not this tranche).

**Neutral.** The centre arm is the unmodified parent. `7b8c` already has a verify response
(`runs/20261211T144842Z-screen-f95f7c/verify/designs/7b8c0a55d1f3`); at the same mesh/solve identity
the centre solve is a cache hit. `ffef` has a screen response only, so its centre is a new verify
solve and is required for the pairing anyway.

**Stop rule (A.7).** δ = the measured screen->verify spread; use the Home value 0.11 deg as the
floor for both parents (the Compact value is not yet measured - NOT TESTED). An arm stops when its
effect on the targeted plane is below δ in the predicted direction, or it worsens the other plane
by more than δ. No arm is dropped before all five are measured on a parent.

**Cost.** 10 verify solves. One fresh process per config as A schedules them; report seconds and
VRAM baseline/peak next to the run.

## M-B - H-only throat waist on compact parents: CLOSED by owner (no r15 substitute)

**Intended design (A.7).** `sculpted_rosse_dir_v2p_throat`, neutral vs mild dose = `H_only_r10p5`
radius 10.5 mm with curvature/extension copied from
`docs/evidence/directional_sculpt_throat_bank_2026-11-29_wave1/`.

**Result: the dose does not build on either compact v2p parent.** The generator refuses with
`GeneratorError: sampled offset cell is degenerate or inverted` (the 3 mm outer shell inverts at
the waist). The r10p5 configs are kept, unqueueable, in `science/refused/`. CPU feasibility probe
(knots as generated, then the v2p-safe onset 14 mm; radius varied, curvature 0.008, no extension):

| waist radius mm | knots [8,32,68] (wave1) | knots [14,35,75] (v2p start) |
|---:|---|---|
| 10.5 | refused: degenerate/inverted | refused: degenerate/inverted |
| 11.0 | refused | refused |
| 12.0 | refused | refused |
| 13.0 | refused | refused |
| 14.0 | refused: outer source changed | refused |
| 15.0 | - | **meshes** (9981 tris), mesher warns the outer wall wants 0.653 mm clearance |
| 16.0 | refused: outer source changed | meshes (9963 tris), clearance warning |
| 17.0 | - | meshes (9791 tris), clearance warning |

The minimum buildable waist on this parent at the v2p onset is **15 mm**, i.e. a 3 mm pinch on an
18 mm throat instead of the wave1 7.5 mm pinch. That is a materially weaker dose, and the mesher
warns that the outer shell may chord through its own wall even there. Substituting it silently
would be a new hypothesis-shape and would risk an outer-surface BEM artefact, so **M-B is not run
in this campaign**. **Owner decision 2026-12-12: M-B is closed; no r15 substitute.** Reopening it would need one of: (a) a thinner shell or a
different v2p body that admits 10.5 mm, or (b) a declared r15 arm with the outer-wall warning
accepted as a study-only surface, measured with a neutral control at the same knots. Neither is
authorised by A.7.

The CL-3 arm is a second, independent blocker: CL-3 (`a6b3a35c9367`) is native v2, and the throat
family requires a **v2p** parent (`"v2p throat parent must be a sculpted_rosse_dir_v2p recipe"`).
Using CL-2 (`05fe`) as the second compact v2p parent would be the natural substitute; it is also
refused at the pinned dose, so it does not change the outcome.

## Exact solve list for Lane A (when a GPU slot is free)

M-A only, 10 verify solves, one fresh process each, `HORNLAB_GPU_LOCK=refuse`:

```
.venv\Scripts\python.exe -m hornlab_search run --config examples/typologies/campaign_rev6_2026-12-12/mechanisms/ma_7b8c_<arm>.yaml --mode verify
.venv\Scripts\python.exe -m hornlab_search run --config examples/typologies/campaign_rev6_2026-12-12/mechanisms/ma_ffef_<arm>.yaml --mode verify
```

`<arm>` in {centre, pp, pm, mp, mm}. Charge to "Mechanisms on speaker parents" (§8.1, 4 h).
After the solves, the readout is per-plane mean/RMS + Re z + ripple + diagonal/detached-lobe flags
for each arm against its parent centre; the best H and V arms then get one installed `L_spk`
pairing before any lineage is opened (A.7 "the rest of the Science ceiling").

## Status

| item | status |
|---|---|
| M-A configs | 10 written, shape-check PASS, preflight seed-in-box PASS; depth confound stated |
| M-A solves | **NOT RUN** - GPU owned by Lane A; handed over |
| M-B configs at pinned dose | refused by the generator; kept in `science/refused/` |
| M-B solves | **CLOSED** by owner 2026-12-12 (geometry refusal at the pinned dose; no substitute) |
