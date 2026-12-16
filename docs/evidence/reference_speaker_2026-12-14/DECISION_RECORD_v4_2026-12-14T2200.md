# HornFab compact two-way: acoustic decision record

**Version 4, 14 December 2026 (after the owner direction of 21:38 ET).** Acoustics lead (Claude). CPU work only: no solve, queue, Git, purchase or fabrication. Earlier versions: [v1](DECISION_RECORD_v1_2026-12-14T2045.md), [v2](DECISION_RECORD_v2_2026-12-14T2145.md), [v3](DECISION_RECORD_v3_2026-12-14T2215.md). Reviews applied in v3: `docs/handoffs/INSTALLED_SYSTEM_ACOUSTICS_INDEPENDENT_REVIEW_2026-12-14.md` and the owner size addendum `docs/handoffs/INSTALLED_SYSTEM_SIZE_POLICY_OWNER_ADDENDUM_2026-12-14.md`, which wins on size.

- **Coordination:** `docs/coordination/installed_system/ACOUSTICS.md`
- **Requests:** `docs/coordination/installed_system/REQUESTS/ACOUSTICS_*.md`

**Goal:** a compact, affordable active two-way for home stereo, with DSP and an external subwoofer around 80 Hz. The HF1440, Crowe-X and the 420 x 620 x 420 mm 12-inch box are methodological references, not product choices.

**Labels**

| Label | Meaning |
|---|---|
| [solved] | Stored BEM fields |
| [estimate] | Solved field translated, with its validation |
| [similarity] | Solved horn read at another scale |
| [lumped] | Lumped box model |
| [archive] | Statistics over stored solves |
| [maker] | Manufacturer page |
| [assumed] | Assumption |

## A. Shortlist of complete speakers worth building, and the smallest experiments that separate them

Every row is a complete active two-way with DSP and an external subwoofer handed off near 80 Hz. Sizes are assembled envelopes [estimate: horn on a bass-reflex box, horn width governs]. Acoustic quality is reported apart from size. Nothing here is a product selection; the owner chooses.

| Id | Concept | Woofer / box | Horn (W x H x D mm) | HF driver | Woofer-horn crossover [solved/estimate] | Assembled W x H x D | Evidence | Main open risk |
|---|---|---|---|---|---|---|---|---|
| **S1** | Ten, proven installed | 10-inch, ~28-35 L reflex | `dd78be3866b6` 452 x 304 x 261; 2.45 / 2.13 deg | 1.4-inch class, 36 mm exit (driver open) | **800 LR4 and 850 LR4 robust, support-gated** (worst corner 5.05 / 5.40 dB) | ~452 x 775 x 320 | Best installed 10-inch evidence | HF above 8 kHz never solved (R7) |
| **S2** | Twelve, widest steadiness | 12-inch, ~40-45 L reflex | `e914a2d42736` 466 x 311 x 286 or `cc281ea5e199` 457 wide; 1.8 deg | 1.4-inch class | 800 LR4 robust (e914, 5.75 dB) | ~466 x 870 x 400 | Installed 12-inch; best standalone constancy; most headroom | **Fails 8-12.7 kHz** (H 48 deg at 12.7 kHz): needs the exit/source answer (R5) |
| **S3** | Compact one-inch | 10-inch, ~28 L reflex | `4f95` scaled, 400 x 308 x 286 [similarity]; 3.4 / 3.1 deg | 1-inch: PRV D290Py-B (US$70 [Components]), BMS 4550 / 4552ND | ~900-1000 Hz, not yet installed | ~400 x 780 x 320 | Only arm that holds 76-81 deg to 12.7 kHz | Throat loading low at 900 Hz (Re z 0.25); 1-inch distortion at 900 Hz (R2 + measured data) |
| **S4** | Compact steady | 10-inch, ~28 L reflex | `f9e06f122c15` 400 x 324 x 255 (2.8 deg) or `c9c87b86c8b7` 368 wide (4.1 / 3.2 deg) | 1.4-inch class | not installed | ~400 x 795 x 320 | Standalone only. 2.8-4 deg is inside the "potentially excellent" range (section 2.4) | No HF or installed data (R7, R6) |
| **S5** | Eight, high crossover | 8-inch, ~15-20 L reflex | ≤14 in: `b8675f98dee6` 348 x 344 x 253 (4.2 / 4.0 deg) | 1-inch rated 1.3-2.5 kHz minimum (wider, cheaper choice) | ~1.2-1.6 kHz, where an 8-inch's width approaches the horn's | ~350 x 700 x 280 | None beyond horn level | 8-inch records incomplete; no matched horn at the higher crossover |
| Ref | Measurement rig, not a product | 12-inch, 420 x 620 x 420 | `7432736f593c` Crowe-X 511 wide, R1 pose | HF1440-class (not assumed to be a 2 deg driver) | R1 estimate: robust 800 LR2 | rig | R1 frozen prediction | R1 solve pending |

