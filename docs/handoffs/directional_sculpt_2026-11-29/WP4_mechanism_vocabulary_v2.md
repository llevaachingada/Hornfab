# WP4 — Mechanism vocabulary as a NEW kind `directional_throat_v2` (plan tickets T3/T4). CPU only, no git, no GPU. Round 2 (after WP2 is committed).

**Read first:**
- the owner brief §3 and §5 (`07_OWNER_PROGRAM_BRIEF_2026-11-29.md`);
- the plan §3 (term table, decision D-1);
- `hornlab_search/design/generators/_directional_throat_v1.py` and `directional_throat_family.py`. Both are **FROZEN**: CMA rows depend on their digest. Copy them; never edit them.

**Goal.** Add the brief's remaining sculpting mechanisms as named, C2, compact overlay terms. Each one records a **realized** descriptor. v1 behaviour stays reachable unchanged.

## New kernel `_directional_throat_v2.py`

The v1 terms come first, byte-identical arithmetic. Then add:

| Term | Mechanism | Definition | Realized descriptor |
|---|---|---|---|
| `h_waist.angular_width_deg` (default 45 = v1) | circumferential roundedness | H weight `1 − S(ψ/w)` | half-width angle at ≥ 50 % depth; circumferential curvature at the waist |
| `v_waist` | twofold V constriction: **STUDY-ONLY (owner D-1)** | the `h_waist` law mirrored to the V side | min r_V/r0. The family **refuses** `v_waist` unless the variant id starts with `STUDY_`; the builder enforces this. |
| `fourfold {amp_mm, rot_deg, width_deg, on_mm, peak_mm, end_mm}` | fourfold ridges, rotated 0/22.5/45° | `amp · Σ_k g(ψ − rot − 90k) · bump(z)`, mirrored | a4 of r(ψ) at the waist |
| `extent {class: throat\|mid\|body\|mouth}` | ridge extent | sets the bump end of `h_extension` to 0.15 / 0.5 / 0.8 / 0.95 × core depth | measured authority: last z where \|Δr\| ≥ 0.25 mm, ÷ depth |
| `area_match: true` | section area | per z, rescale the non-sculpted azimuths so A(z) = A_parent(z) | max \|A/A_parent − 1\| |

## Family and integration
- New family `directional_throat_v2_family.py`, kind `directional_throat_v2`, knobs `g_dt2_*`.
- Digest = own file + v2 kernel + the sculpt-v2 kernel.
- Register it by appending ONE entry to `family_registry._added()`.
- The lane builder gets `kernel: v1|v2` at spec top level (default v1 = unchanged bytes).

## Tests (`tests/test_directional_throat_v2.py`)
- Every new term is zero when off. With only v1 terms, v2 reproduces the legacy photo meshes and E6 bit-for-bit.
- Compactness (zero outside the windows).
- Area-match invariant to 1e-6.
- `v_waist` refused without `STUDY_`.
- The realized descriptors match hand-computed rows.
- `test_family_registry_and_directional_throat.py` updated **only** for the appended registry entry.

## Deliverables
- The files listed under WP4.
- One example wave YAML, `examples/typologies/directional_sculpt_throat_bank_2026-11-29/wave_vocab_pilot.yaml`. It holds ≤ 10 variants on the H_only parent: angular width 30/60, fourfold ±0.6 mm at rot 0/45, extent mid/body, area_match on/off on H_only, and one `STUDY_v_waist` arm. The orchestrator runs it through the wave loop.
