# 01 - Research reconciliation: HF (8-16 kHz) source wavefront, quadratic-style throat, controlled diffraction (2026-12-01)

WP0 deliverable of the HF16K throat-mechanisms program (see `README.md`). Labels: **[measured]** data shown in the
source; **[construction]** geometry/math the source defines; **[claim]** assertion without shown data; **[simulation]**;
**[HornFab]** our own result (cite run/evidence); **[hypothesis]** ours, untested. Access levels follow
`docs/knowledge/RESEARCH_BASIS_SCHEMA_2026-12-01.md`.

## 1. Source table

| Source | What it gives us | Access (this pass) | Status |
|---|---|---|---|
| Behler & Makarski, *On the Velocity Distribution at the Interface of Horn Driver and Horn*, AES 116th Conv. (Berlin 2004) Paper 6097 | Scanned p/v profiles at 2" driver exits (B&C 750-8, BMS 4592, EV DH1A) at 5/10/15 kHz; modal duct basis eq. 4-5 | full_text_read (9 pp), local PDF `sources/` sha256 `b1773f1f...94be` | primary (author), convention paper, not peer-reviewed |
| Makarski, *Do Higher Order Modes at the Horn Driver's Mouth Contribute to the Sound Field of a Horn Loudspeaker?*, AES 117th Conv. (San Francisco 2004) Paper 6188 | Modal decomposition method; Lambda_mn power table; one-BEM-solve-per-mode superposition; tractrix vs conical 2" horn modal directivity | full_text_read (18 pp), sha256 `38900886...4671` | primary (author), convention paper |
| Makarski, *Tools for the Professional Development of Horn Loudspeakers*, Dr.-Ing. dissertation RWTH Aachen, oral exam 2006-04-20 (Logos Verlag 2006, ISBN 3-8325-1280-2) | Ch. 3 measured modal participation for 6 drivers; Ch. 4.3 which modes matter; Ch. 8.2.2 modal directivity of a real 1.4" driver/horn development | relevant_sections_read (TOC, abstract, pp. 35-40, 51, 118-123), sha256 `eaf4f85f...2c34` | primary (author), doctoral thesis (examined) |
| Hughes / Peavey, US6059069A *Loudspeaker waveguide design* (prio 1999-03-05, granted 2000-05-09) | "Quadratic Throat" construction | relevant_sections_read (Google Patents text; Eq. 1-4 are images, form not read) | primary (patent) |
| JBL Professional, *Progressive Transition waveguides* tech note (Vol. 1 No. 31) | PT construction claims | excerpt_seen (403 on jblpro.com; search snippets only) | marketing/tech note - claims only until read |
| Batik, at-horns.eu ATH300EX/S, Gen2, EXAR story pages | Controlled-diffraction experimental variant; ESP plug; EXAR extension-duct loading result | relevant_sections_read (fetched by a research sub-agent 2026-12-01) | primary (author, web) - designer narrative |
| Geddes (US7068805B2; forum) | Throat wavefront-mismatch -> HOM; diffraction slot -> HOM | excerpt_seen (secondary agent summary) | primary (author, forum) for claims; already registered `SRC-GEDDES-*` |
| Keele 1975 AES 1038; Henricksen & Ureda 1978 (Manta-Ray) | Classical CD with throat diffraction/flare-rate break | metadata/excerpt only this pass | historical primary; not re-read |
| Dodd / Oclee-Brown phase-plug line (registered `macdonald_oclee_brown_waveguide_line`) | Driver exit wavefront carries HOM set by phase-plug design | excerpt_seen | secondary for this program |

Gaps (named, not filled from memory): JBL PT tech note full text (PDF at goknight.com mirror is binary to WebFetch; open in a
browser); Keele 1975 full text; RWTH record 61507 landing page renders empty to automated fetch, so the identity
"thesis == record 61507" is **inferred** from the owner's link + upload, not observed.

