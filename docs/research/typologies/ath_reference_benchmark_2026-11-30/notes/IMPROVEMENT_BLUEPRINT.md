# WP9 — improvement blueprint for HornFab (evidence-ranked)

2026-12-01. Ranks the mechanisms by what the replication actually measured. Geometry evidence is
from the reference bank; acoustic value is **not** yet measured (GPU blocked), so acoustic claims
are marked as hypotheses. No production objective, weight or family is changed by this note.

## P1 — Integrated throat extension (`s1`/`s2`) as a first-class family knob

1. **Authentic reference**: Tritonia-S/F keep the mouth fixed while holding the throat small over
   32 mm (S) / 58 mm (F) of extra length; at z=40 mm the no-extension arm is 4.7×/5.3× the area.
2. **Our difference**: the pinned mesher evaluates `s1/s2`, and our dense parity matches Ath to
   RMS 0.04 mm (S) / 0.12 mm (F horn). But the family/YAML layer has no `s1/s2` keys, and the
   default-resolution lateral profile is off by up to 2.1 mm (S) / 1.2 mm (F).
3. **Measurable**: yes — realised length, A(z), rV(z), mouth unchanged.
4. **Acoustic**: hypothesis — lower loading resonance / smoother throat impedance; unmeasured.
5. **Seam**: `hornlab_search/design/generators/families.py` OSSE keyset; `config.py` mesh schema.
6. **New parameter**: yes, `s1`/`s2` (or a normalised `throat_ext_len`/`throat_ext_sharpness`).
7. **Tests**: `test_config_ext_throat.py` exists; add a parity regression on S/F geometry and a
   round-trip YAML→mesh test.
8. **Optimizer**: two well-identified dimensions (length, sharpness); bounded, low-order.
9. **Failure modes**: over-long extension collapses usable bandwidth; must not be confused with a
   rear chamber.
10. **Uncertainty**: exact `s1` semantics (the Ath log prints degrees) must be pinned before exposing.

## P2 — Azimuth-localised V slot / delayed V expansion (Tritonia-X)

1. **Authentic reference**: `Slot.Length = 20·sin(p)^4` narrows V persistently (rV 38.1 vs 51.1 mm
   at z=70; mouth 272 vs 316 mm), H unchanged; no section area decreases.
2. **Our difference**: `Slot.Length(p)` is accepted by the mesher but is a **constant-radius band**,
   not the author's V-localised delayed expansion; the family layer exposes only a scalar
   `slot_length_mm`. The X dense parity (RMS 0.019 mm) shows the mesher matches Ath's own slot once
   the expression is passed; the gap is at the YAML/family level.
3. **Measurable**: yes — ΔrV(z), Δmouth V, H unchanged.
4. **Acoustic**: hypothesis — V beamwidth/pattern control; unmeasured.
5. **Seam**: OSSE `Slot.Length` p-expression plumbing in `config_builder.py`; a directional-throat
   family already exists (`directional_throat_v2..v5g`).
6. **New parameter**: expose `slot_length` as a p-expression (or a small harmonic set), not a scalar.
7. **Tests**: extend `test_directional_throat_v*` with a V-narrowing regression and an H-invariance
   assertion.
8. **Optimizer**: a harmonic amplitude + window exponent; keep ≤2 dimensions.
9. **Failure modes**: a scalar slot cannot express the V-only effect; a carved pocket is a different
   mechanism and must not be conflated.
10. **Uncertainty**: whether Ath's slot is a delay or a persistent narrowing at the mouth — our data
    says persistent, but one author script is one data point.

## P3 — Full-domain asymmetry / richer odd-cosine harmonics (#488)

1. **Authentic reference**: the corrected #488 law has `+15cos(p) − 5cos³p`, so the +x and −x walls
   differ; the default Ath quarter run mirrors and **loses** this (RMS 17–19 mm vs our full build).
   Generated full-domain, it matches our mesher at RMS 0.30 mm (max 0.57) at default resolution.
2. **Our difference**: the family azlaw exposes only a single `az_a_cos_amp` odd term; a full
   asymmetric build is possible in the mesher but not as a documented family identity.
