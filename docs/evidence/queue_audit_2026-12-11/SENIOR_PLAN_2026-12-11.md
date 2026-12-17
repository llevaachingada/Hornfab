# Senior plan - Home queue audit and next geometry/system work

Date: 2026-12-11. Status: **REVIEW-READY** after independent verification; corrections applied.
The report is for senior review, not launch authorization. Evidence base: `QUEUE_AUDIT_FINDINGS_2026-12-11.md` (per-run audit),
`docs/research/typologies/freeform_hybrid_portfolio_2026-12-11.md` (freeform geometry audit),
`READOUT_campaign_home_2026-12-11_r2.md`, `READOUT_campaign_home_2026-12-11_r3.md`,
`READOUT_freeform_hybrid_2026-12-11.md`, `docs/evidence/sys_block_2026-12-11/readout.md/readout.md`,
`docs/evidence/v12_diag_2026-12-11/readout.md`.

No launch authorization. Any new arm below is a proposal requiring a new config identity,
`campaign_size_policy`, `search_preflight`, `shape_check` and a not-yet-started night.

## 1. Executive summary

1. The queue is complete. Best verified horn: `4086770a3c43` (hyb_ba), **W1 1.8907, H 76.83,
   V 50.78, F 0.6289, J 1.9591**, 456.8 x 313.8 x 278.6 mm. The matched r2 v11 control still owns
   the best native J (1.8416); the W1 track improved from the r2 verify 2.376 to 1.8907; F is
   0.6289.
2. The win is a **geometry/basin** result, not an optimizer-budget result. `4086` uses the same
   `sculpted_rosse_dir_v2p` law as the r2 leader, with V-plane angle/apex-shift changes and a
   36.9 mm wider mouth (456.8 vs 419.9). The r2 narrow arms could not reach that width because
   their bounds capped at 420 mm. **Width alone is not sufficient**: the freeform osse seed was
   wider (513 mm) but much shallower (223 mm) with `k`≈1.05 and realized H 70.7; the biradial
   freeform seed was narrower (373-391 mm). The winner's body is deeper than the r2 leader's
   (278.6 vs 266.7 mm) with `k`≈3.2. The controlled pair is a local sensitivity around `4086`, not
   a reconstruction of the r2 arm; it must test width/aspect and the V package, and report a
   depth/throat-law proxy.
3. The true alternatives did not compete at compact seeds: Crowe-X 30-row watchdog F 2.738/W1 6.47,
   biradial 120 rows F 2.712/W1 6.53; both verify-refused (no W1-eligible). The freeform osse and
   biradial seeds realized H 70-73 / V 56-61, also outside the corridor. More budget on those
   seeds is not justified; re-seed first.
4. The system block is diagnostic, not a product claim: raw LR4 sum ripple 19.5-33.4 dB;
   vertical cancellation p90 3.3-6.8 dB; J8 computed no masked ripple; piston woofer; no measured
   driver/phase. It correctly returns no winner. A buildable two-way needs driver/phase/cabinet
   measurements before confidence.
5. Highest information per GPU hour: a **4-solve controlled geometry pair** (width 420 vs 456.78,
   aspect control, V-package control) before any 100-eval extension.
6. **The W1 winner is not an 80x50 system horn.** Stored response: H 78.4 deg, V 99.2 deg at
   896 Hz; the 50.78 V mean is a 1600-8000 plateau. A 900 Hz crossover therefore sits in a
   directivity step. Build confidence is none until measured drivers, cabinet, crossover/phase and
   a repeat build; the next geometry test must report V at the candidate crossover, not only W1.

## 2. Identity and integrity rules

- Brief `d5f27c726b67...`; objective v11; F (`home_w1_v1`) and native J are separate columns.
- Screen and verify are separate cohorts; F, J and W1 are never ranked against each other.
- Ideal-source, 10 m, `beat_cuda`; 23x45 balloon for screen, 29-frequency verify; A2/A4 are
  `COARSE_GRID` and cannot be used as a promotion key.
- No system claim from a standalone horn; no installed claim from free-space; raw and masked
  crossover values are reported separately; masked is a diagnostic.

## 3. What each night contributed