## 2. Driver-exit wavefront: what is actually established (WP2 basis)

1. **[measured, 6097 Fig. 2-5; thesis Fig. 3.11-3.14]** Real compression-driver exits are not uniform pistons at HF. A
   2" B&C 750-8 shows piston-like motion at 5 kHz and an outer ring vibrating *in anti-phase* at 15 kHz; a BMS 4592 stays
   piston-like to 15 kHz. Each driver has a characteristic **transition frequency** above which higher-order modes (HOM)
   dominate the exit profile: **10-16 kHz for the 2" drivers measured** (thesis p. 40), and **~13 kHz / ~14 kHz for the
   two 1.4" drivers A/B** of the thesis development case (p. 119, Fig. 8.8).
2. **[measured, 6097 Fig. 5; thesis p. 35]** For non-extreme loads the exit profile is "more or less a property of the
   driver and is not influenced by the horn" (BMS 4592 in a flat baffle vs a spherical-wave horn: no significant change).
   Exception: "extreme" loads such as a short abruptly ending tube (thesis Fig. 3.12e-f, 3.13e-f: strong modal impedance
   resonances). **Consequence:** a driver-specific exit profile can be treated as a horn-independent source for smooth
   throats; a resonant constriction (WP4) is exactly the "extreme load" case where this assumption weakens.
3. **[construction + simulation, 6188 sec. 4-5; thesis sec. 4.3]** Modal basis = hard-walled circular duct
   Psi_mn = cos/sin(m phi) J_m(kappa_mn r). Each mode is solved as its own BEM right-hand side and fields superpose
   linearly (6188 eq. 65-66; thesis eq. 8.1). Makarski: for **round exits only the fundamental and the pure radial (0,n)
   modes matter for horn-geometry development**; angular modes produce asymmetric patterns that depend on driver rotation
   and are "only useful in very rare cases" (thesis p. 51). Measured: the (0,1) and (1,0) modes are the ones that matter
   in practice (6188 conclusion).
4. **[measured+simulated, thesis p. 119-122]** With measured modal profiles, simulated directivity of a 1.4" driver/horn
   follows the fundamental-mode result up to the transition frequency and is HOM-dominated above it; driver B shows a
   sharp dispersion peak at 14 kHz from a high-level (0,1) mode, and a dip at 14 kHz then +10 dB peak at 15 kHz on axis.
   Makarski: *"it is not useful to optimize the directivity above the transition frequency with respect to the
   fundamental mode directivity."* (thesis p. 121, under 15 words.)
5. **[measured, thesis p. 121]** A manufacturing asymmetry of the phase plug bent the vertical pattern by 3-5 deg at
   6-10 kHz: real drivers can carry asymmetric (m>=1) content even when nominally axisymmetric.

### 2a. Cut-on and power table for the HornFab 36 mm exit (computed here, c = 343 m/s, r0 = 18 mm)

Lambda_mn matches 6188 Table 3 (0.162 / 0.119 / 0.068 / 0.046) - this is the reference-table check of the formula.
P' = sqrt(1 - (f_c/f)^2) Lambda_mn = max power of a mode at equal amplitude, relative to the plane mode (6188 eq. 63).

| mode (m,n) | kappa r0 | f_cut kHz | Lambda | P' 12.7 kHz | P' 16 kHz | symmetry |
|---|---:|---:|---:|---:|---:|---|
| (1,0) | 1.841 | 5.58 | 0.119 | -9.7 dB | -9.5 dB | angular, needs half/full domain |
| (2,0) | 3.054 | 9.26 | 0.068 | -13.3 dB | -12.6 dB | angular; cos(2 phi) is quarter-compatible |
| **(0,1)** | 3.832 | **11.62** | 0.162 | -11.8 dB | -9.5 dB | **axisymmetric: quarter-symmetry compatible** |
| (3,0) | 4.201 | 12.74 | 0.046 | - | -15.5 dB | angular |
| (4,0),(1,1) | 5.32/5.33 | 16.1/16.2 | | - | - | above band |
| (0,2) | 7.016 | 21.3 | 0.090 | - | - | above band |

