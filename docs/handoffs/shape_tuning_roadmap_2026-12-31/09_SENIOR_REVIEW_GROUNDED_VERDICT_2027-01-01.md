# 09. Senior Review Verdict: Primary-Paper Grounding, Stress-Test, Mechanical Audit & Exact Proposed Diffs

**Date:** 2027-01-01 UTC · **Branch:** `task/two-way-spacing-xo-workflow` (parent integrator review over `78cb6380`; `main` remains at `2de544ce` PR #99)  
**Status:** Primary-paper & datasheet grounding committed (`04_SOURCES.md`, `MECHANICAL_INPUTS.md`, `KH-068`); **ZERO binding rule/skill files (`AGENTS.md`, `.claude/skills/**`, `docs/START_HERE.md`, `docs/TOOLS.md`, `docs/ACTIVE_STATE.md`, `docs/knowledge/SCORING_REFERENCE.md`) edited and ZERO BEM/GPU solves run pending explicit owner approval below.**

---

## 1. Primary White-Paper, Patent, Standard & Datasheet Audit

Every source was fetched and read directly from primary PDFs, patent texts, or technical notes (zero third-party files committed to the repository; logged in [`04_SOURCES.md`](04_SOURCES.md)).

| Topic & Source | Read Depth | Verified Finding & Direct Impact on Our Code / Proposals |
|---|---|---|
| **Linkwitz (1976)**, *"Active Crossover Networks for Noncoincident Drivers"*, JAES v24 n1 pp. 2–8 | **Full** (7 pp.) | Squared-Butterworth 4th-order (`LR4`, Eqs. 33–38) gives $0^\circ$ phase difference (`p = +1`, $-6\text{ dB}$ at $f_c$) and keeps the main vertical lobe on axis ($\Delta\phi = 0$) once forward-driver physical travel time $\tau = d_2/c$ is delayed (Sec. 5, Fig. 9). `LR2` (Eq. 26) has $180^\circ$ phase shift (`p = -1`) and wide overlap requiring linear driver behavior an octave past $f_c$. |
| **Lipshitz & Vanderkooy (1983)**, JAES v31 n1/2 pp. 2–20 + **Cecchi et al. (2023)**, JAES v71 n9 pp. 526–551 | **Paywalled-NOT-FOUND** (AES `id=4598`, abstract read) + **Sections** (Cecchi pp. 526–542) | Delay-derived subtractive crossovers ($1 - e^{-s\tau} L(s)$, Cecchi Fig. 13a) sum to pure delay on axis but create shallow rolloff on the derived branch and off-axis lobing tilt unless paired with high-order slopes. Cecchi et al. also review Thiele (2007) asymmetric-order alignments, explaining why unequal electrical orders (`LR2/LR4`) require a fractional-period delay offset to restore phase match at $f_c$. |
| **Rane Note 160** (Bohn 2005) & **PURIFI Tech Note** (*Time/Phase Alignment, Acoustic Center, Lobing*) | **Full** | Every transducer/baffle response factors into `minimum-phase response × pure propagation delay`. Minimum-phase flattening EQ strips the minimum-phase tilt while leaving physical propagation delay intact — validating `alignment_study.reconcile_delay` (`0.004–0.006 ms` residual vs raw `speaker_score.phase_delay_tau`, which is biased by `-0.20..-0.26 ms` / `~86°` at `900 Hz` if pasted into an EQ'd speaker). |
| **Smith, Keele & Eargle (1983)**, JBL 4430, JAES v31 n6 pp. 408–422 & **JBL PD700 TechNote v1 n29** | **Full** (15 pp. + 12 pp.) | Open 15" woofer + bi-radial CD horn at `1000 Hz`, $d_1 = 0.40\text{ m}$ ($1.18\lambda$), vertical nulls at $\pm\alpha = \pm\arcsin(\lambda_c/(2 d_1)) = \pm 25^\circ$ ($2\alpha = 50^\circ$ null-to-null arc), matching horn directivity to the woofer's piston directivity in the handover octave. |
| **Horbach & Keele (2007 Part 2)**, AES 32nd Int. Conf. | **Full** (15 pp.) | Exact two-source vertical $-6\text{ dB}$ beamwidth $\theta_{-6\text{dB}} = \frac{360^\circ}{\pi}\arcsin(1/(3 R_\lambda))$ and $\pm 90^\circ$ sidelobe $|\cos(\pi R_\lambda)|$ (Eqs. 2–4, Figs. 2–4). $R_\lambda = D/\lambda = 0.50$ gives $83.6^\circ$ with zero sidelobes; $R_\lambda \in [0.40, 0.60]$ keeps sidelobes $\le -10\text{ dB}$; at $R_\lambda = 0.66\text{–}0.77$ (`Config 6` `265 mm` @ `850–1000 Hz`; `Config 7` `240 mm` @ `950–1100 Hz`), point-source sidelobes reach `-5.2..-3.5 dB` near `±50–75°` unless suppressed by each source's own vertical directivity. |
| **Vanderkooy (2010)** AES Preprint 7992 + **Jacobsen et al. (2004)** JASA 115(4) + **Bellows & Leishman (2023)** JASA 153(6) | **Paywalled-NOT-FOUND** (AES `id=15289`, abstract read) + **Full** (Jacobsen) + **Sections** (Bellows pp. 3404–3413) | Formalizes low-frequency cabinet acoustic-center shift via the Kirchhoff–Helmholtz integral equation: for $ka \ll 1$, surface-pressure dipole moment shifts the apparent center by $\mathbf{r}_c = \mathbf{D}(0)/M$ toward the diffracting cabinet centroid. Verified directly on restored BEM fields (`sloop_tw_B1_12p`, `S = 250 mm`, `105 mm` overhang): at `750–1200 Hz`, `horn_y ≈ -114..-98 mm` and `woofer_y ≈ -344..-396 mm` (`eff_S = 230–291 mm`), whereas at `500 Hz` overhang shadowing + cabinet-asymmetry dipole shift pull `horn_y` up `+69 mm` (`-41.1 mm`) and `woofer_y` down `-116 mm` (`-465.6 mm`), inflating `eff_S` to `424.5 mm` (`428 mm` on dense Config 4). |
| **Olive / Harman `US8311232B2`** (incorporates Olive 2004 Parts I & II) + **ANSI/CTA-2034-A** | **Full** (`US8311232B2`) + **Paywalled-NOT-FOUND** (CTA-2034 normative PDF) | Spinorama defines LW ($0^\circ, \pm 10^\circ\text{ V}, \pm 10/20/30^\circ\text{ H}$), asymmetric Early Reflections (floor $-20,-30,-40^\circ\text{ V}$ vs ceiling $+40,+50,+60^\circ\text{ V}$), PIR, and Sound Power. Regression Eq. (9) ($\text{Pref} = 12.69 - 2.49\,\text{NBD}_{\text{ON}} - 2.99\,\text{NBD}_{\text{PIR}} - 4.31\,\text{LFX} + 2.32\,\text{SM}_{\text{PIR}}$) and Eq. (10) ($\text{SM}_{\text{ON}}$ `4.02` vs $\text{SM}_{\text{SP}}$ `3.58`) prove off-axis/PIR/SP smoothness matters at least as much as on-axis flatness, exposing three blind spots in `joint_map.sum_cost`: (a) floor vs ceiling reflections are lumped symmetrically, (b) `h_xo_rms_db` (`0.4`) is under-weighted vs `v_xo_rms_db` (`1.0`), and (c) no sub-cutoff excursion penalty exists. |
| **FaitalPRO `12PR300`, `12PR320`, `10PR320`, `HF1440` + BMS `4550`, `4552ND` + Renkus-Heinz `SSD 1800` PDFs** | **Full** (all 7 primary PDFs) | Resolved `"not captured"` rows in [`MECHANICAL_INPUTS.md`](../../research/compression_driver_measurements_2026-12-14/MECHANICAL_INPUTS.md): `BMS 4552ND` is **`Ø85 (±0.1) × 36 mm`**, `76.2 mm` PCD (`2×M5` in 2021 BMS catalog p. 53 vs `Two M6` in legacy sheet — verify hardware!), `1000 Hz` rec. XO, `$f_s \approx 780\text{ Hz}$`; `BMS 4550` is `Ø123 × 52 mm`, `800 Hz` rec. XO, **`$f_s \approx 650\text{–}680\text{ Hz}$ (`~24 Ω`)** with steep 10 W 2nd/3rd HD surge `< 800 Hz`; `HF1440` is `Ø35.8 mm` (`1.4"`) exit, **`Ø124 × 75 mm`**, **`4×M6` at `90°` on `102 mm` PCD**, `0.55 dm³`, **`700 Hz @ ≥12 dB/oct`** (Footnote 3), `3.6 mm` coil in `4.0 mm` gap (`±0.20 mm`), Footnote 5 zero adaptation throat. Internal acoustic path is not printed on BMS/Faital external CAD drawings (`< 52 / < 36 mm`; measure physically). |
| **Meyer Sound `US8406445B1`** & **Andersen et al. (2022)** SMO 65(12) | **Full** (patent + all 19 claims; SMO 28 pp.) | **Patent catch:** prior notes (`04_SOURCES.md:46`, `07_NEXT_AGENT_BRIEF.md:74`) said `US8406445` claims the horn lip contoured around the woofer. Direct read of all 19 claims shows **cut-out `35` is in the specification only**; independent Claims 1, 15, and 16 all require a signal-processing circuit with **both 1st-order AND 2nd-order crossover portions in both HF and LF channels** overlapping below the horn's vertical beamwidth cutoff (`~1.5 kHz` down to `500–800 Hz`). Andersen et al. (2022) Eq. (30) & Fig. 15c prove minimax worst-frequency optimization prevents the `500–1000 Hz` degradation seen in unweighted frequency-average objectives. |

---

## 2. Independent Verification & Stress-Test of `08_SENIOR_REVIEW_SKILLS_AND_FIXES.md`

All numbers in [`08_SENIOR_REVIEW_SKILLS_AND_FIXES.md`](08_SENIOR_REVIEW_SKILLS_AND_FIXES.md) and [`two_way_workflow_2026-12-31/README.md`](../../evidence/two_way_workflow_2026-12-31/README.md) were re-derived directly from raw CSV/NPZ/JSON files:

1. **`cross_validation.csv` (`155` rows = `31` cases × `5` crossovers `800..1200 Hz`)**: Verified `134` both-present rows (`15` est-only, `4` solved-only, `2` neither; `19` single-sided rows dropped — `16` of them at `1200 Hz` where feasibility agreement collapses to `15/31`). Pass/fail agreement on `drop <= 6.0 dB` among the `134` rows is **`126/134`**, dropping to **`24/30` (`80%`) at `900 Hz`**, while at `1100 Hz` `drop_est - drop_solved` has **`-1.178 dB` mean bias** and **`2.254 dB` max error** (`est - solved` score bias `+1.302 dB`, max `2.559 dB`).
2. **`r1_decomposition.txt` (`+80 mm` forward overhang move)**: Verified `V ±20°` woofer shift **`3.01 dB / 6.8°`** (horn shift only `0.32 dB / 2.0°`); `V ±40°` woofer shift **`3.11 dB / 16.2°`**. Confirms overhanging paper moves fail because the **cabinet/woofer diffraction field changes**, not the translated horn field.
3. **`open12` & `open10` 3-D Mesh & Clearance Audit (`faces.npz` + `free_view.py`)**:
   - `free_view.py` passes both: **`0.0%` cone hidden, `90°` upward free view (`IN THE OPEN`), mouth `0.02 mm` (`<= 1 mm`) forward of woofer plane.**
   - **Throat exit**: both `open12` and `open10` (`long_throat_wrapped_wall.npy` & `_no_curl.npy`) have `r_max = 12.700 mm` (**`Ø25.400 mm` = 1.0"**) at `z = -243.680 mm` (`5.33 L` full horn+throat internal air displacement).
   - **Refined front-flange & bolt/washer clearances (using verified `12.1 mm` / `12.0 mm` primary PDF flange+gasket thickness, slightly tighter than the `z = -10..0` slice in `08`)**:
     - `open12` (`S = 265 mm`): min horn-wall radius in `z ∈ [-12.1, +1.0] mm` is `162.64 mm` at `(0, -102.4, -0.7)` → **`+4.64 mm` radial clearance** to `12PR320` OD (`Ø316.0 mm`, `R = 158.0 mm`) and **`+5.04 mm`** to `12PR300` OD (`Ø315.2 mm`, `R = 157.6 mm`). M6 bolt center clearance (`298.5 mm` PCD, 8 slots) is `13.39 mm` cardinal (`+7.39 mm` clear of a 12 mm OD M6 washer) or `14.63 mm` rotated `22.5°` (`+8.63 mm` clear of washer). Behind the flange (`z < -12.1 mm`), clearance opens immediately to `+16.25 mm` vs OD and `+32.75 mm` vs `Ø283 mm` cutout. **Buildable without touching `S = 265 mm`**, though a `2–3 mm` local trim or `S = 268–270 mm` gives generous router/gasket tolerance.
     - `open10` (`S = 240 mm`): min horn-wall radius in `z ∈ [-12.0, +1.0] mm` is `137.64 mm` → **`+7.14 mm` radial clearance** to `10PR320` OD (`Ø261.0 mm`, `R = 130.5 mm`). Crucially, `10PR320` has **4 mounting slots at `90°`** on `246 mm` PCD: clocked at **`45°` (X-pattern)**, bolt-center distance to the horn wall jumps from `14.64 mm` to **`29.10 mm`** (`+23.10 mm` clear of an M6 washer!).
   - **Mouth midpoint nuance**: full horn-to-front seam spans `y ∈ [-127.34, +134.53] mm` (`H = 261.87 mm`, full-seam midpoint `+3.59 mm`), while on the `x = 0` centerline plane the woofer-clearance cut raises the lower lip to `y = -102.4 mm` (`x = 0` midpoint **`+16.1 mm`**).
4. **Repo-wide `2026*` Glob Audit**: Confirmed all 7 live `2026*` globs in `08` F8, **plus caught 6 additional `20261*-screen-*` globs** in the same Dec 14 night runners (`cma_night.py:37,40`, `variants_night.py:26,29`, `wall_night.py:36,39`) and 1 `startswith("2026")` in `docs/evidence/home_extension_2026-12-09/curves.py:20-21` (and `tests/system/test_portfolio.py:547` fixture assertion on committed Dec 2026 snapshot rows).
5. **Repo-wide CLI Discoverability Audit**: Found **31** `__main__` modules under `hornlab_search/**/*.py`, of which **25** are absent from `docs/TOOLS.md` (`9` top-level `hornlab_search/system/*.py` + `6` `boundarylab/*.py` + `1` `search/campaign_size_policy.py` + `6` `gui/*.py` + `3` `components/explorer/design_intelligence`).

---

## 3. Answers to All 7 Adversarial Review Questions (`08` §4)

1. **Q1 — `AGENTS.md` weight vs discoverability:** **Keep `AGENTS.md` ultra-lean (4-line replacement of interim lines 73–78 + 1-line `system_best.py` caveat at line 98 + 1-line Dec 15 supersession note at line 161), and put the full operational checklist in `.claude/skills/hornlab-system-integration/SKILL.md` §2b.** `AGENTS.md` is 34.8 KB (truncated in system prompts past ~24 KB); lines 73–98 sit inside the active top window, so a terse binding pointer there maximizes compliance without bloating prompt budget.
2. **Q2 — `joint_map` cost weights & `LR2@680–900` bias:** **Physically UNSAFE as a primary recommendation for 1" drivers (`BMS 4550` / `4552ND`).** `joint_map` pre-flattens `H_eq` on axis (`alignment_study.py:852`) without tracking sub-cutoff flattening boost `eq_h(f)` (`system_best.py:78` tracked `c.eqh`; `joint_map` omitted it!). On `BMS 4550`, `LR2@680 Hz` places the `-6 dB` corner right on the **`~650–680 Hz` mechanical resonance peak** (`bms_4550.pdf`) where horn radiation resistance collapses and excursion scales as $1/\omega^2$ (`Renkus-Heinz SSD 1800`), giving `12 dB` less protection at `340 Hz` than `LR4`. **Verdict:** Keep `alignment_joint_map_v1` intact for replay, and have `joint_map` emit **two separate shortlists**:
   - **`shortlist_driver_safe` (primary hardware ranking):** requires `HP order >= 4` (`LR4` / `LR8`, or explicit maker-rated `LR2` only when `fh >= 1.25 * f_horn_cutoff` and excursion proxy passes), `fh >= driver_min_xo_hz`, and reports peak sub-cutoff `|eq_h(f) * HP(f)|` boost (and diaphragm travel at `100 dB @ 1 m` when `throat_area` + driver `Sd` are known);
   - **`shortlist_unconstrained` (diagnostic free-DSP lower bound):** retains `LR2` for phase/lobe comparison only;
   - Also split symmetric `refl_dip_db` / `refl_lobe_db` into **asymmetric CTA-2034 floor (`-20..-40°`) vs ceiling (`+40..+60°`)** diagnostics and raise `h_xo_rms_db` weight (`0.4 → 0.75`) per Olive `US8311232B2` & the owner's `H = V` rule.
3. **Q3 — Keep `joint_map` in `alignment_study.py` or split?** **Split the 700-line `joint_map` / `reconcile_delay` / `effective_spacing_mm` implementation into `hornlab_search/system/joint_map.py`, and re-export all symbols + the `joint-map` CLI subcommand in `hornlab_search/system/alignment_study.py` (updating `CODE_MAP.md` and `TOOLS.md` in the same commit).** That keeps the Dec 14 `alignment_study_v1` report-only sidecar clean (~440 lines), gives `joint_map` its own modular home (~750 lines), and preserves 100% CLI and import compatibility.
4. **Q4 — Scope of `docs_health.py` CLI-discoverability check:** **Require `docs/TOOLS.md` coverage for (a) top-level runnable CLIs in `hornlab_search/system/*.py` + `hornlab_search/system/boundarylab/link.py` + `hornlab_search/search/campaign_size_policy.py` (skipping internal worker sub-stages `gui/field_*` and `boundarylab/runner_*`), AND (b) any script path (`docs/{evidence,handoffs}/**/*.py` or `tools/**/*.py`) referenced in `AGENTS.md`, `docs/START_HERE.md`, or `docs/ACTIVE_STATE.md`.** This eliminates the exact blind spot that hid `alignment_study.py`, `bass_reference.py`, and `free_view.py` without spamming `TOOLS.md` with 200 historical one-off evidence scripts.
5. **Q5 — Patch `tune_surface.py:48` `ahead=30.` → `0.` in place or wrap?** **Set default `ahead=0.` in `tune_surface.py:48` AND enforce `free_view.view(...)` (`cone_hidden == 0.0` and `ahead <= 1.0 mm`) inside `Loop.run()`, while preserving `--extra='{"ahead": 30}'` as an explicit, logged legacy replay override.** Stored historical `stepNN/` folders are untouched (they skip re-solving when `map.npz` exists), new runs become flush/no-tuck safe by default, and historical overhang replay remains possible via `--extra='{"ahead": 30}'`.
6. **Q6 — Exact flush error metrics & thresholds (`GREEN/YELLOW/RED`):**
   - Keep **any overhanging donor (`|donor_overhang_mm| > 5.0 mm`) moved by `> 0.5 mm` strictly `RED`**.
   - Once ≥ 2 flush solves per woofer size exist (e.g., Config 6 at `265` & `290 mm`; Config 7 at `240` & `265 mm`), score leave-one-out flush paper moves over `500–2000 Hz`, `|θ| ≤ 60°` on 4 metrics:
     - **`GREEN`** (no extra spacing solve needed): `v_xo_rms_err_db ≤ 0.8 dB` **and** `|Δdrop20| ≤ 0.5 dB` **and** `|Δxo_lobe| ≤ 1.0 dB` **and** `|Δdelay| ≤ 0.03 ms` (expected for flush `|ΔS| ≤ 15 mm, Δz = 0`).
     - **`YELLOW`** (rank shortlists; confirm winner with 1 BEM solve): `v_xo_rms_err_db ≤ 1.5 dB` **and** `|Δdrop20| ≤ 1.0 dB` **and** `|Δxo_lobe| ≤ 2.0 dB` **and** `|Δdelay| ≤ 0.06 ms` (expected for flush `15 < |ΔS| ≤ 30 mm, Δz = 0`).
     - **`RED`** (screening trend only; solve required): anything outside `YELLOW`, any `|Δz| > 5 mm`, or any overhanging donor.
7. **Q7 — Replay Dec 14 `crossover_map.py` on PC-only `system_runs/` or retire?** **Retire `crossover_map.py` as a frozen historical Dec 14 reference.** Its 155-row cross-validation is already committed and audited, its equal-corner / un-reconciled `phase_delay_tau` / `±20° V`-only design cannot support 2027 flush work, and all 40 December speakers overhang `60–130 mm`. Keep the file untouched for historical provenance and label it clearly in `START_HERE.md` and `TOOLS.md`.

---

## 4. Config 6 & Config 7 Mechanical Audit & Vented Enclosure Replacement (`bass_reference.py`)

### 4.1 Why the current `208.8 L` / `185.0 L` (`Ø60 mm` port) boxes must be replaced before solving
- Direct evaluation in `hornlab_search.system.bass_reference` shows a `Ø60 mm` (`28.3 cm²`) port in `165–185 L` has **negative physical neck length (`-14.9 mm`)** at `42 Hz`: an 18 mm baffle hole drops `Fb` to `~28.8 Hz` and chuffs well below target SPL.
- Furthermore, because the `580 mm` (or `530 mm`) wide × `370 mm` deep cabinet needed around the `444 × 244 mm` horn + compression driver (`243.7 + 52..75 = 296..319 mm` total depth → `D_int ≥ 334 mm`, `D_ext = 370 mm` with `18 mm` walls) encloses `100–120 L` if left as one open box, **an internal horizontal partition shelf at `y ≈ -95 mm` (just between the horn's lower lip and woofer top flange)** is essential: it isolates the horn shell + CD from woofer back-wave pressure, braces the wide baffle, and lets the lower woofer chamber hold the exact optimal net volume `Vb` (`70 L` for `12PR320` or `35 L` for `10PR320`).

### 4.2 Recommended `bass_reference` Vented Alignments & Exterior Dimensions

| Config & Driver | Net `Vb` / `Fb` | Ports (`one_flanged_one_unflanged`, `3 mm` wall) | `f3` (`2.83 V`) | Max SPL `40 Hz` / `63–120 Hz` (`1 m` half-space) | Port Airspeed `40 Hz` / `63 Hz` (limit `17 m/s`) | Accounting (`18 mm` walls, `r=30` edge, brace, driver `Vad`, port outer L) | Recommended Exterior `W × H × D` (mm) |
|---|---|---|---|---|---|---|---|
| **Config 6 — `12PR320` (Recommended over `12PR300`)** | **`70.0 L` @ `44 Hz`** | **`2 × Ø102 mm`** (`163.4 cm²`, `L_phys = 285 mm`, `5.2 L` outer; *or* 1× centerline `Ø144 mm` `port_r=72` in `one_body.py`) | **`53.4 Hz`** (`+0.25 dB` ripple) | **`112.0 dB` / `117.8 dB`** (`+5.1 dB` @ 40 Hz vs `12PR300`!) | **`17.1 m/s` / `8.7 m/s`** | Partitioned below `y = -95 mm` (`h_int = 419 mm` → `V_int = 79.1 L` @ `W=580` − `2.0 L` brace − `1.90 L` `12PR320` − `5.2 L` ports = **`70.0 L`**; at `W=530`, `H = 785 mm`) | **`580 × 750 × 370`** (or **`530 × 785 × 370`**) — down from `580 × 900 × 420` (`208.8 L`) |
| Config 6 alt — `12PR300` (current `layouts_open.json` tag) | `60.0 L` @ `48 Hz` | `2 × Ø102 mm` (`163.4 cm²`, `L_phys = 278 mm`, `5.1 L`) | `57.0 Hz` (`+0.68 dB` ripple) | `106.9 dB` / `115.5 dB` (`xmax` limited) | `17.7 m/s` / `9.9 m/s` | Partitioned below `y = -95 mm` (`V_int = 69.0 L` @ `580 × 700 × 370` − `2.0 L` brace − `1.90 L` − `5.1 L` = `60.0 L`) | `580 × 700 × 370` (or `530 × 730 × 370`) |
| **Config 7 — `10PR320`** | **`35.0 L` @ `50 Hz`** (with `38 Hz` LR4 subsonic HPF) | **`2 × Ø82 mm`** (`105.6 cm²`, `L_phys = 300 mm`, `3.6 L`; *or* **`1 × Ø102 mm`** `port_r=51` @ `48 Hz`, `L_phys = 228 mm`, `2.1 L`) | **`52.3 Hz`** (`2×Ø82`) / **`51.6 Hz`** (`1×Ø102`) | **`105.0 dB` / `115.2 dB`** (`p_aes` limited 63–120 Hz) | `21.0 m/s` @ 40 Hz (protected by subsonic HPF), **`12.6 m/s` @ 63 Hz** | Partitioned below `y = -95 mm` (`h_int = 219 mm` → `V_int = 40.9 L` @ `580 × 560 × 370` − `1.2 L` brace − `1.30 L` `10PR320` − `3.4 L` ports = **`35.0 L`**; at `W=530`, `H = 585 mm`) | **`580 × 560 × 370`** (or **`530 × 585 × 370`**) — down from `580 × 800 × 420` (`185.0 L`) |

> **Horn bay note (`y > -95 mm`):** The upper `295 mm` bay (`~48–54 L` gross minus `5.33 L` horn interior air, `~1.2 L` horn shell, and `0.55 L` CD body) is sealed off from the woofer's vented chamber, preventing woofer back-pressure from flexing the printed horn wall and providing an integral horizontal shelf brace under the compression driver.

---

## 5. Exact Proposed Unified Diffs for Binding Files (Awaiting Owner "Yes")

> **None of the 6 binding files below have been modified yet.** Upon owner approval, `.claude/skills/**` will be edited first and mirrored to `.agents/skills/**` via `python tools/agent/sync_skills.py` (never `.opencode/skills/`).

### Diff B1 — `AGENTS.md` (lines 73–79, 97–99, 160–163; net +3 lines)

```diff
--- a/AGENTS.md
+++ b/AGENTS.md
@@ -73,12 +73,12 @@
-## Owner note 2026-12-31: do not lock the crossover or the spacing (interim, until the workflow is settled)
-
-Owner: agents "are kind of locking crossover settings instead of dynamically selecting or trying different spacing settings, and crossover settings".
-
-- **Before you propose a spacing, a crossover or a two-way solve:** vary spacing, crossover, delay, slopes and level together on stored fields, and show the map.
-- **Look for the existing tool first.** What we have, what works, what is missing: [assignment 06](docs/handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md).
+## OWNER RULE: joint spacing, crossover and delay before any two-way solve or ranking (2027-01-01)
+
+- **Never lock crossover, slopes or spacing.** Run `python -m hornlab_search.system.alignment_study joint-map <case_dir> ...` (free HP/LP corners and slopes, polarity, gain, and `reconcile_delay` min-phase EQ'd delay — never raw `phase_delay_tau`).
+- **Report both `driver-safe (LR4+, fh >= rated_xo)` and `unconstrained` shortlists**, the **500 Hz–4 kHz H & V beam maps** (including floor `-20..-40°` and ceiling `+40..+60°`), **horn HP corner `fh` + throat-exit diameter vs driver**, and **`GREEN/YELLOW/RED` move confidence** (`RED` = >25 mm or overhanging donor; never claim a layout settled from `RED`). Details: `hornlab-system-integration` & [`two_way_workflow_2026-12-31`](docs/evidence/two_way_workflow_2026-12-31/README.md).
 
 ## Owner note 2026-12-29: does this score fit this horn's job? (a prompt to think, not a gate)
@@ -95,5 +95,6 @@
 Crossover frequency, slopes, EQ, delay and gain cost nothing to change. Horn shape, woofer, driver and position are the facts. So optimize them
 together for the best complete speaker: give every horn-plus-woofer combination its own best DSP first, then compare hardware. Comparing at one fixed
 crossover picked the wrong horns for a whole day ([what happened](docs/evidence/free_dsp_2026-12-29/README.md)). Tool: `system_best.py` of the
-[two-way handoff](docs/handoffs/two_way_six_2026-12-29/README.md). Say which compression driver a crossover needs, and what its maker rates it for.
+[two-way handoff](docs/handoffs/two_way_six_2026-12-29/README.md) *(caveat: `system_best.py` scores the horn's vertical beam alone from 2 kHz up and has no throat-loading term — do not use it to pick spacing or crossover; use `alignment_study joint-map`)*. Say which compression driver a crossover needs, and what its maker rates it for.
 
 ## OWNER RULE: horn edge not ahead of the box, delay follows the geometry (2026-12-31)
@@ -160,6 +161,8 @@
 ## Owner amendment 2026-12-15: start with vertical driver spacing
 
+**Since 2026-12-31 the flush no-tuck rules above supersede overhanging fore–aft sweeps and the `220 mm` target on flush one-surface 10PR320 builds (`s_min_legal = 240 mm` on `open10`).** Preserved below for historical freestanding controls.
+
 For new freestanding horn-over-woofer designs, set the **vertical axis-to-axis
 spacing** from the intended acoustic crossover and listening window first.
```

### Diff B2 — `.claude/skills/hornlab-system-integration/SKILL.md` (+ mirror via `sync_skills.py`)

```diff
--- a/.claude/skills/hornlab-system-integration/SKILL.md
+++ b/.claude/skills/hornlab-system-integration/SKILL.md
@@ -52,6 +52,22 @@
   piston mismatch as an installed result.
 
+## 2b. Joint spacing, crossover, delay and move confidence (2027-01-01)
+
+1. **Canonical screening command:** `python -m hornlab_search.system.alignment_study joint-map <case_dir> --spacings ... --fcs ... --dz-mm 0 --s-min-legal <mm> --out-json <path>`. Never lock equal corners or `LR4/LR4` up front, and never use `system_best.py` (vertical horn beam scored alone from 2 kHz up) to pick spacing or crossover.
+2. **Flush geometry gates (owner 2026-12-31):** verify `0.0%` cone hidden and mouth `<= 1 mm` forward of woofer with `docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/free_view.py` before and during tuning (`ahead=0` in `tune_surface.py`). Measure `s_min_legal` and front flange/washer OD clearance (`z = -12..0 mm`) directly on `faces.npz`.
+3. **True time alignment (`reconcile_delay` / `KH-068`):** never feed raw `speaker_score.phase_delay_tau` (`exp(-iwt)` un-equalized phase, biased by ~`-0.20..-0.26 ms` / `86°` at 900 Hz) into a minimum-phase EQ'd speaker. Report `geom_woofer_delay_ms`, `minphase_woofer_delay_ms`, `raw_phase_delay_tau_ms`, and any asymmetric-filter delay offset; note physical CD internal path (`~15–35 mm`, unprinted on BMS/Faital datasheets) must be added when measured.
+4. **Driver-safe vs unconstrained DSP:** check actual **horn HP corner `fh_hz`** (not nominal `fc_hz`), **HP slope + sub-cutoff EQ boost** (`LR2` near a 1" driver's 650–780 Hz $f_s$ peak quadruples excursion where horn radiation resistance collapses), and **mesh throat exit diameter** (`25.4 mm` 1" vs `35.8 mm` 1.4"). Report `driver-safe (LR4+, fh >= rated_xo)` alongside `unconstrained` free-DSP rows.
+5. **Move confidence tiers:** `GREEN` (flush donor, validated `|ΔS| <= 15 mm`, `Δz = 0`), `YELLOW` (`15–30 mm`; solve winner), `RED` (`>25–30 mm` or any overhanging donor >5 mm — `r1_decomposition.txt` proved `3.01 dB / 6.8°` woofer shift). Never present `RED` screening maps as settled; re-run `joint-map --dz-mm 0` immediately after BEM solving finalists.
+6. **Whole-map judging:** show both H and V from **500 Hz to 4 kHz**, separating CTA-2034 Listening Window (`±10° V, ±30° H`), asymmetric floor (`-20..-40° V`) vs ceiling (`+40..+60° V`) reflections, and `500–750 Hz` tilt.
+
 ## 3. Cabinet, port, spacing, installation
@@ -88,8 +104,9 @@
-## Complete-speaker search (owner, 2026-12-17)
+## Complete-speaker search (historical overhanging reference, 2026-12-17)
 
-For the reference two-way, search the complete speaker, not the horn alone. Runner: `docs/evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py`
+Historical provenance only (its boxes hang the horn 60–130 mm ahead of the woofer, superseded for new designs on 2026-12-31 by flush `build_open.py` + `alignment_study joint-map`). Runner: `docs/evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py`
 (X08 wrapped round a 10- or 12-inch woofer; installed 28-point solve, the same wrapped horn alone to 12.7 kHz, then delay, gain, slope and polarity per crossover).
```

### Diff B3 — `.claude/skills/hornlab-acoustic-integrity/SKILL.md` (+ mirror via `sync_skills.py`)

```diff
--- a/.claude/skills/hornlab-acoustic-integrity/SKILL.md
+++ b/.claude/skills/hornlab-acoustic-integrity/SKILL.md
@@ -34,11 +34,15 @@
   normalisation angle/band (`0°` at one frequency vs band mean vs listening window).
 - Check impedance convention (`Re(Z) >= 0` for passive loads; normalized by `rho * c / S_throat`
   vs raw acoustic/mechanical ohms).
+- Check **phasor conjugation & EQ state on delays**: stored BEM fields are `exp(-i omega t)` while
+  `system/dsp.py` causal filters are `exp(+j omega t)`; raw `speaker_score.phase_delay_tau` absorbs
+  un-equalized minimum-phase tilt (~`0.20–0.26 ms` at 900 Hz) and must never be applied to a
+  minimum-phase EQ'd channel (use `alignment_study.reconcile_delay` / `KH-068`).
 
 ## 3. Geometry provenance (mesher vs generator)
 
 - Verify throat diameter, mouth dimensions, length, symmetry mode (quarter / half / full), and
   mounting state (infinite baffle, freestanding thick wall + rear cap, cabinet, port) from the
   meshed geometry or `mesh_stats`, not only from requested generator knobs.
+- For two-way / one-surface meshes (`faces.npz`), measure **actual throat exit diameter** (`25.4` vs `35.8 mm`), **front flange & washer OD clearance over the real flange+gasket depth (`z = -12.1..0 mm`, not just rear cutout)**, **mouth centerline vs full-seam vertical midpoint**, **0% cone tuck (`free_view.py`)**, and **net woofer air volume / port physical neck feasibility (`bass_reference.py`)** directly on vertices before quoting driver fit.
 - Flag folded outer cells, self-intersection repairs, or clamped reliefs that make the solved shape
   differ from the nominal parameter vector.
@@ -51,6 +55,7 @@
   (`None`, `NaN`, or clamped to grid max) must be counted and reported separately — never silently
   dropped from a mean or filled with `0`.
+- When quoting a cross-validation agreement ratio (e.g. `126/134`), always report **total rows, dropped single-sided feasibility rows, per-stratum error/agreement where the boundary is active, and donor-box concentration**.
```

### Diff B4 — `.claude/skills/hornlab-find/SKILL.md` (+ mirror via `sync_skills.py`)

```diff
--- a/.claude/skills/hornlab-find/SKILL.md
+++ b/.claude/skills/hornlab-find/SKILL.md
@@ -28,6 +28,13 @@
 
 Then confirm the script/doc still exists before quoting it: `Test-Path <path>` (PowerShell) or `test -e <path>` (bash).
 
+If `docs/TOOLS.md` has no hit, check runnable package CLIs and recent handoff/evidence scripts before writing a new script:
+
+```bash
+rg -n "if __name__ ==|def _cli\(|def main\(" hornlab_search/ tools/
+rg -n -i "<topic>" docs/handoffs/*/scripts/ docs/evidence/*/scripts/
+```
+
 ## 3. Acoustic knowledge and family truth
```

### Diff B5 — `docs/START_HERE.md` (line 49) & `docs/ACTIVE_STATE.md` (lines 3, 17–18, 23, 40, 47; stays 71 ≤ 90 lines)

```diff
--- a/docs/START_HERE.md
+++ b/docs/START_HERE.md
@@ -46,7 +46,7 @@
 | Choose between a search, handles and the adjoint ("send the wave back") | [Decision tree](knowledge/ADJOINT_METHOD.md#decision-tree-search-handles-or-adjoint) |
 | Improve a good horn that has stopped improving | [Adjoint method](knowledge/ADJOINT_METHOD.md), then the [ledger](evidence/field_first_2026-12-29/LEDGER.md) |
 | Tune a finished horn with wall handles | [Spline handles](evidence/spline_handles_2026-12-26/README.md), last ledger entry first |
-| **Choose spacing, crossover and delay for a horn over a woofer** | [The December map](evidence/crowex_1in_system_2026-12-14/README.md), closest existing tool. Then [what else we have, what works, what is missing](handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md#existing-tools-checked-on-2026-12-31) |
+| **Choose spacing, crossover and delay for a horn over a woofer** | `python -m hornlab_search.system.alignment_study joint-map` + [workflow & evidence](evidence/two_way_workflow_2026-12-31/README.md) + [Config 6/7 brief](handoffs/shape_tuning_roadmap_2026-12-31/07_NEXT_AGENT_BRIEF.md) + [senior review](handoffs/shape_tuning_roadmap_2026-12-31/09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md). Historical Dec 14 predecessor (PC-only): [crossover_map.py](evidence/crowex_1in_system_2026-12-14/README.md) |
 | Design horn, woofer and box as one surface | [Handoff, configurations 6 and 7](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md), [builder](evidence/one_surface_2026-12-27/README.md), [tuner](evidence/one_surface_tuning_2026-12-29/README.md) |
```

```diff
--- a/docs/ACTIVE_STATE.md
+++ b/docs/ACTIVE_STATE.md
@@ -1,6 +1,6 @@
 # ACTIVE_STATE: what is true now
 
-One page. **Written 2026-12-31.** A pointer, not proof: check with the commands below. History: [CONTINUITY](CONTINUITY.md).
+One page. **Written 2027-01-01.** A pointer, not proof: check with the commands below. History: [CONTINUITY](CONTINUITY.md).
 
 ## In one minute
@@ -14,8 +14,8 @@
 
 | Work | State | Open first |
 |---|---|---|
-| **How to choose spacing, crossover and delay together** | **First job for the next agent, before any two-way solve.** A December map does most of it (126 of 134 verdicts right), but no list named it. Audit, research, one workflow, then agent files and skill | **[Assignment](handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md)** |
-| **One-surface speaker**: horn, cabinet and woofer as one shape | **Owner picked configurations 6 and 7** (31 December): mouth level with the woofer, 12-inch at 265 mm or 10-inch at 240 mm, 850 to 900 Hz. Drawn and meshed, not solved. **Open: the up-and-down beam map and the centre-to-centre distance.** Do not start the [older PC run sheet](handoffs/one_surface_gpu_2026-12-29/README.md): it tunes tucked bodies | **[Handoff, start here](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md)** |
+| **How to choose spacing, crossover and delay together** | **Workflow built & primary-paper grounded (`alignment_study joint-map`, `reconcile_delay`, driver-safe `LR4+` vs free-DSP).** Delay reconciled (`0.004 ms`); Config 6/7 Donor maps are `RED` until flush solves run | **[Evidence](evidence/two_way_workflow_2026-12-31/README.md)**, **[Senior review](handoffs/shape_tuning_roadmap_2026-12-31/09_SENIOR_REVIEW_GROUNDED_VERDICT_2027-01-01.md)** |
+| **One-surface speaker**: horn, cabinet and woofer as one shape | **Configurations 6 (`12PR320` 70 L / 44 Hz) and 7 (`10PR320` 35 L / 50 Hz partitioned)**: mouth 0 mm forward, 0% cone hidden (`free_view.py`). **Catches awaiting owner:** Ø25.4 mm (1") throat (`BMS 4550` vs resize to 35.8 mm `HF1440`), `+4.6/+7.1 mm` flange OD clearance, flush 4 kHz solves. Do not run [old tucked sheet](handoffs/one_surface_gpu_2026-12-29/README.md) | **[Next-agent brief](handoffs/shape_tuning_roadmap_2026-12-31/07_NEXT_AGENT_BRIEF.md)**, [05](handoffs/shape_tuning_roadmap_2026-12-31/05_NEXT_AGENT.md) |
 | **Waveshaper and rippled plates** (Celestion type, 80 x 50, over a 12-inch) | **GO from the owner, 2026-12-31: next agent optimizes it and sets it up as a two-way.** Whole assembly drawn: driver, waveshaper, slot, plates, mouth, over the 12-inch at 330 mm, horn edge flush with the box, woofer delay about 0.65 ms. Not solved as a whole. First pass of our waveshaper: 10.7 dB of unevenness at the slot becomes 3.5, up to 16 kHz, 4 mm gap, simulation. The makers' own simulated device holds to 12 to 13 kHz. Nose, seam and driver load near 700 Hz unsolved | **[Two-way workflow](handoffs/waveshaper_and_plates_2026-12-30/07_TWO_WAY.md)**, [assumptions](handoffs/waveshaper_and_plates_2026-12-30/08_ASSUMPTIONS.md), [plan](handoffs/waveshaper_and_plates_2026-12-30/04_PLAN.md), [verify or continue](handoffs/waveshaper_and_plates_2026-12-30/06_VERIFY_AND_CONTINUE.md), [theory](research/typologies/lensguide_1p_2026-12-30/README.md) |
@@ -23,3 +23,3 @@
-| **Two-way with a separate horn, ranking of 29 December** | **Yardstick only:** all these horns hang 60 to 130 mm in front of the woofer, ruled out on 31 December, and the score behind 400 to 600 Hz does not see the vertical angle near the crossover. Crossover, slopes and EQ are free, hardware is compared at each speaker's own best. Every speaker is best at 400 to 600 Hz. Finalists: **B1 and the long-throat horn, 12-inch at 280 mm, 450 to 500 Hz**, with a 1.4-inch coaxial driver. W1, W2, W3 only led at a fixed 833 Hz. [Result](evidence/free_dsp_2026-12-29/README.md). [Solve data in the repo](evidence/two_way_solves_2026-12-29/README.md) | [Handoff](handoffs/two_way_six_2026-12-29/README.md) |
+| **Two-way with a separate horn, ranking of 29 December** | **Yardstick only:** all 40 horns hang 60 to 130 mm forward (ruled out 31 Dec), and `system_best.py` evaluates horn V beamwidth **alone from 2 kHz up** with no loading term (steering toward 400–600 Hz). Finalists there: **B1 and the long-throat horn, 12-inch at 280 mm, 450 to 500 Hz** (1.4" coaxial). [Result](evidence/free_dsp_2026-12-29/README.md). [Solve data](evidence/two_way_solves_2026-12-29/README.md) | [Handoff](handoffs/two_way_six_2026-12-29/README.md) |
@@ -44,4 +44,4 @@
 - **The woofer is never tucked, the horn's mouth never in front of it.** Both sources time-aligned ([owner rule](../AGENTS.md)).
-- **Spacing goes with the crossover:** never lock one and tune the other ([assignment](handoffs/shape_tuning_roadmap_2026-12-31/06_FIND_THE_WORKFLOW.md)). Rule of thumb, not settled: 0.6 to 0.7 of a wavelength, 330 mm at 700 Hz, 240 to 265 at 850.
+- **Spacing goes with the crossover:** run `python -m hornlab_search.system.alignment_study joint-map` (reconciled min-phase EQ delay, driver-safe `LR4+` vs free-DSP, 500 Hz–4 kHz H & V maps, `GREEN/YELLOW/RED` tier; [workflow](evidence/two_way_workflow_2026-12-31/README.md)).
```

### Diff B6 — `docs/TOOLS.md` (add System & two-way package CLIs section) & `docs/knowledge/SCORING_REFERENCE.md` (lines 24–25)

```diff
--- a/docs/TOOLS.md
+++ b/docs/TOOLS.md
@@ -260,6 +260,23 @@
 | `hornlab-search compare <run_a> <run_b>` | report metric differences between two solved runs | n | [`hornlab_search/cli.py`](../hornlab_search/cli.py) |
 | `hornlab-search ab-bl export\|solve\|import\|compare\|demo --fake` | A/B check a Hornfab design against Boundary Lab | y | [`hornlab_search/cli.py`](../hornlab_search/cli.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.search.campaign_size_policy --config <yaml>` | Validate resolved search config against the mandatory product size policy before queueing. | n | [`hornlab_search/search/campaign_size_policy.py`](../hornlab_search/search/campaign_size_policy.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.alignment_study joint-map <case_dir> [--spacings ...] [--fcs ...] [--dz-mm 0] [--s-min-legal ...]` | Canonical joint `(spacing x crossover x free DSP)` two-way screening map with reconciled min-phase EQ delay, driver-safe `LR4+` vs free-DSP shortlists, and `GREEN/YELLOW/RED` move confidence. | n | [`hornlab_search/system/alignment_study.py`](../hornlab_search/system/alignment_study.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.alignment_refinement <case_dir> [fc ...]` | Narrow crossover/delay refinement around stored installed case fields (requires matching standalone design hash). | n | [`hornlab_search/system/alignment_refinement.py`](../hornlab_search/system/alignment_refinement.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.bass_reference` | Lumped vented-box end-condition (`both_flanged` / `one_flanged_one_unflanged` / `both_unflanged`), physical neck, and displacement reference table over `tools/bassbox.py`. | n | [`hornlab_search/system/bass_reference.py`](../hornlab_search/system/bass_reference.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.crossover_study` | Raw vs null-masked crossover ripple and off-axis cancellation study on stored system cases. | n | [`hornlab_search/system/crossover_study.py`](../hornlab_search/system/crossover_study.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.fixed_preview` | Fixed-horn component-assembly preview CLI check on stored system cases. | n | [`hornlab_search/system/fixed_preview.py`](../hornlab_search/system/fixed_preview.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.installed_work_audit` | Read-only audit of stored installed horn+cabinet cases, grids, and manifest identities. | n | [`hornlab_search/system/installed_work_audit.py`](../hornlab_search/system/installed_work_audit.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.screen_calibration` | Calibration error check between screening previews and solved installed BEM cases. | n | [`hornlab_search/system/screen_calibration.py`](../hornlab_search/system/screen_calibration.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.woofer_seed` | Ideal piston-in-baffle woofer directivity seed generator (level-only proxy before BEM box solve). | n | [`hornlab_search/system/woofer_seed.py`](../hornlab_search/system/woofer_seed.py) |
+| `.venv\Scripts\python.exe -m hornlab_search.system.boundarylab.link` | Boundary Lab <-> HornFab bridge server and project link CLI. | n | [`hornlab_search/system/boundarylab/link.py`](../hornlab_search/system/boundarylab/link.py) |
+| `.venv\Scripts\python.exe docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/free_view.py <body_dir> [move.npy]` | Geometry-only check for binding 2026-12-31 owner rule: 0.0% woofer cone hidden and upward free-view angle. | n | [`docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/free_view.py`](../docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/free_view.py) |
+| `.venv\Scripts\python.exe docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/build_open.py <one_surface_dir> <out_dir> <open12\|open10> [size_mm\|bands]` | Build flush one-surface Config 6 / Config 7 closed meshes (`ahead <= 1 mm`, `0%` cone hidden enforced). | n | [`docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/build_open.py`](../docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/build_open.py) |
+| `.venv\Scripts\python.exe docs/evidence/crowex_1in_system_2026-12-14/scripts/crossover_map.py` | **Historical Dec 14 predecessor** (equal-corner LR2/4/8, ±20° V only, hardcoded PC `system_runs/` paths) — use `alignment_study joint-map` for new work. | n | [`docs/evidence/crowex_1in_system_2026-12-14/scripts/crossover_map.py`](../docs/evidence/crowex_1in_system_2026-12-14/scripts/crossover_map.py) |
```

```diff
--- a/docs/knowledge/SCORING_REFERENCE.md
+++ b/docs/knowledge/SCORING_REFERENCE.md
@@ -21,7 +21,8 @@
 
 | The horn is for | Look at | What that score does not see |
 |---|---|---|
-| **A complete two-way, best possible** | System score with the DSP free ([system_best.py](../handoffs/two_way_six_2026-12-29/scripts/system_best.py), [result](../evidence/free_dsp_2026-12-29/README.md)): every horn and woofer gets its own best crossover, then compare | Report measure, weights are choices. Real drivers and bass are not in it. Say which driver the crossover needs |
+| **Choosing spacing, crossover, delay, slopes & level together (two-way screening)** | `alignment_joint_map_v1` / `v2` ([`alignment_study.py joint-map`](../../hornlab_search/system/alignment_study.py), [evidence](../evidence/two_way_workflow_2026-12-31/README.md)): free HP/LP corners & slopes, reconciled min-phase EQ delay, driver-safe `LR4+` vs free-DSP shortlists, 500 Hz–4 kHz H & V maps | Report-only screening guide (`RED` on >25 mm or overhanging donors — solve finalists and re-run with `--dz-mm 0`). Ideal piston/no real motor or box air; check throat loading and driver excursion separately |
+| **A complete solved two-way, best possible (post-solve yardstick)** | System score with the DSP free ([system_best.py](../handoffs/two_way_six_2026-12-29/scripts/system_best.py), [result](../evidence/free_dsp_2026-12-29/README.md)): every horn and woofer gets its own best crossover, then compare | **Evaluates horn vertical beamwidth alone from 2000 Hz up and has no throat-loading term** (steered overhanging speakers to 400–600 Hz). Do NOT use to pick spacing or crossover. Real motors and box air not in it |
```

---

## 6. CPU Code & Bug-Fix Scope Ready to Execute on Owner Confirmation

1. **`hornlab_search/system/joint_map.py` + `alignment_study.py`:**
   - Split the joint-map engine cleanly into `joint_map.py` with 100% re-export + CLI subcommand parity in `alignment_study.py`.
   - Fix `_driver_rating_note(fh_hz, hp_slope, throat_diameter_mm=None)` to check **actual horn HP corner `fh_hz`**, **HP filter order** (explicitly warning on `LR2` excursion/resonance below `1.25 × rated_xo`, e.g. `BMS 4550` `~660 Hz` $f_s$), and **throat exit diameter** (`25.4 mm` 1": `BMS 4550` 800 Hz / `4552ND` 1000 Hz; `35.8 mm` 1.4": `HF1440` 700 Hz ≥12 dB/oct / `DCX464` 300 Hz).
   - Report `shortlist_driver_safe` (`LR4+`, `fh >= rated_xo`, plus sub-cutoff `|eq_h * HP|` excursion boost metric) alongside `shortlist` (`unconstrained`), plus asymmetric CTA-2034 `floor_dip_db` (`-20..-40°`) and `ceil_dip_db` (`+40..+60°`). Add unit tests in `tests/system/test_alignment_study.py`.
2. **Fix year-glob bugs (`2026*` / `20261*` → `20*`):**
   - Fix all 7 F8 `2026*` globs **plus** the 6 `20261*-screen-*` globs in `cma_night.py:37,40`, `variants_night.py:26,29`, `wall_night.py:36,39` (13 live run-discovery globs across 9 scripts) and add a regression test scanning `hornlab_search/`, `tools/`, and `docs/{evidence,handoffs}/*/scripts/` for `runs/2026*` or `.glob("2026*` / `.glob(f"2026*`.
3. **`tools/agent/docs_health.py` + `tests/test_docs_health.py`:**
   - Add `cli_tools` check enforcing `docs/TOOLS.md` coverage for runnable top-level CLIs in `hornlab_search/system/*.py`, `hornlab_search/system/boundarylab/link.py`, `hornlab_search/search/campaign_size_policy.py`, and scripts cited in `AGENTS.md` / `START_HERE.md` / `ACTIVE_STATE.md`.
4. **`tune_surface.py:48` flush default + `free_view` guard** (`ahead=0.` default, `--extra='{"ahead": 30}'` logged historical override) and **`layouts_open.json` realistic enclosure update** (`12PR320` `580×750×370` / `530×785×370`, `10PR320` `580×560×370` / `530×585×370`, chuff-free port sizing, `free_view.py` verified).

---

## 7. Explicit Owner Decisions Needed

1. **Binding diffs (B1–B6 above):** Approve applying the exact diffs to `AGENTS.md`, `.claude/skills/{hornlab-system-integration,hornlab-acoustic-integrity,hornlab-find}/SKILL.md` (+ `sync_skills.py`), `docs/START_HERE.md`, `docs/ACTIVE_STATE.md`, `docs/TOOLS.md`, and `docs/knowledge/SCORING_REFERENCE.md`?
2. **CPU code fixes (§6 items 1–4):** Confirm scope (including splitting `joint_map.py` w/ re-export in `alignment_study.py`, dual `driver_safe` + `unconstrained` shortlists, fixing all 7 `2026*` + 6 `20261*` globs, and `tune_surface.py` `ahead=0.` default)?
3. **Config 6 & 7 throat exit & driver pairing:**
   - **(a) Keep Ø25.4 mm (1") throat** (`BMS 4550` for `≥800–850 Hz LR4` on Config 6/7, or `BMS 4552ND` for `≥1000 Hz LR4` on Config 7), **OR**
   - **(b) Resize throat to Ø35.8 mm (1.4")** for `FaitalPRO HF1440` (`≥700 Hz`) / `B&C DCX464` (`≥300 Hz`)?
4. **Config 6 woofer & enclosure sizing:** Adopt **`12PR320`** (`70 L @ 44 Hz`, `580×750×370 mm` partitioned, `+5.1 dB` more 40 Hz output and `+4.64 mm` flange OD / `+8.63 mm` washer clearance at `S = 265 mm`) and **`10PR320`** (`35 L @ 50 Hz`, `580×560×370 mm` partitioned, `+7.14 mm` flange OD / `+23.10 mm` washer clearance clocked 45° at `S = 240 mm`)?
5. **Solves (PC / Boundary Lab):** Authorize running the 4 kHz BEM solves on flush Config 6 (`265 mm`, optionally `290 mm`) and Config 7 (`240 mm`, optionally `265 mm`) once the throat/box decision is locked? *(Note: this cloud review VM has no GPU / `hornlab_mesher` / Julia BEAT backend, so any authorized solve must either run on the owner's PC queue or in a solver-provisioned environment.)*
