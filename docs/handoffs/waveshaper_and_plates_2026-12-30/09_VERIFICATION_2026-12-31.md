# 09 Independent Verification of Waveshaper, Plates, and Two-Way Assumptions

**Date:** 2026-12-31 · **Branch:** `task/101-lensguide-two-way` (from `origin/main` `2de544ce`, PRs 95–99 merged)  
**Parent integrator:** `task/101-lensguide-two-way` orchestrator thread  
**Validation status:** Job 1 baseline + independent verification complete (CPU only; no complete-speaker BEM solve, no GPU run, zero changes in `hornlab_search/`). Stopped at Job 1 checkpoint awaiting owner OK.

![To-scale assembly check and physical mouth-height ceiling](figures/job1_assembly_and_mouth_limits.png)

![Baseline combined H and V directivity maps, 500 Hz to 11 kHz](figures/job1_baseline_beam_maps.png)

---

## 1. Baseline Reproduction on `main` (Unedited Terminal Bytes)

Executed from the clean repository root on `task/101-lensguide-two-way` (`2de544ce`):

```text
$ scratch/env/bin/python docs/evidence/macdonald_method_checks_2026-12-30/scripts/verify.py
OK    3D, 4 mm gap, 5 ripples, finer mesh: largest change dB         expected under 0.3              got 0.09  (0.2 3.3 2.6 2.4 against 0.3 3.2 2.5 2.3 dB)
OK    same: lowest load at 9.8 kHz                                   expected 0.64                   got 0.64 and 0.64
...
OK    his chart, circle_to_square, both: median difference dB        expected under 1                got 0.15  (worst single point 1.2)
31 checks, 31 OK, 0 to look at, 0 groups crashed

$ scratch/env/bin/python docs/evidence/two_way_solves_2026-12-29/solves.py restore
557 files written, 37 already there and equal

$ scratch/env/bin/python docs/handoffs/waveshaper_and_plates_2026-12-30/scripts/spacing_sweep.py docs/evidence/two_way_solves_2026-12-29
spacing  650 Hz                  700 Hz                  750 Hz                  800 Hz                  850 Hz
 280 mm  1.70   55- 72  0.53 wl  1.65   52- 76  0.57 wl  1.75   50- 81  0.61 wl  1.78   54-111  0.65 wl  1.75   50-134  0.69 wl
 310 mm  1.90   54- 65  0.59 wl  1.90   50- 70  0.63 wl  1.99   46- 76  0.68 wl  2.00   50-107  0.72 wl  1.99   46-134  0.77 wl
 330 mm  2.02   52- 64  0.63 wl  2.04   46- 66  0.67 wl  2.14   44- 72  0.72 wl  2.14   48-106  0.77 wl  2.15   44-136  0.82 wl

$ scratch/env/bin/python docs/handoffs/waveshaper_and_plates_2026-12-30/scripts/delay_check.py .
   B1_12p@12/280/+0/full        driver exit 179 mm behind the box front = 0.52 ms | solved, 600 to 1000 Hz: 0.48 to 0.49 ms
   spk_lt_load@12/280/+0/full   driver exit 184 mm behind the box front = 0.54 ms | solved, 600 to 1000 Hz: 0.50 to 0.51 ms
   tune_w2_1@12/250/+0/full     driver exit 125 mm behind the box front = 0.36 ms | solved, 600 to 1000 Hz: 0.34 to 0.35 ms
   B1_12p                       driver exit 134 mm behind the box front = 0.39 ms | solved, 600 to 1000 Hz: 0.34 to 0.36 ms
   W3_12p                       driver exit 116 mm behind the box front = 0.34 ms | solved, 600 to 1000 Hz: 0.29 to 0.31 ms
   solved minus drawing: -0.032 ms on average, -0.040 to -0.022
   Our assembly: sound path from driver exit to box front 20 + 88.4 + 124.7 = 233 mm = 0.68 ms. Woofer delay to start with, horn flush: 0.65 ms, plus the path inside the real driver.
```

---

## 2. Independent Verification Methods (Zero Reliance on `sheet.py` / `thick_part.py`)

All proof numbers below come from standalone solvers written from scratch in pure `numpy` + `scipy.sparse` (no imports of `sheet.py`, `thick_part.py`, `loop.py`, `throat_load.py`, `spacing_sweep.py`, `delay_check.py`, or `scikit-fem`):