**Consequence for WP2 (HornFab hypothesis, labelled):** for a round 36 mm exit and a 4-16 kHz band, the physically
grounded excitation family is **piston + complex amplitude a01 x Psi01 on the unchanged source surface**, one extra RHS,
quarter-symmetric. Any HF directivity "gain" obtained only above ~11.6-14 kHz with a plane piston is not established for
a real HF1440; the HF1440's own transition frequency and (0,1) amplitude are **unknown** (no measured exit profile).

### 2b. Corrections this establishes in the repo
| Where | Says | Correction |
|---|---|---|
| `rx_freestanding_2026-11-28/19_HANDOFF...md` sec. 5 row "12-16 kHz"; `docs/evidence/v04_hthroat_2026-12-01/README.md` (~L65) | "JBL US6059069 ties the top-end limit to the phase-plug coupling" | US6059069 is **Peavey / C. E. Hughes II**, *Loudspeaker waveguide design*; it does **not** tie the top-end limit to the phase plug (verified text, sec. 3). The driver-limited top end is supported instead by Makarski/Behler (sec. 2 items 1, 4). |
| `docs/knowledge/sources.yaml` `SRC-MAKARSKI-61507` | year 2009, no local copy | thesis examined 2006-04-20, Logos 2006; local copy now exists (see record's access_observations) |
| A 2026-12-01 sub-agent summary | US6059069 title "System with Compression Driver in Wide-Angle Waveguide", inventor "Chris Hughes" | wrong; verified title/inventor above. Do not propagate. |

## 3. Continuous quadratic-style throat (WP3 basis)

**US6059069 [construction, verified text]:** per principal plane, a straight wall at the coverage half-angle theta_H /
theta_V, joined to the throat by a **circular arc of radius r_H / r_V** that is perpendicular to the throat entrance
(zero flare at the throat) and tangent to the straight wall; **both planes share one apex in the throat-entrance plane**
(claim 1). Corners transition through "elliptical corner portions" to the round entrance; claim 11 "truncated elliptical
cross section". "Quadratic" = area expansion with x^2, x and constant terms inside the arc region (Eq. 3; exact form is an
image, not read). **No** diagonal interpolation law, aspect-progression law or transition length is given.
[measured, 1/3-oct, same drivers] 0.875" example: H beamwidth about the same, V beamwidth closer to target; 2nd/3rd
harmonic lower. Large-throat example: more output and *narrower* H above 5 kHz - confounded by a smaller 1.6" entry, as
the patent itself says. [claim] no astigmatism, spherical one-parameter wave, common apparent origin.

**JBL PT [claim, snippets only]:** single continuous vector-spline surface from round throat to rectangular mouth, no
diffraction slot, 6-10 boundary curves. No construction equation or polar data obtained.

**HornFab reading [hypothesis]:** the transferable construction is (a) a per-plane circular-arc entry of chosen length
that starts at zero wall angle and becomes tangent to the parent's own wall at a join station, (b) a common or
deliberately offset apparent apex per plane, (c) an explicit diagonal interpolation law (which the patent does not give
- ours, to be labelled). Our parents (R-OSSE/OSSE) already start near-tangent to the axis, so a QT-style entry differs
from the parent mostly in **where the per-plane wall reaches its body angle and how H and V curvature differ**. A
variant must not be called "Quadratic Throat" unless the arc + common-apex construction is reproduced (R9 rename gate);
neutral name: `qt_style_entry`.

## 4. Controlled throat diffraction (WP4 basis)

- [construction] Keele 1975 / Henricksen-Ureda 1978: CD horns use an abrupt flare-rate change or narrow slot to
  re-launch the wave; measured CD in their passband (not re-read this pass).
