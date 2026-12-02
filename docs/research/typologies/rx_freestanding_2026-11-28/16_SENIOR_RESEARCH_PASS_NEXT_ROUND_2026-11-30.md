# Senior research pass: how to improve the next round (score and audio characteristics), 2026-11-30 21:40 EST

Scope: the two live horns of this program - (1) the **large reference** FAV-010 v2p `mrnp01` (80x50 size5 brief,
J 3.907 EPW8 / 3.897 EPW12, midrange narrowing removed) and (2) the **compact home horn** (brief B, 400x340x250,
best y02 J 5.594 at 371x344, best in-box z04 5.711 at 371x330). Evidence is in doc 13 sections 9-10; plan rules in doc 14.
Preference order of sources: peer-reviewed journals (JASA, JAES, SIAM, SMO, IJNME) > AES convention / IOA proceedings
> patents / white papers > forums. Paywalled items are marked "abstract only" - do not claim details beyond that.

## 1. What the literature says that matters for us

| # | source (type) | finding | consequence for this program |
|---|---|---|---|
| L1 | Udawalpola & Berggren, *Optimization of an acoustic horn with respect to efficiency and directivity*, IJNME 2007/08 ([doi 10.1002/nme.2132](https://zendy.io/title/10.1002/nme.2132); [Umea report](https://webapps.cs.umu.se/uminf/reports/2010/001/part1.pdf)) - peer-reviewed | Optimizing for transmission efficiency (low back-reflection into the throat) also yields directivity that varies less with frequency at LF; explicitly forcing uniform directivity costs substantial efficiency. | Our J mixes `load` (efficiency proxy) with coverage/CD terms. Expect a genuine trade-off front, not a single optimum: report `load` and CD terms separately for every candidate; when two rows tie on J, prefer the better-loaded one (efficiency also smooths LF directivity). The compact gap to FAV-010 is mostly `load` (1.7-2.5 vs 1.14): attack it with throat/flare (R-OSSE k, q, throat region), not with mouth width. |
| L2 | Holland, Fahy & Morfey, *Prediction and measurement of the one-parameter behaviour of horns*, JAES 39(5) 1991 ([AES](https://www.aes.org/e-lib/browse.cfm?elib=5981); [ISVR](https://eprints.soton.ac.uk/426286)) - peer-reviewed | Webster's 1-parameter model predicts throat impedance well only when the true (curved) wavefront shape is used. | Throat impedance is governed by wavefront area growth near the throat; our R-OSSE `k` (throat expansion) and the 8-42 mm collar set it. Use the stored `z_throat` (real part) curve as the loading diagnostic, not only the scalar `load` term. |
| L3 | Newell & Holland, *Do all mid-range horn loudspeakers have a recognisable characteristic sound?*, Reproduced Sound 6 (IOA) 1990 ([IOA pdf](https://www.ioa.org.uk/system/files/publications/PR%20NEWELL%20KR%20HOLLAND%20DO%20ALL%20MIDRANGE%20HORN%20LOUDSPEAKERS%20HAVE%20A%20RECOGNISABLE%20CHARACTERISTIC%20SOUND.pdf)); Holland, Fahy & Newell, axisymmetric horns for studio monitors (IOA) - proceedings | The "horn sound" comes from mouth-termination reflections in long horns (comb filtering); for monitors keep midrange horns <= ~340 mm long and free of flare discontinuities; short horns sound closer to direct radiators. | Supports the compact track (depth 220-250 mm) and smooth rolled terminations. Add a REPORT-ONLY reflection metric: throat reflection coefficient |Gamma(f)| and impedance ripple, via the existing `metrics/reflection.py::reflection_result` (plane-mode caveat in doc 03 sec 2C). The v2f "staggered rim" variants that worsened J likely added a termination discontinuity - consistent with L3. |
| L4 | Geddes, *Acoustic waveguide theory*, JAES 1989 (+ "revisited" follow-up) ([AES 6998](https://aes.org/publications/elibrary-page/?id=6998)) - peer-reviewed, abstract only here; US 7068805 | Webster's equation is insufficient for directivity; exact waveguide (OS) solutions; HOM generated at discontinuities; mouth treatment outside the OS equations. | Keep the throat-to-body join C1/C2 smooth (already: collar smootherstep; check the 2 deg source tangent). Treat the mouth/rollback as a separately optimized element (what v2p does). |
| L5 | Keele, AES 1038 (1975); Kolbrek, *Horn Theory* (audioXpress 2008) - repo `RETURNED_LIP_CD_BACKBONE_WEB_REPORT_2026-11-25.md` | Midrange narrowing just above the mouth intercept; fix = secondary mouth flare; mouth size rule K/(theta f). | CONFIRMED tonight on FAV-010: H-only earlier rollback = secondary flare, waistband removed (64 -> 76-80 deg), J -0.17 (mesh-robust). |
| L6 | Henricksen & Ureda, *The Manta-Ray horns*, JAES 26(9) 1978 - abstract only | Non-radial walls avoid waistbanding; tall non-radial mouth; mouth flare. | Our compact H dip (66-68 at 1.37-1.76 kHz) responded to H opening angle (38.5) and not to the lip: it is a wall-angle/flare problem (non-radial, i.e. curvature along the H meridian) rather than mouth diffraction. Next lever: H-meridian curvature in mid-body (see 3.3). |
| L7 | Kasolis, Wadbro & Berggren, *Fixed-mesh curvature-parameterized shape optimization of an acoustic horn*, Struct. Multidisc. Optim. 2012 ([pdf](https://people.cs.umu.se/martinb/downloads/Papers/KaWaBe12M.pdf)) - peer-reviewed | Curvature (angle-per-segment) parameterization gives smooth, well-conditioned horn shapes for optimization. | If we add residual shape freedom on top of R-OSSE, parameterize it as smooth curvature/angle modes along the meridian (not vertex offsets) - matches repo guidance (cd_backbone research: angle-space variables). |
| L8 | Schmidt, Wadbro & Berggren, *Large-scale three-dimensional acoustic horn optimization*, SIAM J. Sci. Comput. 38(6) B917-B940, 2016 ([pdf](https://people.cs.umu.se/martinb/downloads/Papers/ScWaBe16.pdf)) - peer-reviewed | Adjoint-gradient 3D optimization with ~1.8k shape variables for transmission efficiency of a midrange horn. | Our low-dim CMA is appropriate for screening; very-high-DOF refinement needs gradients (not available in BEAT). Keep DOF low and physical; use residual modes sparingly. |
| L9 | (authors not verified here) *Shape optimization of acoustic horns using the multimodal method*, JASA EL 147(4) EL326, 2020 ([PubMed 32359259](https://www.ncbi.nlm.nih.gov/m/pubmed/32359259)); Gu & You, *Multimodal-based shape optimization of rectangular horns for improved radiation efficiency and directivity control*, JASA 2025 - peer-reviewed, abstract only | Multimodal models capture mode coupling at section changes; the 2025 paper optimizes RECTANGULAR horns for constant H and V coverage over a wide band, explicitly including the finite mounting enclosure, prototype measurements agree. | (a) Constant H and V coverage in a rectangular-ish horn is achievable by shape optimization - supports keeping the section exponent and diagonal free. (b) The enclosure changes directivity: our free-standing horn + cabinet must be evaluated together before product claims (repo `docs/evidence/horn_over_cabinet_2026-11-22/`, `hornlab_search/system/`). |
| L10 | Olive, *A multiple regression model for predicting loudspeaker preference using objective measurements*, AES 116th (2004) ([AES 12794](https://aes2.org/publications/elibrary-page/?id=12794)); Toole, *Sound Reproduction* (book) - convention paper + book | Preference is predicted from smoothness (narrow-band deviation) of on-axis / listening-window responses and the smoothness/slope of predicted in-room response and sound-power/early-reflection DI. | "Smooth DI" matters perceptually more than any single beamwidth number: waistbands and pinch/rebounds create DI bumps that colour early reflections. Add REPORT-ONLY spinorama-style checks (`metrics/spinorama.py`: listening window, SPDI) to every candidate; use them as tie-breaks and as an independent validation of J. |
| L11 | Two-way lobing (textbook; e.g. acoustic lobing summaries) + the repo system lane | Vertical lobing at crossover depends on centre spacing, driver directivity and crossover slope/delay. | The owner's argument for 60 deg V is correct in principle but must be tested as a SYSTEM: horn p_v (stored complex) + woofer model + LR4 at a candidate XO, using `hornlab_search/system/{piston,dsp,combine}.py` (piston = screening benchmark only; phase-once rule). Compare A vs B and compact heights by summed vertical response +/-15 deg, not by standalone V width. |

## 2. Diagnosis of our two horns in light of the above

1. **FAV-010 mrnp01** is now limited by: V narrowing to ~47 deg at 1.7 kHz (slight pinch left), HF H 73-77 deg (fine), loading
   1.14 (good). Its remaining J is mainly CD terms + flat. Further gains are small; it is a good *reference*, not the product.
2. **Compact y02/z04**: (a) loading (`load` 1.7-2.5; lfp50 ~880 Hz vs 785) - L1/L2 say throat-region expansion, not mouth;
   (b) H 66-71 deg at 1.37-1.76 kHz - a mid-body wall-angle effect (L6), not mouth diffraction (lip changes failed); (c)
   `dislope`/`cd_di_std` inflated partly by the onset-blind scoring (doc 15; median 0.57 J on compact rows); (d) V 56-60 above
   1.8 kHz is inside B's 50-70 corridor - good.

## 3. Recommended next round (ordered; each item names its mechanism and observable)

### 3.1 Compact loading (L1, L2) - GPU, small
- One-factor batch from y02 on throat-region knobs only: `g_k` 3.3/3.9 (k 3.0 was worse; probe the other side), `g_q` 2.0
  (done: 5.716 ~ neutral) skip, `g_tmax` (night 7), and if available a **throat extension** (R-OSSE `throatExtAngle`/ext
  length exist in `profile_formulas` but are not exposed in v2 -> new family version `v2x` with an exact-reproduction test
  at zero extension). Observable: `load`, lfp20/lfp50, z_re curve 500-1500 Hz; acceptance: load down without H/V regression.
- Expect a trade with directivity uniformity (L1); report both.

### 3.2 Compact H mid-band (L6, L7) - GPU, small
- y02 showed H opening angle is the lever. Test angle_h 39.5 / 40 combined with **angle_d** small moves (+/-1.5 deg) and the
  section exponent (night 7). If the dip persists, the next structural step is an **H-meridian mid-body curvature mode**
  (a smooth bump in opening angle between 30-70 % of the profile, Kasolis-style angle parameterization) as a new family
  version - only with tests and an exact-zero-mode reproduction test.

### 3.3 Termination quality as audio characteristic (L3, L4) - CPU first
- For FAV-010, mrnp01, y02, z04: compute |Gamma(f)| / impedance ripple (`metrics/reflection.py`) and on-axis ripple
  (`rip`). Check whether mrnp01's earlier H rollback reduced or increased termination reflection. Report only.

### 3.4 Perceptual validation (L10) - CPU
- Listening window and SPDI from stored H/V cuts (`metrics/spinorama.py`) for the same rows; narrow-band deviation of LW over
  700-8000 Hz; DI smoothness. A candidate whose J improves but whose LW/SPDI roughness worsens is "hold", not "candidate".

### 3.5 Two-way system screen (L9, L11) - CPU, report-only
- With the system lane: horn complex p_v (stored response.npz) for z04/y02/mrnp01 + an ideal 12 in and 10 in piston (screening
  only) at centre spacing = horn H/2 + woofer radius + 20 mm, LR4 at 1.2 / 1.5 kHz with delay alignment; summed vertical
  -6 dB width and ripple at +/-10/20 deg, 0.8-2.5 kHz. This tests the owner's A-vs-B rationale directly and tells whether a
  shorter horn (330 vs 344) materially helps lobing. No product claim (piston + no cabinet); cabinet via the horn-over-cabinet
  route later (L9b).

### 3.6 Scoring (doc 15) - owner decision
- The onset-aware DI/NACC option (O1) is supported by L10 (DI smoothness matters where pattern is controlled) and by our
  audit; it would stop penalizing compact horns for physics below their V onset.

### 3.7 HF tier for the R-OSSE family (W7.2) - CPU tool + GPU
- Extend the HF export to `sculpted_rosse_dir_v2/v2p` grids (new tool or flag; E6 bank route untouched), then ladder+sweep
  4-12 kHz for mrnp01, FAV-010, z04, y02 with FAV-010 as the parent control (gate thresholds frozen as in
  `directional_wave_gate`; a different parent requires a new dated gate version).

## 4. What NOT to do (evidence-based)
- Do not widen the mouth or deepen the horn to fix 1-2 kHz problems in the compact horn (L5 scope; L3 colouration; size policy).
- Do not add rim discontinuities (v2f refuted; L3/L4).
- Do not chase standalone 50 deg V at 1 kHz (owner; L11 system view).
- Do not add high-DOF free-form shape freedom without gradients/regularization (L7/L8); prefer 1-2 smooth physical modes.

## 5. First report-only check (3.4, CPU, 21:35) - spinorama-style smoothness, 700-8000 Hz
| design | LW rms dev about log-linear fit (dB) | SPDI std (dB) | SPDI slope (dB/decade) | DI range (dB) |
|---|---|---|---|---|
| FAV-010 | 1.33 | 0.28 | 1.79 | 11.2-12.9 |
| mrnp01 | 1.35 | 0.28 | 2.20 | 10.5-12.9 |
| compact y00 (s98 best) | 1.32 | 0.38 | 3.71 | 8.5-13.6 |
| compact y02 (aH 38.5) | 1.48 | 0.36 | 3.62 | 8.4-13.0 |
| compact z04 (in-box) | 1.52 | 0.37 | 3.79 | 8.3-13.0 |
Reading: mrnp01's waistband fix costs no LW/SPDI smoothness (DI ~0.7 dB lower at 700 Hz = intended widening). Compact horns
show the expected rising DI (~3.7 dB/dec; small mouth + V widening below the onset). y02/z04 gain J with a slightly rougher
listening window (+0.15-0.2 dB rms) -> "hold" on that criterion until a narrow-band (1/6-oct NBD) check confirms or not.
Method is a proxy (H/V cuts, no full CTA-2034 spin): never quote these as spinorama results.