1. **1D exact conical-frustum `ABCD` transfer-matrix chain + 2D polar Rayleigh rectangular-mouth radiation integral** (with Karal step-discontinuity inertance and Levine-Schwinger freestanding correction), validated first on stored horn **B1**'s actual inner-wall geometry (`wall.npy`, `S_throat = 1017.7 mm²`, `414.5 × 278.1 mm` inner mouth) against B1's stored GPU BEM `z_throat` (`mean |ΔRe(Z)| = 0.156`, `median = 0.119` across 500–2000 Hz; `0.569` vs `0.516` at 826 Hz).
2. **Intrinsic P1 triangular 2-manifold Laplace & Helmholtz solver** and **conformal 6-tet-per-hex P1 3D tetrahedral Helmholtz solver** (`scipy.sparse.linalg.spsolve`), benchmarked on a 3D straight duct (`0.038 dB`, `Z = 1.0002 + 0.0003j` at 2 kHz) and closed-form annular bend.
3. **Bode log-frequency gain-phase integral** for minimum-phase vs excess-phase decomposition on stored 12-inch and 10-inch BEM two-way fields (`docs/evidence/two_way_solves_2026-12-29`).

---

## 3. Complete Verification Table: Top Five First, Then All Assumptions (`08_ASSUMPTIONS.md`) and Claims (`06_VERIFY_AND_CONTINUE.md`)

### A. The Top Five Assumptions (`A7, A3, B1, A9, B6`)

