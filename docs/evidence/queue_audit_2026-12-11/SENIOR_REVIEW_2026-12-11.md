# Senior review of the 2026-12-11 queue audit and senior plan

Date: 2026-12-11. Reviews `SENIOR_PLAN_2026-12-11.md` and `QUEUE_AUDIT_FINDINGS_2026-12-11.md` (this folder).
CPU only. No GPU solve, no queue change, no edit to code, configs or the two reviewed files.
Interpreter `.venv\Scripts\python.exe`, canonical checkout. Every new number below comes from stored
`runs/**/response.npz` / `metrics.json` / `search.ndjson` through the scripts in `review_scripts/`
(run from the repo root; commands in section 9). Nothing here authorises a launch.

## 0. Bottom line

The audit is careful and most of its numbers reproduce exactly. Its three biggest conclusions need
correcting before anyone spends GPU time on them:

1. **The plan judges the crossover against the wrong goal.** It treats "V 99° at 896 Hz" as a
   defect. The owner's Home spec (`docs/evidence/home_goal_2026-12-08/README.md`, requirement 5)
   says the opposite: below the vertical knee the beam should **widen at the woofer's rate**. In the
   repo's own installed solves the 12-inch woofer is about **102° H × 131° V at 900 Hz** (system8
   matched pair). So the horn is *narrower* than the woofer at the crossover in **both** planes. On the
   level metric the bigger gap is in **H**, not V. Requirement 5 is not scored anywhere. W1 measures V
   only from 1600 Hz up, and the brief says "V free to widen", but tooling for it was built on
   12-02 and never wired in.
