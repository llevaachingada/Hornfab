# HF16K WP4 - exact radial modal basis and what the source model can represent (2026-12-02)

Senior WP4: "Develop the exact radial modal basis first, then investigate symmetry-compatible angular modes. Reuse pinned
solver infrastructure; do not build a replacement acoustic solver. Distinguish hypothetical source sensitivity from
measured driver-specific excitation. No universal HF1440 transition frequency, source curvature or exit angle may be
invented."

Tool: `modal_basis.py` (this folder) -> `modal_basis.json`. CPU only, linear acoustics in a rigid circular duct.

## 1. The basis (derived, not assumed)

Hard-wall circular duct: eigenfunctions `J0(j r/R)` with `J0'(j) = 0`, i.e. `j` a zero of `J1`. The plane mode is the
degenerate `j = 0` root. Cut-on `f = j c / (2 pi R)` with c = 343 m/s. Source radius R = 18 mm (36 mm interface):

| mode | j | cut-on at R = 18 mm |
|---|---|---|
| plane (0,0) | 0 | 0 |
| **(0,1) first radial HOM** | **3.831706** | **11 620.7 Hz** |
| (0,2) | 7.015587 | 21 276.8 Hz |
| (0,3) | 10.173468 | 30 854.0 Hz |
| (1,1) angular (antisymmetric) | 1.841184 | 5 583.5 Hz |
| (2,1) angular (symmetry-allowed) | 3.054237 | 9 262.1 Hz |

**The program's ">= 11.6 kHz is excitation-limited" boundary is therefore derived**: it is the (0,1) cut-on of the 36 mm
interface, 11 620.7 Hz. The next radial mode cuts on at 21.28 kHz, outside the 4-16 kHz band, so within the band only
the plane and (0,1) can propagate.

## 2. Projection of the WP16 drive profile

`v(r) = 1 + a J0(2.405 r/R)` (the pinned solver's `source_profile_alpha` shape), projected on the unit-norm basis with
the disk measure `(2/R^2) r dr`:

| quantity | value | checks |
|---|---|---|
| plane coefficient | **1.431755** | equals `1 + m` with `m = 2 J1(2.405)/2.405 = 0.431755` |
| (0,1) amplitude coefficient | 0.2806 | at a = 1 |
| zero-mean energy in (0,1) | **94.76 %** | matches the dossier's 94.7 % |
| zero-mean energy in (0,2) | 3.98 % | cut off in the band |
| reconstruction error (11 modes) | 2.4 % | the drive is not a duct eigenfunction, so the expansion is not rapid |

Two consequences:

1. **The fitted WP2a normalisation now has a closed form.** KH-030's fitted m = 0.432403 (0.43232-0.43248) is the disk
   average of J0(2.405 r/R): `2 J1(2.405)/2.405 = 0.431755`. The fit and the geometry agree to 0.15 %, which is a
   stronger identity than the earlier cross-mesh reproducibility.
2. **The bracket is (in effect) a single-mode bracket.** The WP16 profile puts 94.8 % of its zero-mean energy into the
   first radial HOM, and that is the only higher mode that propagates below 16 kHz. Adding (0,2) to the model would be
   inert in the band - there is nothing to gain from a wider radial basis at this interface radius.

**Normalisation caveat (do not conflate).** The bracket's `a01` is a *model coordinate* defined by
`p = p0 + (a01/0.6967) g`; the physical amplitude ratio of the (0,1) to the plane mode in the drive is 0.196 at
alpha = +1 by the projection above (0.2806 / 1.4318). The 0.6967 constant is the program's own calibration, not a
measured mode ratio, so "a01 = 0.2" must not be read as "20 % of the power in the first HOM". Read it as a coordinate
of the tested interpolation between the piston and the alpha = +1 waveform.

## 3. Angular modes and the solver

The quarter model has two mirror planes, so only **even** angular orders can exist; (1,1) is antisymmetric and excluded.
The (2,1) mode cuts on at 9.26 kHz at the source radius and would be symmetry-allowed, but **the pinned solver's source
is axisymmetric** (`source_profile_alpha` drives `1 + a J0(2.405 r/R)`, no azimuthal dependence). Representing an
angular mode therefore needs a pinned-solver change (a cos(2 phi) source term in the fork), not a config or a kernel
edit here. **This is a blocker, not a work item for the search layer.** Nothing angular was fabricated to work around it.

## 4. Local cut-ons at the realised sections (circular bound per axis)

Using each realised half-width as a circular bound (an elliptical duct lies between its two axes; this is a bound, not
an exact elliptical eigenvalue):

| section | half-width | (0,1) | (0,2) | (2,1) | (1,1) |
|---|---|---|---|---|---|
| p65 waist, H | 11.7 mm | **17.9 kHz** | 32.7 kHz | 14.3 kHz | 8.6 kHz |
| p65 waist, V | 33.4 mm | **6.26 kHz** | 11.47 kHz | 4.99 kHz | 3.01 kHz |
| early waist, H | 9.9 mm | 21.1 kHz | 38.7 kHz | 16.8 kHz | 10.2 kHz |
| early waist, V | 27.6 mm | **7.58 kHz** | 13.9 kHz | 6.04 kHz | 3.64 kHz |
| mouth, H | 183.5 mm | 1.14 kHz | 2.09 kHz | 0.91 kHz | 0.55 kHz |
| mouth, V | 165.0 mm | 1.27 kHz | 2.32 kHz | 1.01 kHz | 0.61 kHz |

Reading: the waist is a **plane-selective transverse filter** - in the V direction modes are above cut-on from ~6-8 kHz,
in H only from ~18-21 kHz. That is consistent with the observed cross-plane events living in V (KH-025) and with H
staying clean, and with the mouth supporting everything (so a mode launched at the waist propagates out).

**What this does not explain:** the early waist has *higher* cut-ons in both planes than the lead's waist, yet its
9.5-16 kHz structure is worse (KH-042). A pure local-section cut-on argument therefore does not account for the position
effect; the downstream flare/recovery is implicated. Recorded as the open part of WP4, not papered over.

## 5. Measured vs hypothetical

- The bracket is a **hypothetical excitation**: an ideal piston plus a chosen (0,1) participation. It is not a measured
  HF1440 property. The dossier already records that the HF1440's transition frequency and (0,1) amplitude are unknown
  (no measured exit profile: `01_RESEARCH_RECONCILIATION.md` sec. 4).
- The owner-supplied PDFs are present locally and gitignored: Behler & Makarski AES 116 paper 6097 (velocity distribution
  at the driver/horn interface), Makarski AES 117 paper 6188 (higher-order modes at the driver mouth), Makarski 2006
  dissertation. The literature index holds those two routes at **abstract/metadata level only**, so page-level claims
  must come from reading the local PDFs, not from the index.
- No HF1440-class measured data (exit profile, transition frequency, curvature) exists in the repository. Nothing was
  invented; a driver-specific bracket needs either the owner's measurement or a published profile for that driver.

## 6. Next WP4 steps (in order)
1. Read the local PDFs for the Behler/Makarski measurement method (probe type, radius, phase reference) and record the
   method with page numbers - only then can a measured profile be compared with the bracket.
2. Decide with the owner whether an angular (2,1) source term is worth a pinned-fork change; it is the only remaining
   symmetry-allowed degree of freedom the solver cannot express.
3. Do **not** widen the radial basis: (0,2) is cut off below 21 kHz at this interface radius.