| Night | Verdict |
|---|---|
| r2 | Clean verification/control pass. Best W1 2.376; control J 1.8416; F/J trade-off; TuRBO tool bug fixed, CMA-ME seed-logging bug held. |
| system8 | Complete fixed-pose/system diagnostic; raw cancellation and polarity shown; no winner; path `readout.md/` defect. |
| v12diag | Bounded diagnostic; A2/A4 coarse; A1+A5 dominate; no promotion. |
| r3 | Crowe-X/biradial compact seeds failed the corridor; **hyb_ba won** at 1.8907 W1. |
| freeform | Both seeds 0 W1-eligible; H/V outside corridor; verifies refused. |
| r4 | Held; 3 x 249 n4xx + TuRBO is the rejected micro-variation spend. |

## 4. Geometry: the winning basin and the controlled test

Winner vs r2 leader (`4086` vs `d18619`):

| Knob | r2 `d18619` | `4086` | Effect |
|---|---:|---:|---|
| width | 419.91 | **456.78** | mouth/aspect; H RMS 2.20 -> 1.875 |
| height | 322.71 | 313.78 | aspect 1.301 -> 1.456 |
| angle_v | 25.80 | 24.75 | V mean 52.7 -> 50.78 |
| apex_shift_v | 0.76562 | 0.79458 | V return window |
| angle_d | 24.2497 | 23.8612 | -0.3885 |
| angle_h | 37.1615 | 36.9846 | -0.1768 |
| apex_radius | 0.41695 | 0.42512 | +0.00817 |
| apex_radius_v | 0.31364 | 0.31472 | +0.00108 |
| apex_shift | 0.76356 | 0.77939 | +0.01583 |
| k / q | 3.208/2.160 | 3.198/2.187 | small, not plausible primary |
| exponent / tmax | 4.8258/0.97703 | same | not the winner's lever |

The leading hypothesis is the **V-plane package**; the mouth width/aspect is the **enabler**.
The pair is a local sensitivity around `4086`, not an r2-arm reconstruction; the r2→winner causal
claim needs an r2-baseline clone (not run). It must isolate them:

1. `w456` = clone `4086`, all 12 other knobs exact.
2. `w420` = same clone, `g_width_mm=420.0` (confounds width/aspect deliberately).
3. `w420_h288.5` = same clone, width 420, height 288.5 (keeps aspect 1.456).
4. `v_r2` = same clone, `g_angle_v_deg=25.80`, `g_apex_shift_v=0.76562`, width 456.78.

Four budget-1 solves; `shape_check` each; same brief/objective/mesh/solve. Verify only if
|ΔW1| > 0.1 deg. This tells us whether 456 mm width is causal, aspect is causal, or the V package is
the real lever.

The research counterexample keeps this honest: the freeform osse seed was **wider** (513 mm) but
much shallower (223 mm) with `k`=1.05 and realized H 70.7. Width alone is not causal. Depth is not
a direct generator knob; `k`, `q`, exponent/tmax and the realized depth must be reported. Add an
optional fifth budget-1 control `k105` = clone `4086`, `g_k=1.05` (reports realized depth), to test
the freeform throat-law/depth direction; it is a control, not a winner candidate. The
`winner_basin_v1` k/q/exponent/tmax variation probes the same axis with more budget.

If the pair confirms, next identity **`winner_basin_v1`**: seed `4086`; fix angle_d/h, apex_r,
apex_r_v, k, q, H apex_shift; vary `g_width 420-470`, `g_height 300-330`, `g_angle_v 23.5-26.5`,
`g_apex_shift_v 0.76-0.82`, `g_exponent 4.2-5.2`, `g_tmax 0.93-0.99`; 100 valid, sigma0 0.08,
verify top 2. A budget-1 fixed control at exponent 4.2/tmax 0.92998 on the `4086` seed (not the
`hyb_ab` m=0.73496 seed) tests the section/termination lever without confounding placement.

`finish_start` is currently dead: the config parser reads it, but `resolve_grid:101` passes a fresh
`sculpt.Finish()` with zero amplitudes; `_inputs` parses and returns `start` but never uses it.
The default `start_arc` is 0.76, not zero, so a zero-finish parity test must specify zero
amplitudes with `start_arc=0.76`. Do **not** claim a termination study until a new
`sculpted_rosse_dir_v2p_finish_v1` module exists with a zero-finish byte-identical parity test,
a K1/K2 reference replay, digest/saved-recipe tests and mesh-clearance checks.

Freeform re-seed (only after a one-solve corridor check):
- osse: L 200, a_h 40.5, a_v 20.5, k 1.0, s 0.35, n 2.2, r_lip 18, wrap 110; predicted
  H ~75-80 / V ~45-50; bounds L 190-210, a_h 38.5-42, a_v 19-22.