| ID | Assumption | Verdict | Our Number | Why |
|---|---|---|---|---|
| **A7** | Without plates the driver is badly loaded near XO (and plates fix it) | **FAIL** (both halves need nuance) | Slot alone @ 800 Hz: `Re(Z) = 0.061` (no plates), `0.053` (16 smooth), `0.054` (16 rippled). Full chain @ driver exit: resonant spike `Re(Z) = 24–39` @ 700 Hz, dip `0.21–0.25` @ 1–1.2 kHz | The `9×95 mm` slot loads poorly at 800 Hz because the walls jump straight to `80°×50°` (`f_c ≈ 2.1 kHz`), **and thin plates inside those same `80°` walls do not fix 800 Hz loading**; worse, the `108 mm` squeezed nose+waveshaper pipe (`1018 → 503 → 760 mm²`) creates a quarter-wave impedance spike near 700 Hz and trough at 1.1 kHz for all three plate versions. |
| **A3** | The hand-drawn nose pushes the 40 mm ring evenly to 16 kHz | **FAIL** | Ring unevenness `3.54 dB / 3.31 mm` @ 11.6 kHz, `3.92 dB / 3.06 mm` @ 12.7 kHz; driver-exit `Re(Z) = 0.01 + 0.17j` @ 14.0 kHz | In our coupled 3D tetrahedral solve of the drawn nose (`1018 → 1134 → 481 → 503 mm²` 2:1 squeeze around a blunt ellipsoid) + non-axisymmetric waveshaper, the 11.62 kHz `(0,1)` radial mode and `m=2` azimuthal ring reflection break ring uniformity above 10 kHz and create a reflective choke (`Re(Z) → 0.01`) near 14 kHz. |
| **B1** | 300–340 mm works for **our** horn (and fits 800–1000 Hz) | **FAIL** for 800–1000 Hz (conditional at 700 Hz, B1 proxy only) | Drawn outer mouth `315.0 mm`; max mouth at `S ≤ 0.7λ` (5 mm strip): **12"** `360 / 274 / 208 / 154 mm` and **10"** `415 / 329 / 263 / 209 mm` at `700 / 800 / 900 / 1000 Hz` | `330 mm` works only near `700 Hz` (`0.67λ`, V beam `46–66°` on B1 proxy); at `800–850 Hz` (`0.77–0.82λ`) B1+12" blooms vertically to `106–136°` with off-axis holes, and our `315 mm` outer mouth physically prevents `S ≤ 0.7λ` above `745 Hz` on a 12-inch (`818 Hz` on a 10-inch). |
| **A9** | Steady 80×50° to 16 kHz is possible | **NOT TESTED** as full assembly (**FAIL** on current first-pass nose+seam) | Clean quarter waveshaper `3.42 dB` to 16 kHz & `7.6 mm` channels (`f_cross = 22.6 kHz`), **but** real seam clamp gives `5.27 dB` @ 13.5 kHz and nose gives `3.92 dB` @ 12.7 kHz | Channel cross-mode physics allows 16 kHz (`<8 mm` channels keep `λ/2` above 21.4 kHz, beating Celestion's 14 mm / 12.2 kHz limit), **provided** the nose choke (A3) and top/bottom seam collision (A4) are redesigned first. |
| **B6** | Stored 12-inch BEM solve acts like a wide ideal piston (wider than real cones) | **PASS** | Stored 12" BEM + 420 mm box @ 898 Hz: `-1.75 dB @ 30°`, `-6 dB` H BW `117.5°` (`-3 dB @ 30°` at `1515 Hz`); 3 lab 12" tests: `-3 dB @ 30°` at `900–1000 Hz` (`~93°` `-6 dB` BW) | Real curved/flexing 12-inch cones narrow ~1.5× earlier in frequency than our rigid-piston BEM woofer (`117.5°` vs `~93°` at 900 Hz; stored 10-inch BEM is `180°` to 1 kHz), making real H directivity matching at 800–1000 Hz easier than raw BEM fields imply. |

### B. Remaining Waveguide Assumptions (`A1, A2, A4–A6, A8, A10–A13`)

| ID | Assumption | Verdict | Our Number | Why |
|---|---|---|---|---|
| **A1** | Two parts (waveshaper + plates) joined at a slot | **PASS** | Patent Figs 5–6 & 10–11, AES 2023 Fig 7, cutaway photos match 1:1 | Confirmed across GP Acoustics `US11626098B2`, MacDonald 2022/2023, and Celestion hardware photos. |
| **A2** | Slot curved to 50°, 95 mm tall, 9 mm wide | **FAIL** (unconfirmed & too narrow for load) | `95×9 mm` = `855 mm²` (`760 mm²` air), slot `Re(Z) = 0.061` @ 800 Hz; flat 95 mm slot gives `4.85 dB / 3.24 mm` in 3D tet | Owner has not confirmed 95 mm / 50°, and `9 mm` width following a `503 mm²` ring creates a severe 700 Hz pipe resonance and low crossover loading; curving to the vertical coverage angle is sound in principle, but dimensions must follow woofer/mouth sizing. |
| **A4** | Two halves may be treated as closed symmetry walls at top & bottom seam | **FAIL** | Unclamped air walls self-intersect by `-2.12 mm` across `z=0`; non-overlapping seam (`z_center ≥ 2.2 mm`) worsens slot to `5.27 dB / 2.33 mm` @ 13.5 kHz | The `3.5 dB` quarter-model result hides a `2.12 mm` physical collision between left and right passages at the top/bottom seam; flattening ripples to clear a `0.4 mm` core bridge spoils path correction at the slot ends unless a real solid septum/tapered seam is designed into the Laplace domain. |
| **A5** | First pass quarter-model waveshaper: `3.5 dB` and `1.8 mm` to 16 kHz | **PASS** (for idealized quarter model only) | `3.42 dB` worst SPL range (@ 11.92 kHz, median `0.23 dB`) and `1.66 mm` worst path error across 121 freqs (2–16 kHz) in 3D P1-Tet | Confirmed by our independent 8,484-node P1 tetrahedral Helmholtz solver (without nose or seam clamp). |
| **A6** | Plate ripples can come from a flat 1-channel model (`0.1 dB` smooth, `0.3 dB` rippled) | **FAIL** | Real 3D fanned channel (`4.7 → 7.6 mm` gap) @ 16 kHz: **smooth** `0.71 dB / 0.12 mm`, **3-ripple** `1.13 dB / 0.19 mm` | For a `9 mm` slot, 3 ripples of period `16–19 mm` in a `4.7–7.6 mm` widening gap (`L/gap = 2.4–3.4 < 5`) are **worse** than smooth plates in both 2D (`0.26` vs `0.09 dB`) and 3D (`1.13` vs `0.71 dB`). |
| **A8** | 17 channels, gap ≤ 8 mm (`5.4 mm` where rippled) | **PASS** (cross-mode) / **FAIL** (ripple ratio) | Max gap `7.6–8.0 mm` → cross-mode `f_c = 21.4–22.6 kHz > 16 kHz`, but `L_rip / gap = 16 / 6.5 = 2.5` | Keeping channel height ≤ 8 mm prevents the half-wave cross-mode up to 16 kHz, **if** ripples are omitted (smooth plates) or shortened only where `gap ≤ 3.2 mm`. |
| **A10** | Thermoviscous losses in thin gaps can wait (~0.7 dB @ 16 kHz) | **PASS** | Kirchhoff boundary-layer loss @ 16 kHz: `0.717 dB` in waveshaper (`88.4 mm`, `4 mm` gap) + `0.336 dB` in plates (`56 mm`, `5.4 mm` gap) = `1.05 dB` total | Smoothly monotonic gentle HF shelf (`0.37 dB` @ 2 kHz → `1.05 dB` @ 16 kHz), easily compensated in free DSP EQ without altering geometry. |
| **A11** | Rigid walls, no nonlinear distortion at home SPL | **NOT TESTED** | Analytic throat peak air particle velocity @ 112 dB/1m ≈ `3.1 m/s` (`~144 dB` internal throat SPL) in `503 mm²` ring | Wall vibration with ≥2 mm printed skins is minor, but `503 mm²` ring squeeze doubles throat particle velocity (+6 dB nonlinear air distortion); physical print + measurement required. |
| **A12** | Joint goals: `2 dB`, `1 mm`, `0.75` ring load, `≥700 mm²` area | **FAIL** on current first-pass (`503 mm²`, `0.63` load) | Ring area `502.7 mm² < 700 mm²`; ring load grating dip `Re(Z) = 0.631` @ 10.20 kHz (5 even ripples) | The `700+ mm²` minimum area goal is right (and should be `≥1018 mm²` = no squeeze below 1.4" exit!), which the current `40 mm × 4 mm = 503 mm²` ring violates by 2×. |
| **A13** | Outer walls `80×50°` with `105 mm` side roll, mouth `~466×315 mm` | **FAIL** (unsolved & too tall for 800–1000 Hz) | Outer mouth `472 × 315.0 mm` (`inner 466 × 302 mm`, `wall 3 mm`); 3D un-plated curved-slot blooms to `128° H` @ 12.7 kHz | Meets geometric section check (top 11.6 mm ahead of sides), **but** `315 mm` height blocks 800–1000 Hz `0.7λ` spacing on 12-inch (and ≥830 Hz on 10-inch), and immediate `80°` straight walls starve 700–1000 Hz loading. |

### C. Remaining Two-Way & Workflow Assumptions (`B2–B5, B7–B11, C1–C4`)

| ID | Assumption | Verdict | Our Number | Why |
|---|---|---|---|---|
| **B2** | Moving a solved woofer/horn on paper is accurate enough for screening | **PASS** (small shift / flush horn move) / **WARN** (large mixed shift) | Real BEM vs solve (`lt_base → lt_S240`, `+20 mm` V): horn V RMS diff `0.16 dB`, woofer V `0.89 dB`; (`B1 250 → 280 mm` + `45 mm` Z): `1.89–2.08 dB` | Moving a separately solved horn flush over a cabinet (December `crossover_map.py`, 126/134 verdicts) is reliable for screening ±20–40 mm, whereas large simultaneous V+Z shifts alter cabinet-top diffraction by ~1–2 dB and require final BEM confirmation. |
| **B3** | Horn edge flush instead of 60 mm ahead changes little once delay is fixed | **FAIL** (unverified diffraction; travel-time only) | Real BEM `10 mm` Z shift (`lt_base → lt_back10`): `0.29–0.38 dB` RMS polar change; `60 mm` retract onto box top is `6×` larger | Pure phase shift changes by `0.01 dB` when delay is updated, **but** retracting the lower horn lip 60 mm back directly next to the cabinet top edge changes box-edge diffraction and woofer reflection — unverified until solved flush. |
| **B4** | Woofer delay = sound path inside horn minus ~0.03 ms (channels flattened first) | **PASS** | Independent Bode gain-phase integral on `B1_12p_280`: `0.490–0.501 ms` across `600–1068 Hz` vs `0.521 ms` geometric (`-0.026 ms` offset); raw unflattened phase gives `0.228–0.256 ms` | Confirmed and **reconciles `alignment_study.py`'s `0.25 ms`**: raw unflattened horn pressure rises ~8 dB/oct across 600–1000 Hz, adding `+70°` (`~0.25 ms`) minimum-phase lead that disappears once DSP flattens both passbands. |
| **B5** | Internal compression-driver path adds a fixed extra delay | **PASS** | Typical 1.4" phase-plug + exit tube `25–45 mm` → `+0.07 to +0.13 ms` pure delay below 10 kHz | True physical constant for a given compression driver; must be added to `0.65 ms` when crossing to a real driver. |
| **B7** | Cross near 700 Hz (owner wants 800–1000 Hz; `system_best.py` says 440 Hz) | **FAIL** (do not lock 700 Hz or 440 Hz) | `system_best.py` scores horn-alone V only ≥2 kHz & zero loading; 800–1000 Hz works if mouth height ≤ `208–274 mm` (12") or `209–329 mm` (10") | Neither 440 Hz (blind score) nor 700 Hz (forced by oversize 315 mm first-pass mouth) should be locked; vary woofer, mouth height, spacing, XO, slopes, and delay together (Job 3). |
| **B8** | A 1.4-inch driver survives 700–900 Hz at home SPL if properly loaded | **PASS** (at ≥800 Hz & `Re(Z) ≥ 0.5`) / **WARN** (at 700 Hz & `Re(Z) = 0.10`) | At 112 dB/1m peak (`-6 dB` LR4 @ XO): dome `x_pk = 0.116 mm` @ 700 Hz/`Re=0.10` vs **`0.040 mm`** @ 900 Hz/`Re=0.50` (`2.9×` less excursion!) | Crossing at 800–1000 Hz with good throat loading (`Re(Z) ≥ 0.5`) cuts 1.4" diaphragm excursion nearly 3× compared to 700 Hz at poor load, keeping HF1440-class drivers well inside linear travel at home levels. |
| **B9** | Box `420 × 620 × 420 mm`, woofer axis `170 mm` below top | **FAIL** as a fixed constraint | `170 mm` top margin wastes `7 mm` over a `158 mm` 12" frame (`34.5 mm` over a `130.5 mm` 10" frame!), forcing +7 to +35 mm excess spacing | Cabinet top margin above the woofer must be minimized (`R_frame + 5..10 mm`, or shared front baffle) so vertical driver spacing can reach `0.6–0.7λ` at 800–1000 Hz. |
| **B10** | "Not ahead of the box" means horn front edge flush or behind (`≤ 0 mm`), 0% cone hidden | **PASS** | `front_edge_ahead_of_box = 0.0 mm`, `0%` cone hidden | Binding owner rule (2026-12-31). |
| **B11** | Listening distance 3 m, ears level with horn (`-0.05 ms` vs 10 m) | **PASS** (minor sensitivity, state explicitly) | Exact geometry @ `S = 330 mm`: `Δτ(3 m) = 0.053 ms` (`0.035 ms` vs 10 m solve); @ `S = 250 mm`: `0.030 ms` | Small, deterministic geometric correction (`<10°` phase at 850 Hz); state reference distance alongside every delay. |
| **C1** | Design driver load of the whole chain before beam details | **PASS** | Current chain has `Re(Z) = 24–39` organ-pipe peak @ 700 Hz and `0.21` dip @ 1.2 kHz | Confirmed: fixing the `1018 → 503 mm²` choke and initial post-slot flare angle is prerequisite #1 before rippling anything. |
| **C2** | Split simulation at slot and plate ends (`ρc` termination per piece) | **FAIL** below 4 kHz / **PASS** above 6 kHz | Full chain vs `ρc`-terminated waveshaper differs by `>10×` in `Z` below 3 kHz (`Re(Z) = 0.05–39` vs `0.63–1.0`) | `ρc` outlet is valid only for high-frequency wavefront shaping (6–16 kHz); below 4 kHz and at the nose-to-waveshaper joint (10–16 kHz), pieces strongly reflect into one another and must be coupled. |
| **C3** | Horn B1 is the baseline to beat, excluded above 11 kHz | **PASS** | B1 GPU vs CPU @ 12.7 kHz: `70°` vs `61°` H (`≤ 2°` diff below 11.3 kHz) | Valid yardstick from 500 Hz to 11 kHz until B1's 12.7 kHz mesh/solver discrepancy is settled. |
| **C4** | Branch setup (was PR 98 branch, now `main`) | **PASS** (updated) | PRs 95–99 merged into `main` (`2de544ce`); all handoff pages updated to branch from `origin/main` | Old unpack instructions removed across `waveshaper_and_plates_2026-12-30/`. |

### D. The Eight Claims in `06_VERIFY_AND_CONTINUE.md`

| # | Claim | Verdict | Our Independent Number | Why |
|---|---|---|---|---|
| **1** | MacDonald's metric method works on his test shapes in simulation | **PASS** | Bare channel-wedge (P1 triangular FEM): `2.46, 6.25, 12.25 dB` @ `3, 4, 5 kHz` (claimed `2.5, 6.3, 12.3 dB`); min stretch `0.733` (Fig 58: `0.73`) | Independently reproduced within `0.05 dB` with zero shared code. |
| **2** | Stretch `s_n` is `way here / longest way`, the reciprocal of printed Eq 13 | **PASS** | 90° bend `r = 60..100 mm`: `s_n = 0.608` (analytic `0.600`), raw `|∇ξ|` normalized `= 1.645` (`1.667 > 1`) | Confirmed both analytically (`|∇u| = 2/(πr)`) and numerically. |
| **3** | First pass quarter waveshaper (`4 mm` gap, 5 ripples): `10.7 → 3.5 dB`, `1.8 mm` to 16 kHz | **PASS** (idealized quarter domain only) | P1 3D-Tet (125 freqs): bare `9.75 dB / 5.97 mm` → 5-ripple `3.42 dB` (@ 11.92 kHz), `1.66 mm` to 16 kHz (`3.47 dB` @ 16.5 kHz); min load `0.631` @ 10.2 kHz | Confirmed on the quarter midsurface with closed symmetry walls — **but** invalidated in hardware until A3 (nose) and A4 (seam collision) are fixed. |
| **4** | A thick gap delivers `1 - 2.2 (gap / L)²` of a ripple's extra path | **FAIL** (direction right, coefficient `2.2` overstates loss) | 3-ripple 2D strip (`gap = 5.4 mm, L = 20 mm, A = 2.84 mm`): extra-path delivery `91.7%` (`90.4%` @ 2 kHz, `92.5%` @ 4 kHz) vs formula `84.0%` (`~1 - 1.15 (gap/L)²`) | Evanescent corner-cutting is real and quadratic in `gap/L`, so `L ≥ 5–7 × gap` remains good design practice, but our normal-offset 2D FEM delivers `91.7%` rather than `84–85%` at `gap/L = 0.27`. |
| **5** | Up to 15 mm of slot, plates add nothing side-to-side at 80° | **FAIL** in 3D | 3D curved-slot (`95 mm`, 50° V × 80° H, `R_out = 135 mm`) **without plates**: `89×41°` @ 8 kHz, **`128×60°` @ 12.7 kHz** (H bloom/split!) for `w = 9, 10, 15 mm`; slot `Re(Z)` @ 800 Hz `= 0.062–0.093` | The 2D flat check missed **3D astigmatic cross-coupling** between the `50°` curved vertical fan (`apex x = -23.9 mm`) and `80°` horizontal walls (`apex x = +85 mm`): without plates isolating vertical slices, the 3D un-plated horn pinches vertically at 8 kHz and blooms to `127–128° H` at 12.7 kHz! Smooth plates fix slice isolation without needing ripples at `w ≤ 12 mm`. |
| **6** | Curved and flat 95 mm slots are equally hard across shape families | **FAIL** (depends strongly on family & ring diameter) | Cosine-blend (`40 mm` ring): curved `s_n = 0.850` (`13.1 mm` extra) vs flat+belly `0.600` (`38.7 mm`); Oclee-Brown arc (`60.5 mm` ring): flat `0.752` (`22.8 mm`) vs 50°-curved `0.400` (`54.3 mm`) | Which slot needs less path correction reverses depending on ring diameter (`40` vs `60.5 mm`) and base surface law; curved 50° is favoured with a `40–48 mm` ring, whereas Oclee-Brown's `60.5 mm` constant-length arc favours a flatter slot unless pre-bowed. |
| **7** | The iterative loop stalls on our shape; ripple length is the lever | **PASS** (with bug fix noted) | `loop.py` unweighted `1/g`: `R1 2.19 → R2 2.16 → R5 2.23 dB` (regresses); Jacobian-corrected `(du/da)/g`: `R1 2.19 → R2 2.01 → R5 1.99 dB` (converges, plateaus at `~2.0 dB`) | We found an integration bug in `loop.py` (averaging `1/g` over `da` instead of `du = (du/da)da`, causing Round 5 to regress on 3D curved grids), **and** fixing it confirms that 5 ripples over 85 mm still plateau at `~2.0 dB` — ripple count/period vs depth remains the primary lever. |
| **8** | Makers' 12–13 kHz ceiling matches `λ/2` across their ~14 mm channels | **PASS** | `225 mm / 16` channels `= 14.06 mm` → `f_{λ/2} = 12.20 kHz`, matching AES 2023 p. 6–7 & Fig 12's `12.3 kHz` `14 dB` slot spike and beam pinch | Arithmetic and physical mechanism match the 2023 paper; keeping every passage and channel `≤ 7.6–8.0 mm` pushes `f_{λ/2}` above `21.4 kHz`. |

---

## 4. Three Biggest Objections to the Current First-Pass Design & Plan

1. **Objection 1 — Geometric & Acoustic Mismatch at 800–1000 Hz (`315 mm` Mouth + `330 mm` Spacing):**  
   The drawn horn has an outer vertical mouth of **`315.0 mm`** (`302 mm` inner + rolled `3 mm` wall) on a cabinet with `170 mm` top margin (`S = 330 mm`). At the owner's target **`800–1000 Hz` crossover**, `330 mm` is **`0.77λ` to `0.96λ`**, causing severe vertical lobing and off-axis holes (`44–136°` vertical swing). Keeping `S ≤ 0.7λ` flush with a `5 mm` strip caps outer mouth height at **`274 → 154 mm` on a 12-inch** and **`329 → 209 mm` on a 10-inch** across `800–1000 Hz`. Designing the horn forward from an arbitrary `95 mm` slot into a `315 mm` mouth guarantees failure at 850–950 Hz; we **must** run the joint spacing/crossover/mouth-height map (Job 3) first and size the mouth backward from the woofer.
2. **Objection 2 — Unsolved 2:1 Ring Choke + Immediate `80°×50°` Wall Jump Ruin Driver Loading at Both Ends of the Band (`A7` + `A3`):**  
   Squeezing a `36 mm` (`1018 mm²`) driver exit down `2:1` into a `40 mm × 4 mm` (`503 mm²`) ring around a blunt hand-drawn ellipsoid nose, running `88.4 mm` to a `9×95 mm` (`855 mm²`) slot, and jumping immediately into straight `80°×50°` conical walls creates **two severe impedance faults**: (a) at low frequency, a quarter-wave pipe resonance spike (`Re(Z) > 20` near `700 Hz`) followed by an under-loaded trough (`Re(Z) = 0.21–0.25` at `1000–1200 Hz`) **regardless of whether plates are absent, smooth, or rippled**; and (b) at high frequency, a `3.92 dB` ring mode and `Re(Z) = 0.01` reflection notch at `12.7–14 kHz`. Both require eliminating the `2:1` ring squeeze (`S_ring ≥ 1018 mm²`) and giving the post-slot horn walls/fins a controlled initial throat flare (`~15–22°` hyperbolic/exponential start) rather than an abrupt `80°` jump.
3. **Objection 3 — Unbuildable Top/Bottom Waveshaper Seam Collision & Misleading 2D Plate Comparison (`A4` + `Claim 5` + `A6`):**  
   In 3D, the waveshaper's left and right rippled air passages physically **collide through the `z = 0` symmetry plane by `2.12 mm`** at the top and bottom seam; clamping them apart (`0.4 mm` core web) degrades slot unevenness from `3.42 dB` to **`5.27 dB` at `13.5 kHz`** unless the seam bridge/taper is included inside the Laplace design domain from the start. Conversely, in Part B, the 2D flat check wrongly equated "no plates" with "smooth plates": in 3D, **no plates** suffers astigmatic vertical-to-horizontal cross-coupling (`128° H` bloom at `12.7 kHz`), **smooth plates** hold `0.71 dB` to `16 kHz` while isolating the vertical slices, and the current **3-ripple plates** (`L/gap = 2.5`) actually worsen channel unevenness to `1.13 dB`!

---

## 5. Delay Statement (Mandatory Geometry + Filter Rule)

- **Current drawn assembly (flush with box front, `0 mm` overhang):** internal acoustic path `= 20.0 mm` (nose) `+ 88.4 mm` (waveshaper mean streamline) `+ 124.7 mm` (slot to mouth front plane) `= 233.1 mm` (`0.680 ms` at `343 m/s`). Subtracting the `-0.032 ms` minimum-phase flattened wavefront-curvature offset gives **`0.65 ms + compression-driver internal path`** at `10 m` (`0.60 ms + driver` at `3 m` listening distance on horn axis, `S = 330 mm`).
- **Fore-aft sensitivity:** `±0.029 ms` per `10 mm` horn setback/advance (`+` delay on woofer when horn moves back).
- **Proxy beam maps shown above (stored BEM horn B1 moved `60 mm` back to sit flush, `238.6 mm` throat-to-mouth):** **`0.67 ms`** woofer delay (`10 m`, LR4 equal acoustic slopes after minimum-phase on-axis EQ).

---

## 6. Ten-Line Recommendation for Next Steps (Awaiting Owner OK)

1. Do **not** solve or optimize the `315 mm`-tall / `330 mm`-spaced first-pass assembly as drawn: it cannot cross cleanly in your `800–1000 Hz` target band on a 12-inch (`0.77–0.96λ`) and has a `2:1` ring squeeze plus a `2.12 mm` seam collision.
2. Proceed next to **Job 2 (focused primary-source research)** on joint spacing/crossover/delay design, waveshaper+horn low-frequency acoustic loading (`700–1000 Hz`), and patent/literature round-exit-to-annulus nose + seam terminations.
3. Immediately follow with **Job 3 (extend `crossover_map.py`)** to run on the cloud stored 12-inch and 10-inch BEM archives (`docs/evidence/two_way_solves_2026-12-29`), varying woofer size (`10"` vs `12"`), mouth height, spacing, crossover (`500–1200 Hz`), filter slopes (including asymmetric acoustic orders), delay, and level together.
4. Score Job 3 on the **entire H and V combined beam maps from 500 Hz upward** (penalizing off-axis holes, secondary lobes, tilt, and width wobble) plus throat loading, and cross-validate on held-out multi-position solves (`spk_long_S230/S240/back10`, `B1 250/280`) before trusting its map.
5. Carry **both a 12-inch and a 10-inch flush layout** into Job 4 (`0%` cone hidden, minimal box-top margin `R_frame + 5..8 mm`): expect ~`220–265 mm` outer mouth height (`S ≈ 255–295 mm`) so `800–950 Hz` stays inside `0.62–0.70λ`.
6. Fix the **driver load chain first** in Job 4 (1D T-matrix proven on B1): remove the `2:1` squeeze (`S_ring ≥ 1018 mm²`, e.g., `Ø58 mm × 5.6 mm` ring → `12–15 mm` slot) and replace the abrupt `80°` post-slot jump with a controlled initial throat flare so `Re(Z) ≥ 0.45–0.60` across `750–1000 Hz` with no resonant spike above `1.8`.
7. Redesign the **nose and top/bottom seam together** in 3D: a matched-area streamlined ogive nose (`S(x) ≥ 1018 mm²`) with integral top/bottom septum dividers starting on the nose cone, eliminating both the `14 kHz` choke and the `2.12 mm` ripple self-intersection.
8. Test **no plates vs smooth plates vs properly-scaled rippled plates (`L ≥ 5 × gap`)** in 3D on equal outlet geometry: our Job 1 3D check already predicts **smooth plates** may beat both *no plates* (which blooms to `128° H` at `12.7 kHz` from 3D astigmatism) and *short coarse ripples* when the slot is `≤ 12–15 mm` wide.
9. Keep all work in small fast CPU part models and existing scripts; make **no** complete-speaker BEM solve, GPU run, or edit under `hornlab_search/` without your explicit yes.
10. **Stop here (end of Job 1):** please review the verification table, the three objections, and the two figures above, and give your OK (plus any preference on 10" vs 12" box width or curved vs flat slot) to proceed through Job 2 and Job 3 to the next stop.