3. **Measurable**: yes — +x/−x radii, bbox asymmetry (native x −89.7…143.2 vs symmetric ±143.2).
4. **Acoustic**: hypothesis — asymmetric horizontal coverage; unmeasured.
5. **Seam**: `families.py` azlaw harmonics; `Mesh.Quadrants` handling in the build path.
6. **New parameter**: an odd-cosine harmonic set (2–3 terms), plus an explicit "full domain" flag.
7. **Tests**: a full-domain asymmetric parity test and a "quarter mirror is refused for odd terms"
   guard.
8. **Optimizer**: 2–3 harmonics; watch identifiability against the even terms.
9. **Failure modes**: silently mirroring an asymmetric design produces a plausible wrong horn.
10. **Uncertainty**: the author's intended symmetry is not stated; the full-domain run is the honest
    reading of the published expression.

## P4 — Enclosure fidelity (Tritonia-F/M)

1. **Authentic reference**: `Mesh.Enclosure` with `EdgeType`, `EdgeRadius`, `Front/BackResolution`.
2. **Our difference**: the horn wall matches (F RMS 0.12 / max 0.37; M RMS 0.08 / max 0.30), but the
   native enclosure surface differs from Ath's by up to 6.0 mm (F) / 5.7 mm (M) at the front/edge.
3. **Measurable**: yes — per-tag enclosure distance.
4. **Acoustic**: hypothesis — enclosure diffraction affects the low-mid pattern; unmeasured.
5. **Seam**: the mesher's enclosure builder (pinned package); do not reimplement.
6. **New parameter**: no new optimizer dimension; a construction fix.
7. **Tests**: an enclosure-only parity fixture with edge radius and front resolution.
8. **Optimizer**: none.
9. **Failure modes**: a wall-only model compared against a closed horn attributes enclosure
   diffraction to the angular law — the exact error the source spec warns about.
10. **Uncertainty**: whether the 6 mm is a V2025-07/08 difference or our mesher; the archived M mesh
    vs our Ath run is 0.22 mm, so it is our native enclosure, not Ath.

## P5 — Roundover / rear shell (ATH CORE)

1. **Authentic reference**: 42 mm mouth roundover, `RearShape 3`, `sf(...)` wall law; envelope
   636 × 438 mm vs 591 × 407 mm at the mouth plane.
2. **Our difference**: roundover, rear shell and `sf` are refused by the native path; a 12-term
   cosine series fits `sf` to ≤0.23° but the termination is still absent.
3. **Measurable**: yes — 45 mm width / 31 mm height envelope delta.
4. **Acoustic**: hypothesis — mouth diffraction/termination; unmeasured.
5. **Seam**: `config_parser.py` roundover/rear; `rolled_terminal_family` (H-only, separate grid).
6. **New parameter**: a roundover radius/turning angle and a rear-shell construction; not `sf`
   (already fittable).
7. **Tests**: a wall-only CORE parity after topological extraction; a roundover section fixture.
8. **Optimizer**: roundover radius + angle; 2 dimensions.
9. **Failure modes**: approximating CORE without the lip and rear and calling it CORE.
10. **Uncertainty**: the wall-only extraction is still the prerequisite for any CORE parity number.

## P6 — `trwu` localised windows (Sheeple)

1. **Authentic reference**: `trwu(window, width, order, p)` in `a`, `k`, `q`.
2. **Our difference**: parsed but not evaluable; nearest equivalent is `az_fold_h/v` windowed
   `amp·|cos p|^m`.
3. **Measurable**: only after an Ath surface is generated (Sheeple script parses, `trwu` fails in our
   evaluator).
4. **Acoustic**: hypothesis — localised pattern shaping.
5. **Seam**: `profile_common.py` whitelist / evaluator.
6. **New parameter**: a windowed localised term (or an explicit `trwu` implementation).
7. **Tests**: evaluate `trwu` against the documented function; a windowed-harmonic parity test.
8. **Optimizer**: window centre/width/order/amplitude; 3–4 dimensions, high collinearity risk.
9. **Failure modes**: inventing `trwu` semantics; fitting a window that is not the author's.
10. **Uncertainty**: the exact `trwu` definition is not in the repo.

## What NOT to do

- Do not add optimizer dimensions merely because Ath has a named setting.
- Do not treat a quarter-mirrored asymmetric run as the author's geometry.
- Do not compare a wall-only model acoustically against a closed horn.
- Do not rank J across objective versions or across different mounting/size conditions.
