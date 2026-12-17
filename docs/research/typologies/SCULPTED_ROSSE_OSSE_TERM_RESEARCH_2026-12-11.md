# Sculpted R-OSSE with OS-SE termination term — typology research dossier (Rev 5.5)

Status: **prepared composition, not registered.** The construction is a HornFab hypothesis
fusing the sculpted directional R-OSSE v2p body with the OS-SE rollout termination term,
per plane. `hornlab_search/` code was NOT edited (night freeze 2026-12-11); the working
prototype lives in `scratch/scientific_ai_rev5_5_2026-12-11/01_composition/compose_roll_terminator.py`
and builds on the pinned kernel read-only. Registration (`family_registry.py` + tests) is
the follow-up once the queue is idle. Nothing in this dossier has acoustic evidence yet.

## Source table (9b.0 style)

| Source | What it gives us | Status |
|---|---|---|
| Batík, *OS-SE Waveguide* (2020), at-horns.eu | term (sL/q)(1−(1−(qz/L)^n)^(1/n)); s = termination amount, n = onset/gradualness, q truncation; §5 permits per-azimuth parameters; §6 rolled free-space termination | primary (author) |
| Batík, *R-OSSE rev7* (2022) | v2p's native body law; analytic free-space termination premise | primary (author) |
| Geddes, US 7,068,805 B2 | mouth-termination radius as a claim; junction slope/curvature continuity intent | primary (patent) |
| Keele AES 1038 (1975) | secondary flare over the last third of a CD body; junction-radius choice; H/V intercept ratio | primary (preprint) |
| Kolbrek, *Horn Theory* pt.1 (2008) | mouth ripple kr_m guidance; class-scoped mouth-area optimum | secondary, cross-check |
| Hipperson/Hargreaves/Cox, Forum Acusticum 2026 (JAX-BEM) | measured: smooth edge termination "contributes the most" to directivity gains; large flare at 45°, sharper at H/V | secondary, peer-reviewed |
| Tritonia-X/M rev2 authenticated scripts | author practice: per-plane Term.s (0.9/0.7), Term.n (3.7/4.7), q 0.995/0.992 | primary (author) |
| HornFab `termination_overlay_2026-11-20` | measured counter-case: a terminal C-return raised ripple 0.029→0.159 | measured (local) |
| HornFab `rows_bb_v1` evidence (2026-11-25) | last-30% law blending works and is C1-gated; J 8.121→5.407 | measured (local) |

Key [inferred-from-source] facts: at fixed (L, s, q) the term saturates at sL/q at z=L
(set by s), while n locates where area is added. `n` must stay ≥ 2 for superellipse-domain
semantics (OS-SE §4); HornFab's archived Crowe `g_n ∈ [1.8, 3.2]` straddles this — do not
narrow-gap n < 2 under this family name. No source defines a per-plane roll-onset fraction
on a variable-aspect horn (absence stated; this construction is therefore labelled ours).

## Construction (composition "v2p-osse-term")

Native v2p per-azimuth meridian radius ρ(φ, t), t ∈ [0, tmax], forward branch; fused:

    Δr(φ, t) = g(τ) · (s(φ) · L_φ / q) · (1 − (1 − (q·t)^n)^(1/n))
    s(φ) = s_H cos²φ + s_V sin²φ,   g(τ) = 6τ⁵ − 15τ⁴ + 10τ³ (τ over [onset, tmax])

- `q = 0.996` shared; `n ∈ [2.0, 3.2]`; `s_H, s_V ∈ [0.03, 0.15]` (correction-layer
  semantics: on the v2p body the aperture is already set, so the term is a deliberate
  mouth-region growth, NOT the dominant mouth-size driver as in `osse_rollback` rows;
  different meaning than the Crowe `g_s` range [0.2,0.45] — never transfer ranges).
- `onset ∈ [0.4, 0.8]` of the meridian; C2 gate preserves the throat and pre-onset body
  byte-for-byte and matches Batík's junction-continuity requirement.
- L uses the single nominal forward length (repo convention: one L_mm for all azimuths).
- Preserved parents: leader 04d3561b8b20 geometry (fixed 13 v2p knobs), quarter 49×96,
  3 mm wall, driver 18 mm / 2°.

## Checkable properties (prototype smoke, 2026-12-11, exit 0)

1. Term/gate identically zero at t=0 and before onset (throat region untouched).
2. Mouth radial growth = s(φ)·L/q × realized term at tmax (H +8.68 mm / V +5.21 mm at
   s 0.10/0.06, n=2.4, onset=0.5, station-fraction semantics).
3. Apex axial station preserved (max |z| unchanged).
4. Every azimuth's meridian keeps a single peak after the splice.
5. Finite surface; C2 gate at the junction (zero 1st/2nd derivative).

Predeclared acoustic tests when registered+solved (same brief/mesh/solve as the v2p
leader's arm 20261210T081511Z-screen-cb8e6f): raising one plane's s must monotonicize
that plane's 2–4 kHz width response and reduce its on-axis ripple vs the raw-truncated
parent without migrating the mean W1 angle; falsified if the targeted plane's W1 wobble
worsens beyond noise.

## Validation & registration plan

1. Exact parametric-t handling inside the kernel (prototype uses station fractions).
2. Family module `sculpted_rosse_dir_v2p_osse_term` chaining v2p digests (template:
   `v2p_midbody_family.py` digest chaining), neutral `s=0` parity test.
3. `family_registry.py` four-tuple append + `tests/test_family_registry_and_directional_throat.py`
   pin update + own family test; preflight envelope; brief stays home twin.
4. Only then screens; verify-tier promotion per staged rules.
