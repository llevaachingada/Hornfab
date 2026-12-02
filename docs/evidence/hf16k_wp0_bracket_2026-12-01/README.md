# HF16K WP0 - bracket replay, identity audit and evidence corrections (2026-12-01 late)

Senior WP0 (2026-12-01): "Apply the original WP2a complex radial-mode bracket to Track C and all compatible controls
using stored complex responses. Compare all four phases at a01=0.2, with 0.5 and 1.0 as stress tests. Do not treat
alpha=+1 as equivalent to a01=0.2. Verify exact geometry, mesh, frequency, source-surface, angular-grid and
normalization identity before superposition."

Method is the unchanged WP2a one (`docs/evidence/hf16k_src_2026-12-01/analyze_wp2a.py`, now also used with
`--minus`): p(a01) = p0 + (a01 / 0.6967) * g, g = p(+1)(1+m) - p0, m = (2p0 - p+ - p-)/(p+ - p-). HYPOTHETICAL
excitation (KH-017/KH-018); not a measured driver property. [measured-here, superposition on stored responses]

## 1. Identity audit (WP0.3) - one real failure found

`verify_identity.py` -> `identity.json`. Checks, per pair: node count, frequency grid, H/V angle arrays, balloon
directions, mesh signature (nodes/triangles/area/format), generator block and response meta fields.

| arm | s0 run | alpha run | n_dof | mesh | geometry | freqs/angles | verdict |
|---|---|---|---|---|---|---|---|
| neutral `tb1_n` | 20261201T205748Z-d05e90 | 20261201T211355Z-aa1797 | 10974 = 10974 | equal | equal | identical | **superposable** |
| c2 `c2_p75h25` | 20261201T215300Z-28561b | 20261201T222051Z-abc46f | 10580 vs **10586** | **differs** | differs (1e-12 amp + parent_id) | identical | **NOT superposable** |
| p65 `c5_p65h25` | 20261201T222615Z-4e3f3e | 20261201T234759Z-42f08b | 10632 = 10632 | equal | equal | identical | **superposable** |
| p60h25 `c6_p60h25` | 20261201T234231Z-a2f35d | 20261202T005546Z-219b29 | 10717 = 10717 | equal | equal | identical | **superposable** |

Cause of the c2 failure: its "alpha arm" was an **independent builder rebuild** (`c5_p75h25_a`), not a copy of the
solved s0 config. The commanded geometry differs by 1e-12 deg in the pinch amplitude and a `parent_id` string, which is
enough for gmsh to produce a different mesh (10580 vs 10586 nodes). The WP2a subtraction is node-wise, so that pair was
never valid - the earlier handoff row 25 numbers are metric comparisons of two builds, not a superposition.
**Rule for every future bracket: copy the solved config and change only `solve.source_profile_alpha`.**

## 2. Normalisation and linearity (WP0.3) - confirmed on the Track C mesh

p65 alpha +1 / alpha -1 pair: **m = 0.432403** (p5-p95 0.43232-0.43248), median |Im m| 1.2e-5, n = 17195.
Predicted alpha -1 from alpha +1: max error **0.00045 dB (H) / 0.00034 dB (V)**. m is a property of the 36 mm source
disc, not of the horn, which is why the v04 fit (0.4324) transfers to a different mesh; this is now measured, not
assumed.

## 3. Bracket replay (WP0.1/WP0.2) - all four phases, a01 = 0.2 / 0.5 / 1.0

JSONs `wp2a_trackC_{neutral,p60h25,p65h25}.json`. Band ranges are the min-max over the four phases (0/90/180/270).

| arm | a01 | 4-8 kHz H | 8-10.7 kHz H | 12.7-16 kHz H | 12.7-16 kHz V | axis (dB re piston) |
|---|---|---|---|---|---|---|
| neutral (piston) | - | 66.8-79.3 | 51.5-65.3 | 41.3-50.7 | 42.8-51.2 | - |
| neutral | 0.2 | 66.8-79.3 | 48.8-65.4 | 38.5-59.7 | 37.9-60.2 | -1.5..+1.5 |
| neutral | 1.0 | - | - | 27.8-87.1 | 28.2-82.9 | -5.0..+6.0 |
| p60h25 (piston) | - | 66.3-84.7 | 78.9-85.8 | 51.8-59.6 | 36.6-58.7 | - |
| p60h25 | 0.2 | 66.2-84.7 | **78.5-86.9** | 43.0-64.3 | 35.3-66.5 | -1.7..+1.5 |
| p60h25 | 0.5 | - | - | 33.2-77.5 | 28.8-76.0 | -5.2..+3.3 |
| p60h25 | 1.0 | - | - | 26.8-93.1 | 16.0-113.5 | -14.5..+5.7 |
| p65 (piston) | - | 68.5-84.8 | 78.8-85.3 | 53.2-58.0 | 38.2-57.6 | - |
| p65 | 0.2 | **68.4-85.1** | **78.3-86.1** | **44.1-63.9** | **36.4-65.5** | -1.8..+1.5 |
| p65 | 0.5 | 68.4-85.3 | - | 37.0-76.0 | 30.8-77.1 | -5.4..+3.3 |
| p65 | 1.0 | - | - | 27.4-92.3 | 16.9-117.9 | -15.2..+5.8 |

Readings:
1. **4-10.7 kHz is bracket-insensitive at the standard a01 = 0.2** for both leads: 4-8 kHz H moves < 0.4 deg, 8-10.7 kHz
   H moves < 1.1 deg (p65: 78.8-85.3 -> 78.3-86.1). The provisional-finalist claim for that band is now attached to a
   proper four-phase bracket, not to alpha +1.
2. **12.7-16 kHz is not robust, but the earlier magnitude was a stress-test artefact.** At a01 = 0.2 p65's H range is
   44.1-63.9 (piston 53.2-58.0) and V is 36.4-65.5; at a01 = 1.0 it is 27.4-92.3 with axis -15 dB. So the top band
   carries a **+/-10 deg (a01 = 0.2)** uncertainty, not the 18 deg drop the alpha +1 arm implied.
3. **The leads differ from the neutral in where the bracket bites.** The neutral's 8-10.7 kHz H already spans
   48.8-65.4 under the bracket (its 51.5-65.3 piston range is narrow but low); the leads hold 78-86. The pinch does not
   merely re-centre that band, it makes it source-robust.
4. **Alpha +1 is a stress test, not a bracket** (a01 ~ 0.70). It is still useful: it shows where the design would break
   if exit-mode participation were three times the design assumption.

## 4. Corrections applied elsewhere
- `07_HANDOFF` row 25 (c2 "bracket"): marked invalid as a superposition; kept as a metric comparison only.
- `07_HANDOFF` row 30 (p65 "bracket"): relabelled a stress test; the standard a01 = 0.2 result is now in this note.
- `06_PRIMARY_REFERENCES.md`: the BLD table printed the convex-hull ratio under an `area/A0` header; corrected with both
  columns and a dated note (WP0.6, original CAD: H meridian contracts to 0.378 r0, area never dips below 0.972 A0,
  A/A_hull 0.876).

## 5. Limits
- Ideal piston + one radial J0 mode, no angular modes, no measured driver (WP4 territory).
- The neutral and p60 pairs use one alpha solve each (no alpha -1); m is the p65 fit, justified by the identical
  source disc and the 0.0005 dB linearity check.
- c2 cannot be bracketed without a fresh same-mesh pair; not requested - c2 is superseded by p65 and the cost buys no
  decision.