- biradial: L 190, h_rm 190, v_rm 170, h_a 40.5, v_a 21.5, n 5; mouth 380x340; bounds L 180-195,
  h_rm 190-205, v_rm 160-180, h_a 38-41, v_a 20-23; `c>=0` checked at all corners.
- If the one-solve W1 means do not land inside 75-85/45-55, stop that line before a 40-eval run.

## 5. Literature grounding

Primary/author sources read for this plan (access levels are recorded in the table below):

- **Kolbrek, Horn Theory Pt 2 (2008):** directivity-control intercept `f_I = 25e6/(x * theta)`
  (x mm, theta deg). For this horn, H 456.8 mm / 80 deg gives **f_I,H = 684 Hz** (H has margin at
  900); V 313.8 mm / 50 deg gives **f_I,V = 1594 Hz**. The brief's V band starting at 1600 Hz
  matches the actual 313.8 mm mouth; the 390 mm envelope at 50 deg gives 1282 Hz, so the envelope is
  not the limiting dimension. A 50 deg V corridor at 900 Hz would need about 556 mm height (505 mm
  even for the 55 deg edge), outside the product box. The measured BEM V 99.2 deg at 896 Hz is the
  evidence; f_I is a scoped sphere-segment sizing heuristic, not a validated R-OSSE law and not a
  gate.
- **Batík, R-OSSE rev7:** the winner is the literature-aligned **free-standing truncated R-OSSE
  v2p body with an inert finish field; no termination claim**. Open Sound-SE is a half-space law
  and needs a baffle; the sanctioned but **not-yet-implemented** `mounting.aperture_blend_mm`
  (D-07, Phase 4.6 open) is not available. `osse_rollback` (Crowe-X) is a house hybrid, not a Crowe
  CAD replica. `finish_start` is inert in v2p; no termination claim is possible from these runs.
- **Keele 933 vs Kolbrek:** two scoped, contradictory mouth laws (Keele exponential reflection
  optimum; the 0.935 expression is abstract-only locally and was not verified). Neither is a CD
  gate. Keep `f_I` as a scoped sphere-segment sizing check, not a gate.
- **Keele biradial:** a two-radius family law (A≈0.9B, `W≈K/(A f)`) with no optimized 80x50
  evidence. The research packet recommends **re-bounding it as a new arm**; the compact seed
  failed the corridor. Keep as reference, not a closed structural claim: this seed did not hold
  75-85/45-55.
- **Geddes / mouth termination:** edge radius ~lambda/4 controls diffraction above that f; at
  900 Hz that is 95 mm, infeasible in 300 mm depth. A 12-24 mm lip/return is a >3 kHz device;
  low-frequency mouth reflection is unavoidable. The controlled geometry test should not expect a
  small return to fix 900-1600 Hz.
- **Optimisation:** adjoint/gradient horn-shape and 3D shape optimisation are scoped studies
  (simplified source, long runs; the local research cites a much larger design space, including a
  1,762-variable 3D horn). CMA-ME is an archive,
  not shape discovery; BO/TuRBO is only sensible in reduced dimension. No new objective/weights.
- **3D printing:** a 2025 JASA paper on sand-layer printed waveguides (abstract/DOI only locally)
  reports secondary transmission paths; no loudspeaker dimensional-tolerance standard was located
  in this pass. Measure the printed part; do not trust CAD.
- **Ports/cabinets:** port velocity/compression limits must be reconciled with the repo's **17 m/s**
  port cap and the selected driver; no universal 900 Hz box rule applies. Cabinet/baffle step is a
  measured design problem, not a scalar.

| Source | Access here | Supports | Limits |
|---|---|---|---|
| Kolbrek, Horn Theory Pt 2 (2008) | read via saved audit/research packet; PDF not re-fetched | `f_I=25e6/(x*theta)` sizing heuristic | sphere-segment CD, not R-OSSE; not a gate |
| Keele, Optimum Horn Mouth Size (AES 933) | abstract only locally | exponential mouth-reflection optimum | no CD/directivity; 0.935 expression not verified locally |
| Batík, R-OSSE rev7 (2022) | read via saved audit; PDF not re-fetched | free-standing folded parametric waveguide | no recommended return/tmax; nominal angle not a -6 dB guarantee |
| Geddes, waveguide/system papers | author papers | mouth edge radius ~lambda/4 | no measured threshold; 95 mm at 900 infeasible |
| 2025 JASA sand-layer printed waveguide (10.1121/10.0035803) | abstract/DOI only | secondary transmission in printed walls | no loudspeaker tolerance spec; no name-level mechanism claimed here |
| Udawalpola & Berggren 2008 (10.1002/nme.2132) | abstract/refs per research packet; verify | gradient/adjoint horn shape optimisation is scoped | axisymmetric/simplified source; no 3D non-axisymmetric 80x50 result |