2. **The winning lever is mostly width acting on H steadiness, and part of the win is the seed.**
   The `hyb_ba` seed was `cd7f1fa3199c` (system8's W1-3), already 441 mm wide with screen W1 2.36.
   CMA from that seed gained 0.43° in 151 evals. The 143 near-basin rows already span widths
   424-467 mm. A local surrogate fitted to them gives +36.9 mm width → **H RMS −0.44°** and V-package
   → **V RMS −0.15°**. That is the reverse of the plan's "V package leads, width enables."
   `exponent`/`tmax` were frozen in that run, so nothing can be said about them.
3. **There is no single winner at verify resolution.** `4086` 1.891, `5f97` 1.903 and `7b8c` 1.912
   sit inside the screen-to-verify grid sensitivity (deltas −0.071…+0.056 on these four). `7b8c`
   beats `4086` on native J (1.954 vs 1.959), crossover match and loading at 782/896 Hz. For
   system work, carry the trio, not `4086` alone.

Also corrected below:
- The system8 headline ripple (19.5-33.4 dB) is the **+1 polarity only**. With −1 every case drops
  to 3.5-5.0 dB.
- The "narrow: box is not the limiter" finding comes from a **tooling bug**.
- The Keele numbers use the less accurate constant.
- The fields are referenced to unit **acceleration**, not velocity.
- The freeform OSSE re-seed shortens the horn, against the plan's own depth counterexample.
- A finish-enabled sibling (`v2f`) and its failure history already exist.

## 1. Verified as stated

| Claim | How checked | Result |
|---|---|---|
| `4086` F 0.6289, H 76.83/1.875, V 50.78/1.891, W1 1.891 | `home_w1_fitness` re-run on the verify `response.npz` | exact |
| V 99.2° / H 78.4° at 896 Hz; balloon DI | verify `metrics.json` (`di_source: balloon`) | exact |
| Dimensions, aspect 1.301 → 1.456, knob table | `design.json` knobs, `mesh_meta.json` | exact (x_span 275.7 mm, 3 mm free-standing shell, `termination.kind: None`) |
| `finish_start` is inert in v2p | `sculpted_rosse_dir_v2p_family.py:101` passes `sculpt.Finish()` | confirmed |
| Arithmetic: λ/4 at 900 = 95 mm; 2/3 λ = 254 mm; 0.5 ms = 162° and 0.02 ms = 6.5° at 900; mouth = 1 λ at 751/1093 Hz; null oracle 36-45° for d = 0.27-0.33 m | recomputed | exact |
| Crowe-X / biradial / freeform refusals and r2 table | read-outs and `search.ndjson` | consistent |

## 2. Corrections

| # | Plan / findings claim | Evidence | Correction |
|---|---|---|---|
| C1 | "The W1 winner is not an 80x50 system horn: V 99.2 at 896" (plan §1.6, §6) | Owner requirement 5: "V widens smoothly, at a rate that follows the chosen woofer through the crossover". system8 matched pair (LEAD-420 cabinet): 12 in 102.4° H / 131.3° V, 10 in 105.3° H / 147.8° V at 898 Hz. | Re-frame it. By the owner's rule, 99° V at 900 Hz is **narrower** than the woofer, not too wide. H (78° vs ~102°) is narrower as well. The crossover question is how big the horn-to-woofer directivity step is (section 3.1), not "V should be 50°". |
| C2 | "Leading hypothesis is the V package; width is the enabler" (§4) | The surrogate on 143 near-basin hyb_ba rows (section 3.3); seed lineage | Width is the measured H-RMS lever. The V package is a small V-RMS lever. The "enabler" claim is an **interaction**, and the proposed one-factor-at-a-time pair cannot test it (section 5, E2). |
| C3 | "Same exponent/tmax as r2: not the winner's lever" | hyb_ba config: `g_exponent`, `g_tmax` `search: false` | No evidence either way. Delete the inference. |
| C4 | "Best verified horn: `4086`" | Verify W1 1.891 / 1.903 / 1.912 / 1.982; screen-to-verify deltas −0.071 to +0.056 (consistent with the 0.055 SD recorded at Gate A 11-19) | A three-way tie. `7b8c` Pareto-dominates `4086` on J, crossover match and Re z; `5f97` is the shallowest (272.9 mm). |
| C5 | "Raw LR4 sum ripple 19.5-33.4 dB" (plan §1.4) | system8 J8 table: −1 polarity raw ripple 3.52-4.97 dB on every case and pose; null within 0.73-3.85° of the oracle | Report the pair. With polarity alone the raw sum is ~4 dB, before any delay fit. The +1 numbers show what you get without alignment; they are not the system's ceiling. |
| C6 | "`narrow` exits 0 with 0 bound changes: the box is not the limiter" (findings §7) | `families.param_get('FREEFORM', params, 'g_width_mm')` raises `KeyError`. `wall_analysis` (`pin_from_cma.py:319-330`) swallows it and silently skips **every grid knob**. `narrow --widen` on two r2 runs: still 0 changes. Yet 11/16 of the top decile of `c0ec91` sit ≥ 418.2 mm in a 360-420 box. | A tooling defect, not evidence. The r2 width bound was active, and the tool could have flagged that during the night. |
| C7 | `f_I = 25e6/(x·θ)`; 50° at 900 needs 556 mm (505 for 55°) | KH-001 patent convention `A ≈ 0.9B` (K/0.9). On six verified v2p designs the below-knee V width is predicted to a median of **0.99-1.07** with A=0.9B, versus 1.10-1.19 with K=25e6 (section 3.2). | With the patent convention it is 617 mm (561 for 55°), so the conclusion holds more strongly. The fit is family-local and empirical. KH-001 still forbids it as a gate. |
| C8 | "Absolute SPL … unit-velocity fields" (§6 confidence) | verify `meta.spl_reference`: "unit normal acceleration of tag 2" | Unit **acceleration**. Add +20·log10(ω) before quoting any level, as Gate A 2026-11-19 recorded. |
| C9 | "Re z 0.837 at 896 is above both bounds" | Re z 0.45 at 782 Hz and 0.21 at 519. An LR4 at 900 puts the HF branch at −8.8 dB at 782 Hz. | Report the 700-900 Hz loading. The W1 load band starts at 900, exactly at the crossover. Owner requirement 6 says loading is "judged at the chosen crossover", and a compression driver still works through the filter skirt below it. Marginal, not failing. Check against the HF1440-class minimum crossover. |
| C10 | Freeform OSSE re-seed `L 200, a_h 40.5, a_v 20.5`, bounds L 190-210 | Seed L 220 gave depth ~222 mm. The plan's own counterexample is "wider but shallower loses". Stored widths: V 58-63° across 1.5-4.8 kHz (limited by angle, so lowering a_v is right). H has a **63-65° waist at 1.2-1.55 kHz** that drives the H RMS of 3.5-4.9°. | Keep the a_v direction. Do **not** shorten L. Raising a_h shifts the mean but keeps the waist. The waist is the FAV-010 "H waistband" that v2p's per-plane apex shift was built to remove. `r_lip` 12-24 mm cannot reach 1.3 kHz (λ/4 ≈ 66 mm). Without an H mouth-flare lever, expect H RMS ≥ 3.5. |
| C11 | Build a new `sculpted_rosse_dir_v2p_finish_v1` | `sculpted_rosse_dir_v2f_family.py` already adds finish knobs (setback, projection, roundover, `g_finish_start`) on v2. CONTINUITY 2026-12-10: "every v2f `g_roundover_mm` > 0 on `d029476d576b` fails the meridian guard". | Start from v2f. Resolve the meridian-guard refusal first, or the new module inherits the same dead end. Keep the parity, digest and reference-test gates the plan lists. |
| C12 | `k105` control "tests the freeform throat-law/depth direction" | Freeform `g_k` belongs to the OSSE generator. v2p `g_k` belongs to the R-OSSE kernel. All sampled v2p rows have k 3.11-3.38. | It mixes two generators' parameters, and k=1.05 extrapolates far outside the sampled kernel range. Drop it, or relabel it as a kernel-robustness probe. |
| C13 | CMA-ME seed-logging bug "OPEN" | `cma_me.py:1440` calls `round(v, 4)` over `seed_ev.terms`, and `home_w1_fitness` adds string terms (`fitness_id`, `w1_status`, `fit_*_status`). The same expression sits at `cma.py:1089` and runs whenever `strict_active(cfg)` is false. | Root cause found: a one-line numeric guard at both sites. `cma.py` is a **latent pre-launch hazard** for any non-strict CMA run with `home_w1_v1`. |
| C14 | Kolbrek "read via saved audit" | `sources.yaml` `SRC-KOLBREK-INTRO` is `metadata_only` | Cite KH-001 / `SRC-KEELE-US4308932A` for the formula. Kolbrek is a secondary pointer. |

## 3. New zero-GPU evidence

### 3.1 Crossover directivity of the six verified designs (horn vs. ideal piston)

Ideal rigid piston in an infinite baffle (`system/piston.py`). Radii 0.10525 m (10PR320 Sd-equivalent)
and 0.1304 m (12PR300; first −6 dB at 927 Hz, as in the 12-02 adjudication). `E_level` is
`angular_match.level_mismatch` over ±90°, 700-1150 Hz. DI step = horn balloon DI − piston DI at 896 Hz.

| Design | role | bw H/V at 896 | DI 896 | DI step 10 in / 12 in | E_level H/V 12 in | Re z 782 / 896 |
|---|---|---|---|---|---|---|
| `4086` | W1-best | 78.4 / 99.2 | 9.46 | 4.30 / 3.17 | 7.56 / 3.64 | 0.45 / 0.84 |
| `5f97` | hyb_ba | 79.2 / 100.2 | 9.38 | 4.22 / 3.09 | 7.30 / 3.51 | 0.43 / 0.81 |
| `7b8c` | hyb_ba J-best | 79.4 / 100.4 | 9.38 | 4.22 / 3.09 | 7.36 / 3.44 | 0.47 / 0.87 |
| `d186` | r2 W1-best | 83.6 / 98.8 | 9.25 | 4.08 / 2.96 | 7.07 / 3.64 | 0.40 / 0.74 |
| `c0c6` | r2 v11 control | 86.0 / 101.8 | 9.08 | 3.92 / 2.79 | 6.62 / 3.12 | 0.46 / 0.87 |
| `31fa` | r2 | 84.9 / 95.8 | 9.31 | 4.15 / 3.02 | 7.10 / 3.97 | 0.41 / 0.74 |

What this shows:
- The crossover mismatch is mainly **horizontal**. The horn holds H control down to about 850 Hz,
  while the woofer is still near-omni there (the piston has no −6 dB point within ±90° below
  1149 Hz for 10 in and 927 Hz for 12 in).
- The wider mouth that wins W1 makes the H match slightly *worse*. Of the six, the v11 control
  `c0c6` matches the woofer best. That partly explains why J and W1 disagree: J's one-sided
  below-f0 coverage term sees this region and W1 does not.
- The differences are modest in power terms: a DI-step spread of about 0.4 dB across the six.
- With ideal pistons, the horn and woofer DIs cross at about **1.5 kHz (12 in)** and **1.9 kHz
  (10 in)**. Inside the owner's 800-1100 Hz window a DI step of about 3-4 dB cannot be avoided with a
  10/12-inch woofer. A cabinet narrows a real woofer somewhat; system8 shows that LEAD-420's 12 in
  does not narrow monotonically between 900 and 1200 Hz.

### 3.2 Keele calibration for this family (V plane)

The median ratio of measured to predicted −6 dB width below the knee (`keele_cal.py`), patent form
`θ = 25e6/(0.9·x·f)`:

- V: 1.000 (`4086`), 0.993 (`5f97`), 1.002 (`7b8c`), 1.033 (`d186`), 1.050 (`c0c6`), 1.066 (`31fa`).
  Each uses 8 frequencies, 518-1549 Hz.
- H: 0.92-0.96, with a wider spread. The H edge is shaped by the per-plane rollback that removes the
  H waistband, so a plain aperture law fits it worse.

**Use:** within `sculpted_rosse_dir_v2p`, V mouth height can be sized ahead of time to about ±7% for
any proposed V knee or crossover. A brief that asks for 50° V down to a given frequency can be checked
on CPU before any solve. **Not a gate**: KH-001 lists R-OSSE as out of scope, and this is n = 6
designs from two lineages under one brief.

### 3.3 Local surrogate from the existing `hyb_ba` rows (pre-registers E2)

Ridge-linear fit on the 143 rows with screen W1 < 3, 11 standardised knobs (`local_fit.py`):

| Response | 5-fold CV R² | +36.9 mm width | V package (angle_v −1.05°, apex_shift_v +0.029) | height −8.9 mm |
|---|---|---|---|---|
| H RMS | 0.48 | **−0.44** | +0.11 | −0.24 |
| V RMS | 0.55 | −0.10 | **−0.15** | +0.25 |
| worst-plane (W1) | 0.16 | −0.25 | −0.01 | −0.04 |

Two consequences:
- `4086` sits where the two planes are balanced (H 1.875 vs V 1.891). Under a worst-plane metric, a
  lever that helps only one plane shows a small W1 change even when it is large and real. **E2 must
  report each plane's RMS**, not just W1.
- The sampled widths already cover 424-467 mm, so the W1 response to width is mostly known without
  new solves. The pair adds the **interaction** and a clean replication, not the main effect.

### 3.4 The W1 vs crossover-match trade across 353 eligible screen rows (r2 + r3)

`pareto.py`, 12 in piston, 700-1150 Hz, screen grid (900 Hz sampled):

- Spearman(width, H width at 900 Hz) = **−0.82**; Spearman(W1, H width at 900 Hz) = **+0.70**.
  Better W1 comes with a narrower horn at the crossover.
- The Pareto front runs from W1 1.90 / E_level H 7.2 dB (`5f97`, 457 mm) to W1 3.06 / 5.2 dB
  (405 mm). DI at 900 Hz only moves 8.9 → 9.4 dB.

Choosing a point on this front belongs to the owner, and it is the decision the plan leaves open.
The data to make it already exists.

## 4. Connections the plan missed

| Existing asset | What it gives this work |
|---|---|
| `system/angular_match.py`, `explorer/target_profile.py`, `docs/evidence/woofer_matched_directivity_2026-12-02/` (WP1/WP2 accepted as research code) | The tooling for owner requirement 5. Note the adjudication's finding: a woofer-derived **width** target cannot start at 900 Hz (piston censored), so use `E_level` at 900 Hz and width anchors from about 1200 Hz. `E_slope` is "indeterminate"; keep it as a diagnostic. |
| system8 `W1-3__12in` = `cd7f1fa3199c` = the `hyb_ba` **seed** | An installed 12-inch case already exists for the winner's parent: −1 polarity raw ripple 3.66 dB, null −30.0° vs oracle 33.66°. Re-solving that exact case configuration with `7b8c`/`4086` gives a one-solve installed A/B against a known parent. |
| v2p per-plane apex controls (docstring: built 11-30 for the FAV-010 0.8-1.1 kHz H waistband) | `g_apex_shift_v` is the V-knee rate knob, the physical lever for requirement 5. The winner moved it later (0.785 → 0.795), narrowing V at the crossover. |
| `sculpted_rosse_dir_v2f_family.py` + the 12-10 meridian-guard refusal | The start point and known blocker for any termination study (C11). |
| `metrics/spinorama.py` (listening window, SPDI from balloon DI) | Add listening window/SPDI around 700-1600 Hz to every Home verify read-out. That is the Toole/Olive-aligned way to express a DI step (abstract-level sources; CTA-2034-B is metadata-only). |
| `tools/analysis/xo_loading_report.py` (Gate A) | The sanctioned report-only crossover-loading check for C9. |
| CMA-ME opt-in W1 descriptor (ACTIVE_STATE repair pass) + C13 fix | Quality-diversity is the right tool for section 3.4: descriptors such as H width at 900 Hz and depth give the owner a menu along the front. That is a legitimate archive use, not "shape discovery". |
| `SRC-GU-1017743JAES20220265` (rectangular-horn directivity optimisation in finite enclosures, abstract-seen) | Literature support for optimising the horn mounted rather than free-standing (E1). |
| Verify siblings not indexed by Explorer/DI (findings §7) | Why the trio tie (C4) needed a manual re-score. Fix the indexing before the next verify set. |

## 5. Revised experiment ladder (proposals; each needs its own config identity and the normal admission)

**E0. CPU, before any GPU (about 1 hour of code, lane owner):**
1. Fix `wall_analysis` for grid families: use the run's own `params.grid.knobs`, and never swallow a
   `KeyError` into "no knob". Add a test with a walled `g_width_mm`.
2. Add a numeric guard at `cma_me.py:1440` and `cma.py:1089`.
3. Add a report-only **crossover block** to the Home W1 read-out: bw H/V at 700/782/896/1028/1178 Hz;
   balloon DI and DI step against a declared 10/12-inch piston; `E_level` for 700-1150 Hz; Re z for
   500-900 Hz; listening window/SPDI. It changes no score, version or identity.

**E1. Installed A/B (1-2 solves, highest product information).** Run `7b8c` (and/or `4086`) through
the exact system8 `W1-3__12in` case configuration: same cabinet, pose, 12-inch proxy and LR4 900
declaration. Compare with the stored `cd7f` case.
- Questions answered: does the free-standing W1 lead survive mounting; what is the installed DI step;
  where is the null for each polarity.
- Mind the scale: the 457 mm mouth nearly fills a 470-510 mm cabinet, so in H the cabinet edge *is*
  the mouth termination. That is the largest unmodelled effect in every free-standing number above.

**E2. Controlled geometry, 2×2 factorial plus one aspect control, at verify fidelity.**
- The cells are width {420, 456.78} × V package {4086, r2}, plus `w420_h288.5`.
- The (456.78, V4086) cell already exists at verify. Re-solve it once only as a determinism check.
- Run at verify fidelity so the comparison never mixes grids. The 0.1° screen threshold is about
  1.3σ for a difference of two screen values.
- Pre-registered predictions (from section 3.3; the tolerances are declared, not confidence
  intervals): `w420` gives H RMS +0.44 ± 0.2 and W1 +0.25; `v_r2` gives V RMS +0.15 ± 0.1 and H RMS
  −0.1. Interaction prediction: none detectable (|Δ| < 0.1).
- A result outside these ranges means the surrogate is wrong, and that is itself informative.
- Report the E0 crossover block for every cell.

**E3. Basin follow-up, only if E2 behaves as predicted. Choose one of:**
- (a) `winner_basin_v1` with **width 430-495**. The plan's 420-470 leaves only about 10 mm above the
  current top-decile widths (449-460). The linear surrogate cannot show where the curve bends, so
  widen the box: then a wall shows up as evidence instead of being built in, as happened in r2. The
  product box is 500 and soft. Height 295-330; leave `g_apex_shift_v` free. Run the sigma sweep as
  usual.
- (b) Preferred once C13 is fixed: CMA-ME on the same seed, with descriptors (H width at 900 Hz,
  depth) and objective W1. The output is the owner's trade menu, not one point.

**E4. Freeform.** Defer, unless the OSSE re-seed adds an H mouth-flare lever and keeps L ≥ 220
(C10). Biradial stays a reference.

**E5. Scoring and brief.** This is an owner decision, not an agent decision. Requirement 5 is
written, unscored, and contradicted by the brief text ("V free to widen"). The low-risk route:
1. Keep the E0 crossover block report-only for one campaign.
2. Then, if the owner wants it, create a new brief identity whose V corridor gets woofer-derived
   anchors at ≥ 1200 Hz (via `target_profile.patch_brief`) and an `E_level` 900 Hz diagnostic.
3. Never rank it against the current W1 or J cohorts.

**E6. System path.** Keep the plan's S0-S4 gates, with three changes:
- Start DSP fitting from the −1 polarity.
- Estimate the horn acoustic-centre offset from the solve (the throat sits about 276 mm behind the
  mouth plane) before choosing a delay grid.
- Treat a 1.2-1.5 kHz crossover with a 12-inch woofer as a real alternative. It roughly halves the DI
  step in the piston model, but it costs woofer breakup margin and horn V control. Measure it; do not
  assume either way.

Dropped from the plan: the `k105` control (C12). r4 stays held, as the plan says.

## 6. Decisions for the owner (replaces plan §9)

1. **Crossover goal:** confirm that requirement 5 governs. The horn's V (and H) should widen
   *toward* the woofer at the crossover, so 99° V at 900 Hz is "too narrow if anything", not a
   failure.
2. **Pick a point on the W1 vs crossover-match front** (section 3.4), or authorise the CMA-ME menu
   (E3b) to show it.
3. Approve E0 (CPU fixes plus the report-only crossover block), then E1 (installed A/B) **before**
   E2.
4. Approve E2 as a 2×2 + 1 at verify fidelity, with the pre-registered predictions.
5. Carry the trio (`4086`, `5f97`, `7b8c`) rather than a single "winner" into any build. Default
   build candidate: `7b8c`.
6. Crossover window: keep 800-1100 Hz, or let measurement test 1.2-1.5 kHz with a 12-inch woofer.

## 7. Literature status (what is and is not held locally)

| Claim used here | Local source and access | Status |
|---|---|---|
| Mouth-size relation, A ≈ 0.9 B | KH-001, `SRC-KEELE-US4308932A` (patent) | primary, scoped to biradial; used here only as a family-local empirical fit |
| Smooth DI/power response predicts preference | `SRC-TOOLE-13686`, `SRC-OLIVE-12847`/`12794` | **abstract only**: direction, not thresholds |
| CTA-2034 listening window/SPDI definitions | `SRC-CTA-2034B` metadata; `metrics/spinorama.py` implements the cut-computable subset | definitions only; no compliance claim |
| DI matching at the crossover (Geddes-style practice) | not held; route `system_crossover_phase_centre` is **PARTIAL** in the literature packet | practitioner consensus, labelled as such; section 3.1 rests on computed pistons, not on this |
| Finite-enclosure horn optimisation | `SRC-GU-1017743JAES20220265` | abstract only |
| Mouth edge ~λ/4 | `SRC-GEDDES-6998` | abstract only |

## 8. What still holds from the plan

- The identity and cohort rules.
- No system claim from a free-standing ideal-source horn.
- r4 stays held; no more budget on the compact Crowe-X/biradial seeds.
- `finish_start` is inert.
- The S0-S4 measurement ladder and its falsifiers.
- No termination claim from these runs.

## 9. Reproduce

From `C:/Users/hunte/Hrns/hornlab-search`, with production `.venv`. The scripts read only.

```powershell
.venv\Scripts\python.exe docs/evidence/queue_audit_2026-12-11/review_scripts/xo_dir.py runs/20261211T144842Z-screen-f95f7c/verify/designs/4086770a3c43
.venv\Scripts\python.exe docs/evidence/queue_audit_2026-12-11/review_scripts/xo_match.py
.venv\Scripts\python.exe docs/evidence/queue_audit_2026-12-11/review_scripts/keele_cal.py
.venv\Scripts\python.exe docs/evidence/queue_audit_2026-12-11/review_scripts/local_fit.py
.venv\Scripts\python.exe docs/evidence/queue_audit_2026-12-11/review_scripts/pareto.py 20261211T144842Z-screen-f95f7c 20261211T022459Z-screen-c0ec91 20261211T011003Z-screen-24eb2d 20261211T003653Z-screen-b5551e
```

The tooling-defect check (C6) uses `.venv\Scripts\python.exe -m hornlab_search.cli narrow --run runs/20261211T022459Z-screen-c0ec91 --widen --out <scratch>.yaml`,
which writes only the `--out` file. It reports 0 changes, and `families.param_get('FREEFORM', row['params'], 'g_width_mm')` raises `KeyError`.