**What separates them, cheapest first** (all GPU work is Engineering's to schedule):

| Experiment | Separates | Cost |
|---|---|---|
| **R7** one-band HF pass (8-12.7 kHz) for `dd78`, `f9e06f12`, `c9c87b86`, `b8675f98`, `cc281ea5` | S1 / S4 / S5 against the 12.7 kHz owner gate | ~3-4 GPU-min |
| **R5** source 2 x 2 at 36 mm | Whether S2's HF failure is fixable by exit wall (geometry) or needs a measured driver wavefront | ~4 GPU-min |
| **R2** Stage A | Whether S3 is real at 900-1000 Hz (loading, width) | ≤15 GPU-min, approved, held |
| **R6** compact 28 L 10-inch installed control | S1 and S4 in their real box, instead of the 420 x 620 x 420 rig | ~8 GPU-min, needs the builder's box |
| **R1** placement validation | Whether CPU translation screening can be trusted for overhang placement of any shortlist horn | ~8 GPU-min |
| Public PWT data + fixture (section 3.5) | Which affordable driver for S1-S4 | No GPU; Components data, then a print |

**My reading today, not a selection:** S1 is the most evidenced complete speaker. S2 buys headroom and the steadiest midrange, but only if R5 shows its top octave can be fixed. S3 is the only arm with evidence of holding angle to 12.7 kHz. S4 is the compact bet once the 3-5 deg finding (section 2.4) is accepted. S5 is the most compact and stays a CPU counterfactual until the 8-inch records exist.

## 0b. What changed in version 4 (owner direction, 21:38 ET)

1. **Shortlist first** (section A).
2. **Robust crossover search finished and support-gated** (section 1.2): 16 / 5 / 2 / 1 of 33 cases are robust at 800 / 850 / 900 / 950 Hz; the corrected gate (`installed_support_gate_v2`) keeps all 24 as supported passes. Flush spacing is not hopeless at 800 Hz, as v3 implied.
3. **Directivity diminishing returns** (section 2.4): below about 3 deg RMS, extra constancy buys almost nothing measurable in reflected sound; between 3 and 5 deg, abrupt steps and pinches predict off-axis coloration better than RMS does. A proposed diminishing-return function is given. No frozen contract is changed.
4. **Subwoofer handoff** modelled as a complex sum (section 5.1). A box whose natural F3 is above 80 Hz is not rejected.
5. **Driver modelling ladder** from plane-wave-tube data to two-port load correction (section 3.5).
6. **Stale statements corrected:** v2's "8-inch rejected" and "≥ 340 mm mouth height" are struck in section 0; section 4.2 is no longer conditional on R1.

## 0a. What changed in version 3 (independent review and owner size addendum)

**Size is a preference, not a gate.** This record no longer uses any dimension to exclude a horn, woofer or architecture. Width bands below are for reporting only.

Withdrawn or corrected from v2:

| v2 claim | Status in v3 | Why |
|---|---|---|
| "Stored horns need ≥ 338 mm height at 1.6 kHz" used as a sizing rule | **Withdrawn as a rule** | The script pooled frequency rows, used H angles for both planes, did not test sustained band constancy or loading, and a 5th percentile of a selected sample is not a minimum. Replaced by a horn-level size view (section 2.1). The 541 / 398 mm·kHz figures remain loose priors only |
| 8-inch rejected | **Withdrawn** | Not tested. Kept as a CPU counterfactual (section 2.3) |
| Ranked 10-inch shortlist with a 440 x 340 horn as default | **Replaced by a size portfolio** | The owner decides product size from evidence |
| Robust selection: 6/33 at 800 Hz, 0 at 900 | **Superseded by robust v2 (section 1.2)** | v1 used a cancellation prefilter that could discard valid settings, a coarse tolerance check, gain only ±2 dB, and nominal-only seat/ripple checks |
| `compact_boxes.py` "with the 80 Hz high-pass" | **Corrected** | The high-pass was never applied; the numbers are natural responses. The 80 Hz handoff is an acoustic sum (D-ENG-02) and is not modelled here |
| Source caps differ in area "by under 1 %" | **Corrected** | 1.6 %. Normalise volume velocity in the comparison |
| E1 conditional on R1 shadowing | **Withdrawn** | R4 (half-span route and neutral control) proceeds independently. R1 only informs which same-pose arm is worth solving |
| Protection "≥ 0.7 x rated minimum, never below the maker figure" | **Corrected** | Contradictory. Use the maker's load and slope conditions, the measured impedance, a limiter, and a stepped level test. 47 uF is an RC estimate at nominal 8 ohm; 10 W is not a safety guarantee |

## 0. What changed in version 2

1. **Crossover passes are knife-edge (section 1.2).** The guarded rule's nominal optimum fails in almost every case when the delay moves by 0.05 ms. A pass/fail count without a tolerance check is not a design result. *(v4: a robust setting chosen for tolerance exists in 16 of 33 cases at 800 Hz; see 1.2.)*
2. ~~Horn height is set by where vertical control must start... stored horns need a mouth of about 340 mm or more.~~ **Withdrawn in v3 (section 0a): not a minimum.**
3. ~~Product shortlist: 10-inch first... The 8-inch is rejected under the current brief.~~ **Withdrawn: replaced by the portfolio (section 2.3) and the shortlist (section A); the 8-inch stays open.**
4. **Source experiment (section 3):** a 2 x 2 at 36 mm that separates wall start angle from source curvature. It needs 2 new solves; the other 2 corners are already solved.
5. **Asymmetric geometry (section 4):** trimming the lower-lip curl buys modest packaging, and only with overhang. The first controlled experiment is tied to the R1 shadowing result. Explicit half-span geometry needs an Engineering route.

## 1. Installed evaluation: R1 and evaluator rules

### 1.1 R1 placement solve: status

Requested in `REQUESTS/ACOUSTICS_2026-12-14T2045_R1-R3_placement_stageA.md`. **Not solved yet.** The GPU is running Queue 2. The prediction stays frozen: `data/pose_prediction_frozen.csv`, sha256 `eeb348d0e25b645c11fb7881e3b35c86f1c01ea7692229fbecf8ab333293a37b`. Pose, clearances and decision thresholds are in v1 section 5.

When the fields arrive I will report, in this order:

1. **Same DSP before and after:** fixed 900 Hz and the control's frozen-constrained setting applied to the posed fields.
2. **Equal-budget refits:** the same grid and the same four rules on both, plus the robust rule from 1.2.
3. **Signed responses:** vertical cuts ±10/20/30/40/60 deg and horizontal ±30/60 deg; worst supported nulls; raw cancellation; on-axis ±1/2 octave.
4. **Window and reflections:** listening-window mean and spread, and the reflection-region floor.
5. **Horn:** H and V widths, and throat loading. Re z must be unchanged, or the pose has altered the source.
6. **Shadowing:** woofer field change, posed against control, rms over ±20 deg at 700-1200 Hz. Over 1 dB means the horn shadows or scatters the woofer.
7. **Prediction error:** horn-field rms against the estimate, and SYS-18 drop against the frozen prediction.

It cannot separate height from depth. The model decomposition stays labelled as model.

### 1.2 Crossover selection: reconciled and stress-tested

All rows use the same 33 solved cases, 51 frequencies, angles and delay grid (±0.65 ms in 0.05 ms steps). Gains -2/0/+2 dB; slopes LR2/LR4/LR8. Data: `data/reconcile_4rules.txt`, `data/guarded.txt`, `data/robustness_official.txt`, `data/robust_select.txt`.

| Rule | 800 Hz pass | 900 Hz pass | 1000 Hz pass |
|---|---|---|---|
| Fixed in-phase (historical) | 2 | 1 | 0 |
| Frozen constrained, lowest L_spk (the old "1/37") | 22 | 1 | 0 |
| Window-first (the "12/33") | 30 | 12 | 0 |
| Guarded: pass ±20 deg, then lowest L_spk | 31 | 19 | 2 |
| Guarded, still passing with delay ±0.05 ms | **1** | **0** | - |
| Guarded, still passing with horn gain ±0.5 dB | 18 | 7 | - |
| **Robust v1** (cancellation prefilter, gain ±2) | 6 | 0 | 0 |
| *R1 pose estimate (7432, 103 mm lower, 80 mm forward), robust v1* | *pass, LR2, L_spk 2.35, worst corner 5.9 dB* | *pass, LR8 only, worst 5.4 dB* | *fail (best worst corner 6.7 dB)* |

**Robust v2, final (v4)** [`scripts/robust_v2.py`, `data/robust_v2.txt|csv`, per-case grids `data/robust_v2_grid/`]. No prefilter. Exhaustive grid per case: fc 800-1200 Hz in 50 Hz steps, LR2/LR4/LR8, horn gain -4..+4 dB in 1 dB steps, delay ±0.65 ms in 0.05 ms steps about the phase-delay estimate. Every setting passing seated ≥ -3 dB, ripple ≤ 3 dB and official SYS-18 (±20 deg) is re-tested at 25 tolerance points (delay ±0.05 ms x gain ±0.5 dB, all gates at every point), then refined at 0.01 ms / 0.25 dB.

| fc (Hz) | 800 | 850 | 900 | 950 | 1000 | 1050 | 1100-1200 |
|---|---|---|---|---|---|---|---|
| Cases with any nominal pass | 32 | 32 | 28 | 8 | 3 | 2 | 0 |
| **Robust cases (of 33)** | **16** | **5** | **2** | **1** | 0 | 0 | 0 |
| 10-inch / 12-inch robust | 6 of 8 / 10 of 25 | 4 / 1 | 0 / 2 | 0 / 1 | - | - | - |
| Slopes of robust picks | 14 LR4, 2 LR8 | 1 LR4, 4 LR8 | 2 LR8 | 1 LR8 | - | - | - |
| Median worst-corner SYS-18 drop | 5.75 dB | 5.40 | 5.10 | 5.38 | - | - | - |
| Median L_spk of picks | 3.12 | 3.42 | 4.07 | 4.13 | - | - | - |
| Picks at the ±4 dB gain edge | 1 | 0 | 1 | 1 | - | - | - |

**Support-gate reconciliation** [`scripts/robust_v2_gated.py`, `data/robust_v2_gated.txt|csv`]. robust_v2 accepted on the raw SYS-18 status. Engineering's corrected gate (`installed_support_gate_v2`, wired in `alignment_study.sys18_with_gate`) was applied to every nominal row and every tolerance point of the 24 robust pairs, with the same refinement. **Result: 24 of 24 remain PASS with support `SUPPORTED`; 0 of 502 nominal rows demoted.** The robust table therefore stands as **coverage-qualified supported passes**: no dip found in the sampled band and directions, not proof about unsampled ones. Under the v1 gate policy none could pass (the defect reported in `REQUESTS/ACOUSTICS_2026-12-14T2140_support_gate_never_passes.md`). Selected delays are now stored in the gated CSV.

Reading: the margin is thin everywhere (median worst corner 5.1-5.8 dB against a 6 dB limit). Above 850 Hz robustness depends on LR8 in 4 of 4 cases and on gains up to +4.5 dB. The 10-inch cases are robust more often at 800-850 Hz (10 of 16 case-frequency pairs from 8 cases) than the 12-inch ones (11 of 50 pairs from 25 cases), consistent with the 10-inch's wider vertical pattern at crossover. These are **mathematical optimisation results on ideal-source fields**, not hardware readiness (section 5).

Stress tests of the guarded rule:
- **Sparse angles:** choosing on 5 deg vertical samples instead of 2.5 deg changed nothing at 800 or 900 Hz.
- **Held-out frequencies:** choosing on half the frequencies then judging on all kept 24 of 31 passes at 800 Hz and 16 of 19 at 900 Hz, so frequency sampling carries some overfit.
- **Tolerance:** the decisive weakness. The guarded optimum sits at a median 5.8 dB against the 6 dB limit, and 0.05 ms is about 16 deg of phase at 900 Hz. Real drivers, DSP and the acoustic centres won't hold it.

Conclusions:
1. **The 1 / 12 / 19 differences come from the selection rule, not the data.**
2. **An honest installed verdict must be tolerance-robust.** Required margin: delay ±0.05 ms, gain ±0.5 dB [assumed: within what two measured prototypes typically differ by]. Report the worst case across that band.
3. **LR8 dependence:** at 900 Hz, 11 of the 19 guarded passes need LR8. Without LR8, 8 pass.
4. **Search boundaries:** most guarded picks sit at the +2 dB gain edge: 23 of 31 at 800 Hz and 13 of 19 at 900 Hz. The optimum is not bracketed. Widen gain to ±4 dB before calling a case infeasible or optimal.
5. **Idealised source:** cases differ in horn and pose but share an ideal uniform cap. A real driver's phase can shift the acoustic centre by tens of microseconds [assumed; to measure], about the same as the tolerance that breaks passes. So measured driver phase is needed before any pass becomes a hardware claim.
6. **Robust selection:** ~~v1: 6 of 33 at 800 Hz, none at 900~~ (prefilter artefact). **v2 (gated): 16 of 33 at 800 Hz, 5 at 850, 2 at 900, 1 at 950, none at 1000 Hz or above.** The frozen R1 pose estimate passes robustly at 800 Hz with LR2, and R1 tests whether lowering widens that.
7. **Support gate:** v1 could not return PASS (reported). Engineering's v2 policy reports coverage-qualified passes; applied above with no demotions.
8. **The deeper cause is geometric.** At 344-368 mm centre spacing a ±20 deg vertical window near 900 Hz sits close to the first interference null whatever the DSP, which is why robustness collapses above 850 Hz. Lower spacing (pose or smaller vertical extent) is the lever for crossing higher; R1 tests it.

### 1.3 Acceptance criteria for Engineering, claim by claim

| Claim | Requires |
|---|---|
| "Installed result reproduces" | Same mesh sha, grid id (51-point for reference work), frame origin, source basis and drive units. Rebuilt control sha must match the stored one |
| "Placement improves the window" | Both arms solved. Same-DSP comparison plus equal-budget refit. Improvement still present at the worst tolerance corner. Woofer-field change reported. No attribution to one coordinate if two moved |
| "Crossover setting passes" | Official SYS-18 at ±20 deg on a real filtered sum with the support gate, at all 9 tolerance corners. Seated ≥ -3 dB, ripple ≤ 3 dB. LR order stated. Margin to 6 dB reported |
| "Translation estimate is good enough to preselect" | On solved pairs: horn-field rms ≤ 1 dB / 10 deg, SYS-18 drop error ≤ 1.5 dB, woofer-field change ≤ 1 dB. Separately for flush and overhanging poses |
| "Geometry change helps" | Same pose and DSP first, then equal-budget refit. Neutral control solved on the same route. Packaging gain reported separately |
| "Driver X works" | Measured complex response and impedance on the fixture (section 3.4), at the chosen crossover and above |
| Never acceptable | Free-delay L_spk as a selection. A historical fitted delay exported as a DSP setting. Absence of support read as PASS. Ranking across different grids, distances or source bases |

## 2. Size and system portfolio

### 2.1 Size against acoustic quality [archive, horn level; `data/size_portfolio.txt`, `data/size_pareto.csv`]

**Method:**
- **Unit:** one physical horn, identified by design hash and its stored solved size. Verify tier is preferred, then the denser grid.
- **Population:** 69,853 responses; 48,186 valid under W1 Home; **10,145 unique horns** with stored mesh size. The 34,420 hashes without stored size are not in this view, a real gap.
- **Acoustic-only metrics, no size term:** angle-window miss, worst-plane W1 RMS (900 Hz-8 kHz H, 1.6-8 kHz V), minimum Re z from 900 Hz to 5.6 kHz.

**Best result inside both angle windows, by width limit:**

| Width ≤ | Best worst-plane RMS | Horns in window | With min Re z ≥ 0.5 |
|---|---|---|---|
| 330 mm | 6.81 deg | 7 | 6.81 |
| 355.6 mm (14 in) | 4.19 | 221 | 4.19 |
| 381 mm (15 in) | 4.05 | 288 | 4.05 |
| 406 mm (16 in) | 2.77 | 514 | 2.77 |
| 432 mm | 2.33 | 988 | 2.33 |
| 457 mm (18 in) | 1.88 | 1,411 | 1.88 |
| 508 mm | 1.79 | 2,214 | 1.79 |

**Within one family** (`sculpted_rosse_dir_v2p`, 1,351 in-window horns), best RMS by band:

| ≤14 in | 14-15 in | 15-16 in | 16-18 in | >18 in |
|---|---|---|---|---|
| 4.19 | 4.05 | 2.77 | 1.85 | 1.79 |

The trend is not only a family mix.

**What the data say:**
1. **From 14 to 18 inches, extra width buys a lot of steadiness below 8 kHz** (4.2 to 1.9 deg). Past about 18 inches it buys almost nothing (1.9 to 1.8).
2. **Width does not cost vertical spacing.** Across the bands these leaders are 304-356 mm tall and 214-286 mm deep, so the woofer interference problem barely changes. The cost is footprint and appearance.
3. **None of this sees 8-12.7 kHz.** The wide December horns that lead this table failed their HF check (`e914`: H 70 / 53 / 48 and V 46 / 37 / 44 deg at 8 / 10 / 12.7 kHz; all 21 of the 13 December cohort failed). Above 8 kHz the exit and source matter more than width (section 3).

**Caveats:**
- **Search effort and bounds differ by size.** The searches capped at 400-420 mm wide pushed against that cap, 56-71 % of their top designs (`data/size_audit.txt`), so the compact bands may be under-explored, not inherently worse.
- **Grid mixing:** 18-, 24- and 29-point grids are mixed. On the 18-point grid alone the ranking is noisier.
- **Standalone only:** no installed result enters this table.

### 2.2 Size restrictions found in the search machinery [`data/size_audit.txt`]

| Mechanism | Finding | Recommendation |
|---|---|---|
| Soft size penalty (size5) | Nonzero in 82 of 300 top-decile rows; median **2.5 %** of the objective when nonzero. It shapes rankings mildly and does not dominate | Keep. Always report acoustic-only rank beside it |
| **Hard search-knob bounds on width/height/aperture** | In 8 of 43 run-knob pairs, at least half of the top-decile designs sit at a size bound. Width-capped runs (`n400_*`, `n420_*`) pile against their **upper** width bound. Queue 2 (`spk12h_7b8c`, `spk12l_0523`) bounds width to 430-500 and height to 250-340 mm inside a soft envelope that would allow 650 x 507 | **This is the real restriction.** New discovery campaigns should set knob bounds from physical and solver limits, not product preference, and let size5 express the preference. Do not edit live or historical runs |
| `max_utilization` 1.3 and `sanity_max_mm` 1200 | Resolved candidate ceiling, not met by top rows (max utilisation 1.08) | Keep: a computational and sanity limit |
| DOF caps | Solver resource limit | Keep; report as computational, not product |

No hard product-size refusal survives in my analysis code. The surviving hard limits I know of are physical validity, clearance, DOF caps, the 1200 mm sanity limit and some generators' fixed source exits (for example `sculpted_rosse_family.py` accepts only 36 mm / 2 deg).

### 2.3 Portfolio (diverse options; the owner chooses) [`data/portfolio_candidates.txt`]

| Size class | Horn | W x H x D mm | H mean / RMS | V mean / RMS | Min Re z | HF to 12.7 kHz | Installed evidence |
|---|---|---|---|---|---|---|---|
| ≤14 in | `b8675f98dee6` (verify) | 348 x 344 x 253 | 79.6 / 4.21 | 54.7 / 4.01 | 0.90 | not solved | none |
| ≤14 in | `9dbd798a252a` | 350 x 348 x 261 | 78.8 / 4.19 | 53.9 / 4.17 | 0.65 | not solved | none |
| 14-15 in | `c9c87b86c8b7` | 368 x 339 x 274 | 79.3 / 4.05 | 51.9 / 3.15 | 0.72 | not solved | none |
| 15-16 in | `f9e06f122c15` (verify) | 400 x 324 x 255 | 77.8 / 2.77 | 54.3 / 2.73 | 0.90 | not solved | none |
| 16-18 in | `cc281ea5e199` | 457 x 311 x 282 | 76.1 / 1.84 | 50.4 / 1.85 | 0.89 | not solved | none |
| 16-18 in | `4086770a3c43` (verify) | 457 x 314 x 279 | 76.8 / 1.87 | 50.8 / 1.89 | 0.91 | failed (13 Dec cohort, 21/21) | 12-inch |
| >18 in | `e914a2d42736` | 466 x 311 x 286 | 76.4 / 1.79 | 50.3 / 1.70 | 0.88 | fails (H 48, V 44 at 12.7k) | 12-inch |
| ~18 in | `dd78be3866b6` | 452 x 304 x 261 | 80.4 / 2.45 | 52.0 / 2.13 | 0.69 | not joined | 10-inch (best L_spk 2.55) |
| >18 in | `7432736f593c` Crowe-X | 511 x 356 x 214 | 74.3 / 2.41 | 55.2 / 1.81 | 0.36 | best 36 mm: H 6.2 / V 2.0 deg dev., H 63 at 12.7k | 12-inch (R1 parent) |
| 1-inch | `4f95` scaled [similarity] | 400 x 308 x 286 | 79.9 / 3.39 | 50.7 / 3.13 | 0.25 at 900 | holds 76-81 to 12.7k | none |

**Woofers and boxes, kept open:** 8-, 10- and 12-inch all remain candidates. With an 80 Hz subwoofer every modelled 10- and 12-inch driver reaches 112-122 dB displacement-limited at 80-100 Hz, 1 m half space, in 25-45 L (natural response, lumped model; `data/compact_boxes.txt`). The 8-inch needs complete records (Components). Its value is a higher, directivity-matched crossover (about 1.1-1.7 kHz, cf. JBL 708P), which can be tested on CPU against stored fields once a matched horn exists.

**Next portfolio evidence I need (request R7):**
1. A one-band HF pass (8-12.7 kHz) for the five compact-to-18 inch leaders without HF data (about 35 s each).
2. Matched installed cases for two or three size classes, decided after R1.

### 2.4 How much beamwidth constancy is worth [archive; `scripts/directivity_returns.py`, `data/directivity_returns.txt|csv`]

**Question (owner, 21:38 ET):** are we over-optimising constancy? The one-constant-angle objective and equal H/V weight stay; the target stays about 80 x 50 deg.

**Literature, briefly.** Toole and Olive's work ties listener preference to smooth on- and off-axis responses: listening window, early reflections, sound power and directivity index, with constant *or smoothly changing* directivity preferred because reflected sound then resembles the direct sound ([Audioholics summary](https://www.audioholics.com/loudspeaker-design/measure-loudspeaker-performance); [Harman audio science overview](https://www.harman.com/Documents/AudioScience_0.pdf)). I found no published just-noticeable difference for beamwidth RMS itself. The perceptual quantity is the coloration of the reflected sound relative to the direct sound after EQ, so I measured that.

**Method.** 989 unique horns inside both angle windows, 54 runs, all on the dominant 24-point grid; up to 160 per W1 worst-RMS bin. Horn-only, ideal source. Per horn, 900 Hz-8 kHz (V from 1.6 kHz): own -6 dB beamwidth replay (Spearman 0.99 against W1), beamwidth split into a smooth quadratic-in-log-f trend and a frequency-localised residual, the largest step per third octave, the deepest local pinch, off-axis coloration (normalised H 10-60 / V 10-40 deg responses minus a smooth trend, i.e. what EQ cannot fix), and a CTA-2034-style early-reflection DI built from the H/V polars, detrended (`erdi_rough`: the reflected-sound spectral ripple after DSP).

| W1 worst RMS | n | ER-DI ripple, median (dB) | 90th pct | Off-axis coloration (dB) | Max step (deg / third oct) | Pinch, 90th pct (deg) |
|---|---|---|---|---|---|---|
| ≤ 2 deg | 81 | 0.46 | 0.49 | 0.36 | 8.7 | 3.2 |
| 2-3 | 160 | 0.49 | 0.63 | 0.35 | 9.7 | 3.6 |
| 3-4 | 160 | 0.64 | 0.89 | 0.45 | 13.8 | 5.7 |
| 4-5 | 160 | 0.68 | 0.98 | 0.46 | 16.4 | 5.7 |
| 5-6 | 141 | 0.75 | 0.97 | 0.46 | 15.9 | 5.0 |
| 6-8 | 127 | 0.81 | 1.05 | 0.52 | 17.2 | 5.5 |

**Findings:**
1. **Below 3 deg the returns vanish.** From 2-3 to ≤ 2 deg the reflected-sound ripple improves by 0.03 dB and coloration not at all.
2. **3 to 5 deg costs about 0.15-0.2 dB of median reflected-sound ripple** against ≤ 3 deg. That is below the roughly 0.5 dB level difference usually taken as a broadband just-noticeable difference [assumed applicable to reflected-sound ripple; not a measured threshold for this quantity]. 3-5 deg is therefore **potentially excellent** and must not be rejected on RMS alone.
3. **Within 3-5 deg, RMS is the wrong predictor.** Spearman correlation with ER-DI ripple: RMS +0.21, largest step +0.56, pinch +0.49. The bad 3-5 deg horns are those with abrupt steps or local narrowing, not those with smooth drift. Below 3 deg the smooth/localised split matters less because steps are already small (no ≤ 3 deg horn has a step above the 3-5 deg median).
4. **The tails differ more than the medians.** The 90th-percentile pinch jumps from 3.6 deg (≤ 3) to 5.7 deg (3-5); that is where audible features would come from.
5. **Installed system:** across the 27 solved installed cases with a matching horn record, horn W1 RMS shows no consistent relation to robust crossover outcome (Spearman -0.31 to +0.45 depending on fc, mostly ≤ 3 deg horns). Installed results are governed by spacing and woofer-horn geometry, not by standalone constancy. This supports putting effort into installed improvement rather than further wobble reduction.

**Limits:** 24-point grids cannot see narrow resonances; ideal source; horn without cabinet; the ER-DI is built from two planes, not a full CTA-2034 sphere.

**Proposed revision (proposal only; frozen contracts untouched; would be a new fitness id with replay and A/B before any use):**
- Replace linear RMS cost by a diminishing return: `c_rms = s * ln(1 + exp((RMS - 3) / s))`, s = 0.75 deg. Nearly flat below 2 deg, slope one above about 4.5 deg.
- Add an abruptness term: penalty on the largest beamwidth step above 12 deg per third octave and on pinches above 3.6 deg (the 90th percentiles of the ≤ 3 deg group).
- Add the detrended off-axis coloration / ER-DI ripple as a reported metric first, a weighted term only after an A/B on stored responses shows it reorders horns sensibly.
- Keep angle-window placement (one constant angle) and equal H/V weighting unchanged.

**CPU A/B of the proposal on the same 989 horns** [`scripts/directivity_ab.py`, `data/directivity_ab.txt`; abruptness weights 0.25 per deg/third-octave over 12 and 1.0 per deg of pinch over 3.6, untuned]:
- The leaders do not move: top 25 and top 50 identical, top 100 share 98.
- Among 3-5 deg horns, where the compact bands live, the proposal ranks by reflected-sound quality: Spearman with ER-DI ripple 0.67, against 0.21 for RMS alone. Over all horns 0.41 vs 0.35, and with off-axis coloration 0.70 vs 0.63.
- So the change matters exactly where size trades against constancy: it would pick the smooth compact horns, not just the lowest-RMS ones. **Owner approved (22:05 ET)** as a new opt-in fitness id `home_w1_dr_v1`; specification and acceptance steps in `REQUESTS/ACOUSTICS_2026-12-14T2210_fitness_home_w1_dr_v1.md`. Frozen ids unchanged.

## 3. High-frequency source

### 3.1 What the 2, 7 and 14.5 deg runs actually changed

With `source.cap: auto` the cap radius is r0 / sin(a0). So the exit angle changes three things at once.

**1. Wall start.** H radius at 5 / 10 / 20 / 40 mm from the throat:

| a0 | H radius (mm) |
|---|---|
| 2 deg | 18.6 / 19.9 / 24.4 / 37.0 |
| 14.5 deg | 19.6 / 21.9 / 27.5 / 41.1 |

**2. Source curvature.** Cap radius and sagitta:

| a0 | Cap radius | Sagitta |
|---|---|---|
| 2 deg | 516 mm | 0.31 mm |
| 7 deg | 148 mm | 1.10 mm |
| 14.5 deg | 72 mm | 2.29 mm |

**3. Throat loading** [proxy; solved values agree]: 0.30 to 0.26 at 900 Hz, 0.64 to 0.47 at 1.2 kHz.

Solved results at 36 mm (H at 10 / 12.7 kHz; Re z at 900 Hz):

| a0 | H at 10 / 12.7 kHz | Re z 900 Hz |
|---|---|---|
| 2 deg | 69 / 63 | 0.36 |
| 7 deg | 69 / 59 | 0.33 |
| 14.5 deg | 69 / 58 | 0.30 |

At 25.4 mm, 2 and 7 deg differ by 1 deg or less.

**Why the wider angle hurt:**
- **Loading:** the wall opens sooner, so area grows faster and resistance falls. Expected.
- **12.7 kHz:** the loss appears only above about 11 kHz, near the 36 mm cap's first radial mode (about 11.6 kHz), so it may come from the source, not the wall.
- **"Exit angle" conventions:** the generator angle is a wall half-angle. Maker "exit angles" may be included angles, or may describe an adaptation throat. HF146's published 29 deg with a conical adaptation is an example.

**Never call a driver "2 deg".** The HF1440 maker states a "combined exit" (phase plug ends at the exit, no adaptation throat) and no angle.

**Driver interface classes** (Components' table, `docs/evidence/component_library_2026-12-14/PARAMETER_TABLES_FOR_ACOUSTICS.md`):

| Class | Drivers | What the 2 x 2 says about them |
|---|---|---|
| Combined exit (no adaptation throat) | FaitalPRO HF1440, HMF200 | Wavefront at the exit unknown; bracketed by the cap levels |
| Conical adaptation with a published angle | HF146 29 deg, HF108 31 deg, HF200 24 deg (convention unstated) | If included angles, the half-angles are 14.5 / 15.5 / 12 deg. HF146 at 14.5 deg is exactly the 2 x 2's wide arm, and its 900 Hz minimum crossover suits 800-1000 Hz work |
| Undeclared construction | most 1-inch drivers | Fixture measurement needed |

**Affordable 1-inch drivers rated near 1 kHz are rare** [maker]:

| Driver | Minimum crossover | Price |
|---|---|---|
| BMS 4550 | 800 Hz | - |
| BMS 4552ND | 1 kHz | - |
| PRV D290Py-B | 1 kHz | about 70 USD |
| DE10, DE160, DE250, CDX1-1010, CDX1-1425 | 1.6-2.5 kHz | - |
| HF108 | 1.3 kHz | - |

A 1-inch two-way near 900 Hz therefore has three candidate drivers. A 1-inch driver with a 1.3-2.5 kHz minimum pairs naturally with an 8-inch woofer crossing higher, which is another reason the 8-inch arm stays open.

### 3.2 Smallest controlled experiment (2 new solves)

36 mm exit, `7432` body. Configs: `configs/source_2x2/`; all four mesh (6,513-6,833 dofs).

| Arm | Wall start | Cap radius | Mesh spec | Status |
|---|---|---|---|---|
| S00 | 2 deg | auto 516 mm | `7403f9476bab` | solved: run `e27674`, byte-identical spec |
| S11 | 14.5 deg | auto 72 mm | `647b23969800` | solved: run `64a9fb`, byte-identical spec |
| **S01** | 2 deg | **72 mm** | `53ce53fff20d` | new |
| **S10** | 14.5 deg | **516 mm** | `3a7756c22359` | new |

Predictions, written before any solve:
- **If the wall dominates HF:** S01 ≈ S00 (H 63 deg at 12.7 kHz) and S10 ≈ S11 (58 deg).
- **If curvature dominates:** they swap.
- **Loading** should follow the wall mainly. The 72 mm cap has about 1.6 % more surface than the 516 mm cap, so normalise source volume velocity before comparing levels or impedance.
- **Analysis:** report the wall effect as the mean of (S10-S00, S11-S01), the cap effect as the mean of (S01-S00, S11-S10), and the interaction as S11-S10-S01+S00, for H and V widths at 8, 10, 12.7 and 16 kHz, complex Re z, and on-axis phase. One parent and two levels: a local result, not a general law.

**Decision it makes:** whether HF work goes into throat and wall matching (geometry) or needs a measured driver wavefront (source). A curvature-dominated result means no ideal-cap HF ranking above about 10 kHz should be trusted until drivers are measured.

**Cost:** about 100 s each, 2 solves. Prerequisite: S10 uses a non-legacy exit angle, so it needs the reviewed `MeshSpec.driver_exit` in the runtime. S01 has a distinct cap key and is safe either way.

**Diagnostic, not abort:** if S01 differs from S00 below 8 kHz by more than 1 deg, check the source mesh before interpreting. It may also be a real cap effect. Rigid 36 mm duct cut-on is about 5.6 kHz for the first non-axisymmetric mode and 11.6 kHz for the first radial one; the horn is not a uniform duct.

### 3.3 What needs what

| Question | Needs |
|---|---|
| Wall start vs curvature | 2 BEM solves (3.2) |
| Non-uniform phase-plug velocity, higher-order exit modes | An extended source basis (several drive patterns on the source patch; Engineering capability, not built). Defer until 3.4 says it matters |
| Which real driver suits a horn | Measured complex response on the fixture (3.4) |
| 1-inch vs 1.4-inch horn performance | Stage A (approved, held) + fixture |
| Effect of an adaptation throat (conical vs combined exit) | CPU geometry: an adapter section prepended to the wall; then 1 solve per adapter once 3.2 shows the wall matters |

### 3.4 Interchangeable-driver measurement fixture

**Concept:**
- One printed axisymmetric OS probe horn: 80 deg included, 160 mm long, mouth about 260 mm.
- Driver adapters: 25.4 mm and 36 mm, flush, with a smooth 2 deg start.
- The probe mounts in a 500 x 500 mm baffle on a turntable.

**Measure for each driver:**
- Gated polars every 5 deg, 1-20 kHz, horizontal and vertical.
- Impedance.
- Distortion at 95 dB / 1 m.

**Model:** BEM-solve the same probe with a bank of source models: cap radius flat, 516, 148, 72 and 40 mm. About 6 small solves.

The best-fitting cap describes each driver's effective wavefront; residuals show what an ideal cap misses. This turns "is HF1440 2 deg?" into a measurement.

**Cost:** printing plus a few hours of measuring. Drivers to borrow or buy (owner decision): one 1.4-inch (HF1440 class) and one 1-inch (BMS 4550 or 4552ND).

### 3.5 From plane-wave-tube data to a virtual horn: a modelling ladder

**What Cinanni (COMSOL 2015, [paper](https://www.speakerlab.it/resources/Horn_Driver_Matrix_Paper.pdf)) actually does:** the driver's measured absolute plane-wave-tube SPL sets the amplitude of an incident plane wave at the FEA throat; the horn simulation's throat-to-far-field transfer then gives the horn-driver on-axis SPL. It is a scalar, magnitude-only, on-axis method. Reported agreement is good from 1 to 15 kHz for four driver/horn examples; above about 15 kHz the simulation reads higher than measurement. Off-axis prediction is stated as future work. It is not a two-port: it does not model that the horn throat impedance differs from the tube's ρc/S, so source-load interaction, wavefront curvature and higher-order modes are outside it.

**Ladder for HornFab (each rung testable; none promotes inferred data to validation):**

| Rung | Model | Needs | Valid where |
|---|---|---|---|
| L0 | Ideal cap (today) | nothing | Ranking geometry under one source assumption |
| L1 | Scalar: H(f) = P_PWT(f) x T_BEM(f), T_BEM = far field per unit throat volume velocity x S/ρc | PWT magnitude, tube diameter, mic position, calibration | Where the horn throat impedance is close to ρc/S (well above horn cut-off) |
| L2 | Two-port load correction: U_horn / U_PWT = (Z_s + ρc/S) / (Z_s + Z_t) | Z_t: the BEM throat impedance, **already stored in every `response.npz` (`z_throat`)**; Z_s: driver acoustic source impedance from two-port parameters (Behler and Makarski 2001; Makarski 2004, electrical-only identification; Voishvillo 2010) | Near the crossover, where Re z is low (S3: 0.25 at 900 Hz) and the correction is largest |
| L3 | Spatial source: curvature and exit modes | Extended source basis (Engineering) plus fixture polars (3.4) | Above about 5.6 kHz at a 36 mm exit (first non-axisymmetric duct mode) |

**Order of work** (follows the Components note, scalar first): L1 on Celestion CDX1-1720 / 1425 published PWT plus named-horn plots, only if the reference horn geometry and normalisation are known; BMS 5530ND's independent two-sample PWT, loaded/unloaded impedance and distortion data as the first L2 candidate. Engineering to confirm the `z_throat` normalisation and source basis before any L2 number. Magnitude-only published plots give no measured phase; any minimum-phase reconstruction is labelled [inferred].

**What decides between drivers for the shortlist** (crossover choice is not the maker's minimum): distortion at the crossover at 95-100 dB / 1 m, power compression, the loaded throat impedance at the crossover, the EQ needed for a flat listening window, phase and tolerance behaviour of the summed response, and cost.

## 4. Woofer-conditioned horn geometry

### 4.1 Which limitations matter

From the placement study on the 12-inch box, real horn mesh, HF1440 body, 10 mm clearance:
- **Flush:** the horn's lower half-height and the cabinet top bind (spacing 358 mm). Only a smaller lower extent or overhang goes lower.
- **Overhang:** a cliff at about 65-70 mm forward, once the lower lip leaves the woofer's cone zone. Spacing drops from 343 to 272 mm.
- **Further forward:** about 120 mm forward the driver body above the cabinet top binds (243 mm).

Trimming only the lower lip curl [outline model, within 2 mm of the real mesh for the control; `data/lower_lip_packaging.txt`]:

| Lower wrap reduction | Spacing at 0 / 40 / 60 / 70 mm forward |
|---|---|
| 0 deg | 359 / 357 / 345 / 338 |
| 80 deg | 357 / 344 / **281** / 273 |
| 120 deg | 350 / 336 / 281 / 273 |

The lip trim moves the cliff about 10 mm earlier (from about 70 to about 60 mm forward). Flush it gains only 2-9 mm.

### 4.2 First controlled asymmetric experiment: E1 (route independent of R1)

**Hypothesis:** if R1 shows the overhanging lower lip shadows or scatters the woofer, a shorter lower lip curl reduces that at the same pose without changing the horn above about 8 kHz.

| Item | Specification |
|---|---|
| Parent | `7432736f593c` (recipe run `optimizer_benchmark_home_goal_2026-12-08/crowe_x/rep2_turbo`) |
| Construction | wrap(phi) = wrap0 - D x ((-sin phi)+)^3, lower half only. Smooth (C2) across the horizontal plane; x-mirror kept; inner wall upstream of the lip untouched. Bounded D in {0, 80} deg |
| Neutral control | D = 0 on the same half-span route. It must reproduce the parent's quarter solve within solver noise (the route's oracle) |
| Comparison | E1 (D = 80) against control at the R1 pose (same DSP, then equal-budget refit). Then E1 at its lower legal pose (60 mm forward, about 281 mm spacing) as a separate packaging arm |
| Checks | Shape check; 3 mm minimum wall; lip apex clearance; no self-intersection; print support of the shortened lower lip |
| Expected | Woofer-field change against the bare cabinet reduced. Horn H and V within 1 deg above 2 kHz. Possible small upward lobe tilt at 1-3 kHz from the asymmetric mouth |
| Adverse | Lower-half reflection off the shortened lip may raise ripple at 2-5 kHz. V asymmetry may steer the lobe |
| Cost | 2-3 installed solves, about 7-8 min each. Needs Engineering's half-span route (request R4) |
| Stop | Geometry route first, independent of R1: the half-span neutral control must match the parent quarter solve. R1 then ranks which same-pose arm to solve first: shell-only trim, lower-flare relief, vertical timing, tilted mouth, or baffle scallop, each a separate hypothesis. Existing half spans in `grid.py` and `rolled_family_rect_v2.py` may already serve as the route |

No installed geometry *search* until R1, the robust evaluator and one paired E1 comparison all agree. Preparing the neutral half-span control (R4) proceeds now, independent of R1. Priority is installed improvement, not further standalone wobble reduction (section 2.4, finding 5).

## 5. DSP and physical validation

**Two separate transitions:**
- **Subwoofer to main, about 80 Hz:** LR4 acoustic high-pass on the main, set by room and subwoofer placement.
- **Woofer to horn, 800-1000 Hz:** set by the robust rule (1.2).
- Never optimise them together on one score.

**Free variables within limits:**

| Variable | Range |
|---|---|
| Crossover | 800-1000 Hz |
| Acoustic slope | LR2 / LR4. LR8 only if robust |
| Polarity | fixed per slope |
| Horn gain | ±4 dB |
| Delay | ±0.65 ms in 0.05 ms steps |
| EQ | at most 3 PEQ per way below 6 dB boost |

**Robustness first:** choose the setting with the best worst-case over delay ±0.05 ms and gain ±0.5 dB, not the best nominal.

### 5.1 Subwoofer handoff at 80 Hz: complex summation [analytic model; `scripts/sub_handoff.py`, `data/sub_handoff.txt`]

Model: main low end = vented box as a 4th-order Butterworth high-pass at its natural F3 (model class, not a driver); subwoofer sealed, 2nd-order at 28 Hz; LR4 at 80 Hz on both; best sub delay and polarity searched; deviation of the sum from flat, 40-200 Hz.

- **Filter delay:** the LR4 80 Hz low-pass group delay is 5.627 ms at DC (analytically 2√2 / (2π·80)), 6.6 ms at 40 Hz. This matches the owner's independent 5.625 ms. Components' 7.3-9.0 ms are enclosure plus filter and should not be compared with the filter alone.

| Main box natural F3 | Stacked (box x LR4 HP): sum RMS / worst dip | Acoustic LR4 target (electrical = LR4 / box): sum RMS / dip / EQ boost |
|---|---|---|
| 40 Hz | 0.38 / -1.0 dB | 0.32 / -1.05 / 0 dB |
| 60 Hz | 0.62 / -1.4 | 0.32 / -1.05 / 0 |
| 80 Hz | 1.17 / -1.9 | 0.32 / -1.05 / 0 |
| 90 Hz | 1.50 / -2.5 | 0.32 / -1.05 / 4.1 |
| 100 Hz | 1.89 / -3.3 | 0.32 / -1.05 / 7.7 |
| 110 Hz | 2.33 / -4.1 | 0.32 / -1.05 / 11.0 |

**Findings:** a box with natural F3 above 80 Hz is not disqualified. With delay and polarity alone the stacked sum stays within about ±2 dB up to F3 ≈ 100 Hz; with DSP shaping to an acoustic LR4 target, the sum is exact for any F3 at a boost cost of 4-11 dB for F3 90-110 Hz. That electrical filter does not roll off below the box tuning (it levels at (F3/80)^4), so a vented main then needs a subsonic high-pass below the port tuning, and the boost must be checked against displacement (the lumped headroom in `data/compact_boxes.txt` is natural response only). In the room, the sub's delay and polarity are set by measurement at the seat.

### 5.2 Mathematical optimisation versus hardware readiness

| Layer | Status today |
|---|---|
| Robust crossover on ideal-source installed BEM | Done for 33 cases (1.2) |
| Real driver response and load (L1/L2, 3.5) | Not started; needs data |
| Distortion, compression, headroom at the chosen crossover | Not modelled; needs maker-independent measurements |
| EQ burden for a flat listening window | Computable once a driver response exists |
| Tolerance across two built units | Assumed ±0.05 ms / ±0.5 dB; to be measured on the rig |

A crossover setting is hardware-ready only when all rows are filled. The maker's minimum crossover frequency is a protection limit, not a sound-quality recommendation.

**Compression-driver protection:**
- Acoustic high-pass at or above the maker's stated minimum crossover, with at least the maker's stated slope on the stated load. A different horn is a different load, so verify by measurement.
- A protection capacitor only if its effect is measured with the real impedance and included in the phase model (47 uF at nominal 8 ohm is an RC estimate near 420 Hz).
- A limiter and amplifier gain set from a stepped level and distortion test, not a fixed wattage.

**First prototype:** the v1 adjustable rig stays the measurement reference, because it reproduces solved fields: 12-inch box, 7432 horn, sled with 0-160 mm forward and 0-140 mm height, replaceable woofer insert. Changes for the compact goal:
- **10-inch insert:** a 10-inch insert plus a 30-35 L volume filler, so the same rig tests rank 1.
- **Horn fixture:** the driver probe fixture (3.4) runs before any product horn print.
- **Product box:** the first compact product box, about 300 x 470 x 320 mm at 28 L, is built only after the rig measurements and R1.

**Measurement plan** (detail in v1 section 8):
1. Impedance of each driver.
2. Timed individual complex responses: gated, one microphone position, same loopback reference.
3. Summed responses at ±10 / 20 / 30 / 40 deg vertical and ±30 / 60 deg horizontal.
4. Polars every 5 deg; distortion; reseat repeatability.
5. Model residuals: measured against solved or estimated for the same pose and DSP.
6. **Stereo matching:** ±0.5 dB on axis 200 Hz-10 kHz and ±1 dB at ±30 deg horizontal, before the second unit is accepted.

## 6. Next experiments, ranked by how much they change what we build

| Rank | Experiment | Decides | Cost | Status |
|---|---|---|---|---|
| 1 | R1 placement solve (7432 12-inch) | Whether CPU translation screening is trustworthy for overhang placement | ~8 GPU-min | Requested; prediction frozen |
| 2 | R5 source 2 x 2 (S01, S10) | Whether S2's HF failure is geometry or source | ~4 GPU-min | Requested |
| 3 | R2 Stage A (S1, S2, X04, X05) | Whether S3 (one-inch) is real | ≤ 15 GPU-min | Approved, held |
| 4 | R7 one-band HF pass, five leaders | S1 / S4 / S5 against the 12.7 kHz gate | ~3-4 GPU-min | Requested; exact runtime and evidence checks first |
| 5 | R6 compact 28 L 10-inch installed control | S1 / S4 in their real box | ~8 GPU-min | Needs the builder's box (Engineering) |
| 6 | R4 half-span route + neutral control (D = 0) | Enables woofer-conditioned geometry | Engineering route, then 1 solve | Prepare now, independent of R1 |
| 7 | Driver data: public PWT / impedance / distortion (Components), then the fixture | Driver choice for every shortlist row | No GPU | Components acquiring |
| - | R8 size-diverse discovery | Kept as a proposal. Reassess after R7, R5 and R6; not a multi-hour search to fill width bins | - | Deferred |

## 7. Open items held by others

| Owner | Item |
|---|---|
| Engineering | `home_w1_dr_v1` implementation and replay (owner-approved); R1; Stage A runtime; R5; R7 runtime and evidence checks; R6 28 L 10-inch box in the installed builder; R4 half-span route; confirm `z_throat` normalisation and source basis for L2 driver modelling |
| Components | Public PWT, impedance and distortion data (BMS 5530ND, Celestion CDX1-1720 / 1425, RCF CD350, 18Sound 1090, PRV D290Py-B); cone depth, surround, Xmech, exit-angle convention and terminal position; `bc_8mbx51.yaml` lacks `p_aes_w`, `cutout_mm` and `depth` |
| Owner | Vertical control onset (1.6 or 2 kHz); review of `home_w1_dr_v1` movers before it is frozen; fixture drivers (no purchase implied) |
