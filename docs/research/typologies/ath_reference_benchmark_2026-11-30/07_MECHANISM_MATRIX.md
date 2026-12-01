# WP1d — mechanism matrix: what we can and cannot represent

Read-only capability inventory of the pinned stack (`hornlab_mesher` 0.2.4 @ `55da4f46`, the
`hornlab_search` generator/knob layer) checked against the ATH mechanisms named in the source
spec. Numbers marked *measured* come from the parity runs in this lane; the rest are code facts
with file:line references. No production family, objective or weight is changed by this document.

| # | ATH mechanism | Our support | Evidence | Consequence |
|---|---|---|---|---|
| 1 | Azimuth-dependent wall angle / exponent / aspect as f(p) | **yes (mesher), partial (generators)** | `a,n,s` evaluated per azimuth (`profile_formulas.py:379-380,625-629`; `config_builder.py:326-328,881`); whitelist has no `sf`/`trwu` (`profile_common.py:43-59`). *Measured:* Tritonia's `a = 48.5 − 7cos(2p)^5 − 16sin(p)^12`, `n = 3.7`, `s = 0.7 + 0.2cos²p` reproduce Ath to RMS ≤0.016 mm, max ≤0.058 mm | Family-level knobs are numeric only, so a YAML design cannot pass an expression; `az_*`/`throat_hv_*` are folded in for **OSSE only**; R-OSSE gets no azimuth law; there is no `q(p)` knob at all |
| 2 | Integrated extended throat `s1/s2` | **accepted; equivalence partial** | *Measured:* `s1=1.14, s2=0.025` reproduces Ath's realised length (352.6 vs 260.0 mm with `s1=s2=0`). The lateral profile under the extension is **not yet shown equal** (see below) | Treat lateral parity under `s1/s2` as open; do not build CORE-like extension variants on the assumption of equality |
| 3 | Separate/curved throat adapter (`Throat.Ext.Ctrl`, cubic Bézier) | **no** | Refused by name (`config_parser.py:190`); only a straight conical `Throat.Ext` exists (`:716-718`) | Any curve-fitted adapter (Gen2 note, A07/A13 class) is outside our vocabulary; must be an imported surface |
| 4 | Directional slots (azimuth-localised relief) | **partial** | `Slot.Length` may vary with p (`config_builder.py:895-897`) but the slot is a constant-radius band — a flare-onset delay, not a carved pocket (`profile_formulas.py:384-385,523-544`). Row families (`throat_sculpt`, `directional_throat_v1..v5g`) implement relief in *separate grids*, not on the native OSSE surface | We can express "slot length varies by azimuth" but not "slot depth/window carved into the wall"; a mechanism arm must name which of the two it uses |
| 5 | Native mouth morph to rounded rectangle | **yes** | *Measured:* Tritonia `Morph.TargetShape 1 / FixedPart 0 / Rate 3 / CornerRadius 18` matches Ath to ≤0.06 mm across the horn | Morph mapping is validated for this corner/rate; the `corner = min(corner, hw, hh)` clamp (`profile_morph.py:391`) and target ≥ raw extent rule (`:467-498`) still need a stress case |
| 6 | Rolled/roundover mouth termination and rear shell | **no (native)** | `Mesh.Roundover`, `Mesh.RearShape ≠ 1`, `arcterm`, `ThroatSegments` all refused (`config_parser.py:195,205,541-548`). *Measured:* on CORE the lip raises the envelope from ≈591 × 407 mm (mouth plane) to 636 × 438 mm (widest) | A geometry difference of 45 mm in width and 31 mm in height on a D50 horn. Acoustic ports of rolled-lip designs cannot be native builds |
| 7 | Throat truncation (`trunc`) | **no** | Refused (`config_parser.py:206`); no knob, no generator | Truncated-parent/adapter constructions must be imported |
| 8 | Localised azimuth terms (`trwu`) | **no** | Absent from the evaluator and from the repo; the nearest equivalents are `az_fold_h/v` windowed `amp·|cos p|^m` terms (`families.py:126-129,175-178`) | Sheeple-style `trwu` scripts cannot be transcribed; only their effect can be approximated with fold windows |

## The `sf(...)` question, quantified

CORE's `a(p) = 5 + 35·sf(4,12,15,16,1,0.618,p) − 15cos(p)^10` ranges **23.4°–42.7°**. The pinned
importer cannot call `sf`, but it can evaluate cos/sin/pow series. Least-squares fits over
p ∈ [0°, 90°] (`tools/ath_benchmark/fit_core_law.py`):

| Model | max abs error | RMS |
|---|---|---|
| `c0 + c1·cos(2p)² + c2·cos(p)^10` | 8.44° | 3.96° |
| cos series, 4 harmonics | 2.27° | 0.84° |
| cos series, 8 harmonics | 0.72° | 0.26° |
| cos series, 12 harmonics | **0.23°** | 0.077° |

So `sf` is a **convenience gap, not a hard wall**: a 12-term series stays inside the legal
expression language at ≤0.23°. Whether the *meshed* surface then matches Ath is a separate test
and is not asserted here. The emitted derived script is
`CORE_2026/derived/core_fit12_wallonly.ath` (author coefficients unchanged; roundover/rear/NAC
omitted because they are refused).

That derived wall-only build succeeds (30 756 triangles, 15 380 vertices, 3 997 in the quarter
build) and reproduces the realised length. Its envelope (≈552 mm wide at the last section before
the lip) is narrower than CORE's device envelope, but the Ath figure includes the 42 mm roundover
and the rear construction that the reconstruction deliberately lacks — so this is **not** a
like-for-like aperture comparison and no parity claim is made. Extracting Ath's *horn wall only*
from its tagged surface (topological walk from the source-cap rim, excluding the lip/shell) is the
prerequisite for a real CORE parity number.

## What this means for the objective

`sf` and azimuth laws are not the blockers. The blockers are the **termination vocabulary**
(curved adapter, roundover/lip, rear shell, truncation) and the **carved-relief vocabulary**.
Those are exactly the mechanisms the source spec asked us to isolate, and they are all
geometry-construction features, not scoring features. Nothing here justifies a new objective term
or weight.

## Bounded next experiments (geometry only, CPU)

1. **Wall-only CORE parity.** Topological extraction of the Ath horn wall from the tagged surface;
   then compare the `core_fit12` build section-by-section. Success gate: the Tritonia gates
   (RMS ≤ 0.2 mm, max ≤ 0.5 mm).
2. **`s1/s2` lateral check.** Same plain OSSE with `s1/s2` on/off, section radii at 1–40 mm, on
   the *inner* surface only. This decides mechanism #2 before any acoustic arm uses it.
3. **Roundover geometry in our own family vocabulary.** A rolled-lip row kernel exists
   (`rolled_terminal_family`), but it is a separate grid and H-only. A geometry-only study can ask
   whether its lip profile can be expressed on the native OSSE surface; that is a generator-family
   change and needs `hornlab-generator-family` + owner approval.
4. **Slot law comparison.** Express CORE/Tritonia-X slot lengths with `Slot.Length(p)` and compare
   the resulting geometry to the published slot geometry; document the axes the constant-radius
   band cannot reproduce.