- [measured, Batik ATH300EX page] An experimental variant **enhanced throat diffraction to flatten DI to 20 kHz** and
  produced **stronger reflection resonances**, reported as "surprisingly well-damped" with real drivers. Designer
  narrative; no data reproduced here.
- [claim, Geddes] a diffraction slot "by its very nature" creates HOM and lateral travelling waves - **contrary** prior.
- [measured, Makarski thesis Fig. 3.12-3.13] an abrupt short-tube load produces strong modal-impedance resonances at the
  driver exit - the physical risk a constriction carries, and the case where the horn-independent-source assumption fails.
- [HornFab] directional lane: an outward V channel near-cylindrical segment produced an **8.48 kHz neck mode** in every
  variant (`docs/knowledge/typologies/directional_sculpt_rx.md`); deep H waists (r13) produced side lobes and a 1.3 dB
  on-axis notch (`docs/evidence/v04_hthroat_2026-12-01/`); V5 true-waist is refused on H-major parents. ATH references
  never reduce section area below the throat (ATH doc 13 sec. 3): "contraction" language is wrong for ATH.

**Implication:** WP4 must measure resonance risk directly (impedance, on-axis narrowband, neck pressure trace) and
compare against the V-channel failure signature; a diffraction variant that only works because a neck mode moves energy
is a failure, not a mechanism.

## 5. What the repo already established at 8-16 kHz [HornFab]

Ideal uniform piston, 36 mm, nominal 2 deg exit; stored SPL per unit acceleration. P2 finalists (EPW6/EPW8 converged to
16 kHz, `docs/evidence/p2_v11_finalists_2026-12-01/README.md`): H beamwidth 4/8/16 kHz = q10 76/77/39, v04 77/71/40,
v03 76/71/40 deg; V 51/47/36, 54/48/39; DI 16 kHz ~17 dB; single clean main lobe. Gentle H waist on v04 lifted
6.3/8/10 kHz H to 81/81/60 deg and left 12.7/16 kHz at ~50/39 deg for every arm. V4 finite-arc: 2/15 cases pass G1+G3 at
10.1 kHz (+2.8/+4.9 deg vs E6), none pass all gates. No convergence ladder above 12 kHz on sculpted parents; E6 at
EPW6/16 kHz exceeds the 24k dof cap (HF16K tier proposal still un-adopted; half-model needed).

## 6. Program-level conclusions from WP0

1. **The 12.7-16 kHz part of the target lies at or above the expected transition frequency of a 1.4" driver** (13-14 kHz
   in the only 1.4" data we have). WP2 must therefore report results as *piston-model* and *modal-sensitivity* bands, and
   WP7 must not treat a plane-piston 16 kHz beamwidth as a verified product property.
2. **Source sensitivity is cheap to test correctly:** superposition of a Psi01 RHS on the existing source surface,
   quarter-symmetric, needs one extra RHS per frequency. **Resolved 2026-12-01:** the existing WP16
   `solve.source_profile_alpha` (fused CUDA, quarter symmetry allowed) applies J0(2.405 r/r0), whose zero-mean part is
   94.7 % Psi01; one alpha = +1 solve gives the full complex bracket by superposition (validated to 0.001 dB; results in
   `docs/evidence/hf16k_src_2026-12-01/`). Cap-curvature changes (S1/S2) are a *different* perturbation (boundary shape),
   reported separately as instructed (not yet run; see `04_HANDOFF_2026-12-01.md` step 6).
3. **QT/PT has no published measured HF-beamwidth advantage** in what we could read; it is a smoothness/astigmatism
   construction with a confounded large-throat comparison. Expect authority mainly on V/H aspect control and
   smoothness, not on 16 kHz width - a hypothesis to test, not a prior.
4. **Controlled diffraction has a measured resonance penalty** (Batik) and a theoretical HOM penalty (Geddes); our own
   lane shows a neck-mode failure signature. Screen with impedance + neck traces from the first batch.
