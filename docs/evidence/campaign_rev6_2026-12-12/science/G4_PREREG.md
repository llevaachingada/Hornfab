# G4 - joint v2p body + distributed H/V wall-shape corrections (prereg and CPU proof)

Lane B, 2026-12-12. New family; no GPU job started. Grounding follows
`hornlab-typology-research` (inventory + citation before code) and PROTOCOL §4a (new geometry
before more polishing). Files:

- `hornlab_search/design/generators/sculpted_rosse_dir_v2p_wall_family.py` (new module)
- `examples/typologies/campaign_rev6_2026-12-12/g4/g4_v2p_wall_seed.yaml` (search config)
- `tools/analysis/rev6_g4_wall_parity.py`, `science/G4_PARITY.json` (CPU parity receipt)

## Grounding and what is new

The body is the v2p hypothesis family around the published R-OSSE evaluator
(`docs/knowledge/typologies/sculpted_rosse_crowe.md`; FAMILY_LAWS; the kernel is
`geometry/_sculpted_rosse_v1.py` with `hornlab_mesher.profile_formulas`). The distributed wall
correction is **our construction** [inferred], not a published shape law; no published name is
claimed. This is a NEW feature, not a child of the leader: the correction shape (four smooth
stations, radial, separate H/V, searched with the body) has never been run.

It must not repeat these settled negatives:

| settled result | what was tested | how G4 differs |
|---|---|---|
| `docs/evidence/midbody_2026-12-01` | ONE C2 H-half wall-*angle* bulge on a FROZEN parent; the 1.26-1.6 kHz dip core was insensitive | G4 is a distributed radial correction at 4 stations, both H and V, searched **with** the body; no dip-core claim |
| `docs/evidence/sixh_night_2026-12-02` N2-N3 | mouth width 371->400 and mouth-lip/termination sharpening; both did not help (N3 degraded) | G4 is exactly zero at the mouth and the lip apex margin (20 mm); mouth W/H and the return are asserted unchanged |
| `docs/evidence/hf16k_entry_2026-12-01` | ONE throat-local V wall-angle dose on a frozen parent, with strong cross-plane trades | G4's first station is at 20 % of the forward wall, not the throat collar; H and V amplitudes are separate |

## Construction

For each azimuth phi (0 = H, pi/2 = V) on the forward branch, with `z_apex(phi)` the lip apex:

```
u(z)   = z / (z_apex - 20 mm)                  in [0, 1]
B(t)   = (1 - t^2)^3 for |t| < 1, else 0       C2 compact bump
b_k(u) = B((u - u_k) / 0.2)                    u_k = 0.2, 0.4, 0.6, 0.8
dr     = cos^2(phi) * sum_k g_wall_h{k} b_k(u) + sin^2(phi) * sum_k g_wall_v{k} b_k(u)   [mm]
r_new  = r_parent * (1 + dr / r_parent)        radial in the cross-section plane
```

- `B(0) = B(1) = 0` at every row, and the neighbouring bumps vanish at each station, so the knob
  `g_wall_h{k}` is the radial displacement at that station. The source ring (u = 0), the lip and
  the mouth (u >= 1) are untouched by construction and asserted after the build.
- The 3 mm outer shell is rebuilt by the normal offset of the corrected inner surface, so the wall
  thickness is preserved; `_check_surface` runs the same clearance/monotonicity guards.
- All 8 wall knobs zero returns the v2p parent **bit-for-bit** (short-circuit to the parent grid),
  which is the neutral-parity requirement. The zero-correction design is the leader
  `04d3561b8b20` exactly: mouth 479.169 x 317.080 mm, mesh depth 274.657 mm (archived
  479.17 x 317.08 x 274.66). The family identity is new (`design_hash f1361970b235`), so no score
  or recipe is reused.

## CPU proof (all run 2026-12-12, main checkout)

```
tools/analysis/rev6_g4_wall_parity.py
  parent meta: 479.1694 x 317.0800 x 271.843 (surface), clearance 11.868 mm
  zero parity inner: True   outer: True
  nonzero probe (+3 mm H at 0.4, -2 mm V at 0.6):
    mouth unchanged (both axes), source ring unchanged, mouth max equal [True, True]
    max |inner delta| 2.985 mm (H plane), 1.994 mm (V plane), 1670 changed samples
```

`tools/shape_check.py` (family registered in-process for the check only; A owns the registry line):
seed PASS 4462 dofs / 24000, mouth 479.169 x 317.080, depth 274.657, round coupling; nonzero probe
PASS 4484 dofs, depth 274.686, same mouth. `campaign_size_policy --config` exit 0.
`search_preflight --samples 64`: 63 valid / 1 invalid_geometry (98.4 %), seed in box, 21 free
dimensions after `search.links`. `run --dry-run`: OK, 4462 dofs of 24000, estimate 48 s/candidate.

## Search

- 13 v2p body knobs from the leader seed (`hyb_ab_fit.yaml` seed_params), with the body bounds of
  that run; `g_exponent` freed 3.6-5.0 and `g_tmax` 0.90-0.98 (the approved termination windows),
  so all 13 controls are searched.
- 8 wall amplitudes, `g_wall_{h,v}{1..4}` in **[-6, +6] mm**, linear, search true. The bound is a
  low-order correction (about 2.5 % of the wall radius); if it pins, widening it is a new identity,
  not a resume.
- `sigma0 0.075`, CMA, `budget 260` valid (~20 generations at the default population), max attempts
  820, `fitness: home_w1_v1`, Home steady brief.
- GPU estimate: 208 min plus cold start (TOOLCHAIN estimate, not a measurement of this design).

## Acceptance and stop

- The zero-correction control is the leader; the feature is credited only if the search's best
  W1/angle/wobble beats the leader at the same brief and mesh policy, with the wall amplitudes
  reported beside every row.
- If all eight wall amplitudes stay near zero, the distributed correction has no effect under this
  score - that is a result and closes this arm (rule 5's feature-screen exit).
- One 20-generation run is the first pass; a second segment is a decision, not automatic.
- No new objective, threshold or target. The one-constant-angle rule and the size policy are
  unchanged.

## Registry line Lane A must add

In `hornlab_search/design/generators/family_registry.py`, `_added()` (the tuple already used by all
four dispatch sites), append:

```
from . import sculpted_rosse_dir_v2p_wall_family
... + (sculpted_rosse_dir_v2p_wall_family,)
```

The module import belongs in the existing `_added()` import list. No other file changes are needed;
do not add the family to any digest-covered module.