Applicability and contrary evidence: `f_I` and the R-OSSE class are applicable as bounds/class
selection; the Keele/Crowe/non-CD material is not a universal Home law. The freeform osse seed's
larger mouth without depth/return is a direct counterexample to a width-only story. Do not resolve
the Keele/Kolbrek contradiction by picking one; report both scopes.

## 6. Buildable two-way system path

**Status.** The winner is a free-standing ideal-source shell; no mounted/cabinet solve exists for
this horn. The system8 cases are LEAD-500/420 and W1-2/3 only; every J8 row is fixed-pose,
`absolute_spl=false`, D-20; no winner. Raw is primary; masked is diagnostic. No measured two-way
exists in the repo.

**Bounded crossover window, not a prescription.** There is no stored acoustic f3. The only LF
bounds are Re z_throat >=0.2 at 513 Hz and >=0.5 at 795 (brief `z_min` 0.5; objective defaults
0.20/0.50); the measured 0.837 at 896 is above both. A 0.7 target at 896 is proposed, not stored. The stored system data
evaluates XO centres 700-1200 and E_level 700-1600; the 10in piston proxy is screening only to
about 0.7-1.5 kHz (ka≈2.9 at 1.5k), the 12in is not established. So 900 Hz is an anchor, not a
proven optimum. The horn
is H 78.4 / V 99.2 at 896; the 50.78 V mean is a 1600-8000 plateau. A 900 Hz crossover sits in a
directivity step; the honest choices are (a) accept and design a controlled forward lobe, (b) raise
the XO into the measured overlap (woofer breakup/beaming risk), or (c) change the system envelope
or target. This is a senior decision, not a score decision.

**Drivers/data required.** HF: model/exit/phase plug, impedance, measured complex FR on this horn,
H/V polar 700-1600, 2.83 V sensitivity, power/compression/distortion, minimum XO under the real
filter. LF: measured Re/Le, complex FR in the actual box, polar 300-1600, excursion/compression/
distortion, box/port tuning, port velocity/noise. Cabinet: net volume, port neck/flare/mouth
clearance, wall/bracing, edge radius, horn interface, support. System: relative acoustic centres/
phase, installed complex FR at the seat and off-axis, absolute SPL, repeatability. Missing today:
all measured items, the 10/12in cone depth/surround/cap, and any box-air/motor model.

**Cabinet/port/spacing.** First-pass envelope 470-510 W x 620-850 H x 300-420 D (the 456.8 mouth is
nearly as wide as the cabinet; the library 420 x 620 x 420 is too narrow). Vb/Fb/port from the
selected T/S via `bassbox` (35-115 L, 30-65 Hz, 45-170 cm2); seated-overhang pose; centre spacing
from mouth half-height 156.9 + cone/frame radius + 10 mm, d about 0.27-0.33 m. At 900 the point-
source vertical null oracle is 36-45 deg (800: 41-52; 1000: 32-39), not a prediction; system8's
other horns' -1 polarity resolved at -27.5 to -35 deg with 0.7-3.9 deg oracle offsets (the +1
cases are 2.5/5.0/80 deg or unresolved). The 2/3-lambda
centre-to-centre rule at 900 is 254 mm, smaller than a 314 mm horn plus woofer, so a controlled
forward lobe and measured delay are unavoidable.

**DSP/crossover.** Plausible in the current layer: LR2/LR4/LR8, per-driver gain, delay (+/-1.5 ms
contract default), polarity, two woofer PEQ bands (<=+3 dB). A real build needs independent HF/LF
EQ and protection HP, which `DspPoint` does not carry. 0.5 ms is 162 deg at 900; the 0.5 ms grid
cannot resolve the optimum (0.02 ms is about 6.5 deg). Actual coefficients, delay/polarity, null
depth/angle, acoustic slopes, absolute level and "LR4 is correct" cannot be claimed from
ideal-source data.

**Staged gates.**
- **S0 (today, CPU):** freeze identity; select 10in baseline + 1.4in driver from published data;
  define the measurement plan. No claim.
- **S1 geometry/CAD:** closed full-domain horn mesh (the quarter mesh is not a closed assembly),
  cabinet/port, seated pose/collision, print split; measure throat/mouth/wall on the print.
- **S2 measurement:** impedance, complex FR/phase, H/V polar, near-field woofer/port, 2.83 V
  sensitivity, distortion/compression, repeat.
- **S3 DSP fit:** LR2/4/8 + gain/delay/polarity/PEQ on measured branches; choose XO in the measured
  overlap; raw primary.
- **S4 gates:** G1 build/print dimensions+leak; G2 model-to-measurement within a **J4-style
  measurement repeat floor** (do not use J1 as an acoustic floor: it is an implementation check and
  makes no acoustic claim; J3 is deferred); G3 measured raw ripple/vertical null at the seat, no
  sparse claim; G4 absolute SPL/compression/excursion/port velocity; G5 installed polar/seat
  variation; G6 second-build repeat. Set numeric tolerances from the repeatability floor before
  the build.

**Falsifiers.** Measured 900-1600 horn pattern departs from BEM beyond repeat; a listening-window
null remains after delay/polarity/EQ or the best point sits at a range edge; HF driver cannot reach
target SPL at 900 without compression/distortion; port/box mode in 700-1600; sensitivity/excursion/
port limits below target; printed throat/mouth shifts loading/pattern; baffle diffraction step at
the mouth; a controlled 420-vs-457 pair shows the W1 gain is a 23x45 artifact.

**What the horn must provide beyond W1.** The mouth is about 1 lambda at 751 Hz H / 1093 Hz V; W1
scores H only 900-8000 and V only 1600-8000, so it misses the 700-900 overlap and the 99 deg V at
900. W1's load term is 900-5600 Re z>=0.5 only; it does not capture driver excursion/compression at
the XO. W1 assumes a uniform piston with no phase plug; it normalises to on-axis, so it cannot show
sensitivity; it has no baffle/cabinet or explicit lip/roundover termination model, so it cannot show
mounted pattern, baffle step or the termination design; free-standing mouth diffraction is in the
BEM. Geometry must supply a stable mouth termination, a round throat matching the
driver, loading through the chosen XO, controlled H/V coverage down to it, and an envelope that
lets the woofer sit at the spacing the crossover needs.

**Confidence.** Geometry/standalone W1: **medium-high within the 23x45/29-frequency ideal-source
model**; a dense 45x91 verify was not run. Loading (795/896 Hz):
medium-high (BEM throat impedance). Cabinet/port first pass: medium (T/S + bassbox; no box air/
motor). Crossover/DSP/phase: low (no measured phase, no admitted row). Absolute SPL/sensitivity/
headroom: low (unit-velocity fields, no measured driver). System acoustic merit/build confidence:
none until a measured two-way and a repeat build.

## 7. Ranked next experiments

1. **Controlled width/aspect/V pair** (4 core budget-1 solves + optional `k105` control, ~10 min +
   verify if needed) - highest information/hour; preflight shape + size policy; no search budget.
2. **`winner_basin_v1`** (100 valid, ~1.8 h) - only if the pair confirms.
3. **Freeform corridor re-seed** (1 seed solve + 40 valid, ~1.5 h per family) - only if the
   one-solve corridor check passes.
4. **Termination/feature study** - deferred until the finish module has parity/digest/reference
   tests.
5. **System measurement plan** - driver impedance/FR/phase, cabinet/port, polar, then DSP; no
   build claim before those.

## 8. What not to do

- Do not run r4's 3 x 249 n4xx block as-is; the width box that produced the winner is outside it.
- Do not spend more budget on the Crowe-X/biradial/freeform compact seeds; they are corridor
  refusals, not under-sampled winners.
- Do not treat V12-A, DI P3 doses, or system8 raw nulls as selection keys.
- Do not claim a termination/`finish_start` effect while the field is inert in the code.
- Do not call the 456.8 mm design a product winner; it is one verified ideal-source design under
  one brief, with no driver, cabinet, crossover or build evidence yet.

## 9. Decisions requested from the senior review

1. Approve or reject the controlled 4-solve pair as the next GPU spend.
2. Approve or reject `winner_basin_v1` conditional on the pair.
3. Choose the freeform order: osse corridor re-seed first, biradial first, or defer both.
4. Set the system evidence bar for a 3D-printed prototype: driver measurements, cabinet/port,
   crossover/DSP and validation gates.
5. Confirm r4 stays held.
