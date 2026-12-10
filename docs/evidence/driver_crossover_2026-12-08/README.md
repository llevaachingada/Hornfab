# 1.4-inch drivers for a 700-900 Hz crossover (favourite horns, 2026-12-08)

**Scope:** plan `docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md` §B. Report-only: no new solve,
no mesher, no GPU, no search/objective change. All numbers below are from the six
`drivers/catalog/` 1.4-inch entries and the eight stored favourite horns in the main checkout.
The exact starred design hash is used for every favourite (FAV-009 uses `ade407ab4ebf`, not the
run's lower-J `e4c1f7c32297`).

**Validation status — read this first.** No usable published measurement on a known horn or tube
could be reproduced for these horns. The makers' reference horns (FaitalPRO LTH142, B&C ME90,
18 Sound XR1464C) are not meshed in this repo, and no numeric plane-wave-tube SPL/impedance
dataset with a stated tube diameter and drive level was found. **The model is therefore not
validated for absolute SPL on a horn.** It is checked against (i) the published free-air impedance
curve of the 18 Sound ND1460A-8 (older 8 Ω datasheet, a 1.4-inch driver) and (ii) the makers'
published sensitivity figures on their own reference horns. Both are consistency checks, not
same-horn/tube validation. See §6.

**Ideal source.** The stored solves drive an **ideal uniform piston** at the 36 mm throat; they
contain no phase plug, no real diaphragm mode, no cabinet, no crossover and no woofer. **A printed
horn is not claimed to measure like the simulation.**

**Markers used throughout:** `[P]` published (maker page/PDF), `[P-graph]` read from a published
graph (not a numeric table), `[P-third-party]` cited third-party measurement/report (not maker),
`[M]` modelled by
`hornlab_search.driver.compression.drive()` over the stored BEM throat impedance, `[A]` assumed
(no maker publishes it), `[missing]` no value found. A `[M]` number inherits every `[A]` input.

**Differences between horns are more reliable than absolute levels.** The driver bracket moves
absolute SPL by ~8 dB; the same-bracket horn-to-horn difference moves by ~2 dB. Use the Δ table
(§5.4), not the absolute column, to rank horns.

**Bottom line.** On published ratings alone, only the **FaitalPRO HF1440-8** is rated to 700 Hz;
the **B&C DE1090TN-16**, **18 Sound ND1460A-16** and **18 Sound HD1480T-8** are rated 800 Hz
(HD1480T has a 1200 Hz description conflict); the **FaitalPRO HF146-16** is rated 900 Hz; the
**Celestion CDX14-3050-8** is rated 1000 Hz. Horn loading moves the practical floor: only FAV-006
and FAV-007 are loaded (interpolated Re z ≥ 0.5) below 700 Hz; FAV-003/008/010/011 are ~765-820 Hz;
FAV-001/009 are ~930-995 Hz. The model cannot certify survival at high SPL because **no 1.4-inch
driver here publishes Xmax**; at rated power the 700 Hz candidate demands ~0.35-0.36 mm peak excursion on the best-loaded favourites (0.35-0.39 mm across all eight horns). Third-party evidence reports an HF1440 voice-coil failure
at a 750 Hz high-SPL crossover, with 18 Sound 1460/1480 preferred in that test. For a 700-900 Hz
build the honest order is: (1) an 800 Hz-rated driver on a horn loaded at/below 800 Hz, (2) HF1440
only if its 700 Hz rating and the high-SPL risk are accepted, (3) HF146 at 900 Hz, CDX14 at
1000 Hz.

---

## 1. What was read

- `AGENTS.md` (worktree rules; no writes to `C:/Users/hunte/Hrns/hornlab-search`).
- `docs/plan/PARALLEL_BUILD_LANE_PLAN_2026-12-08.md` §B (lines 98-113).
- `docs/guides/DRIVER_MODEL.md` (model limits; dry Mmd; report-only).
- `docs/knowledge/README.md`, the source catalog entry, and research routes
  `system_crossover_phase_centre`, `driver_nonlinear_and_hom_limits`,
  `measurement_claim_and_standards` (`docs/knowledge/research_routes.yaml:455/496/607`).
- `drivers/catalog/` six 1.4-inch YAMLs and `INDEX.md`; `drivers/catalog/` was not edited.
- `docs/evidence/throat_loading_coupling_2026-11-27/driver_catalog/{README.md,provenance.csv}`
  (the source of the catalog's published facts and its deliberate nulls).
- `tools/analysis/xo_loading_report.py` (the 2026-11-19 1.4-inch bracket; the only repo precedent
  for assumed 1.4-inch driver parameters).
- `tools/loudness_report.py`, `hornlab_search/driver/compression.py`,
  `hornlab_search/metrics/loudness.py`, `hornlab_search/mesh/throat_check.py`,
  `hornlab_search/solve/cache.py` (read only; not modified).
- The eight favourite runs' `config.yaml`, `search.ndjson`, `designs/<hash>/response.npz` and
  `designs/<hash>/mesh.msh` in `C:/Users/hunte/Hrns/hornlab-search` (read by absolute path).
- Maker PDFs opened again on 2026-12-08 for curves and extra fields: FaitalPRO HF1440 and HF146
  datasheets, B&C DE1090TN-8 datasheet, Eighteen Sound ND1460A-8 (older) and HD1480T-8 datasheets,
  Celestion CDX14-3050 datasheet. Their URLs are in `driver_facts.csv`.

---

## 2. Driver inventory (published facts)

Six of the 18 catalog entries are 1.4-inch. The other twelve are 1", 1.5" or 2" and are out of
scope. Values are `[P]` unless a cell says otherwise. The full conditions and the extra-source list
are in `driver_facts.csv`; the model-relevant missing fields are in `missing_fields`, and blank
columns are missing too.

| Driver | Exit mm | Min XO Hz | Power W | Sens dB | Re Ω | Le mH | Min Z Ω | Xmax |
|---|---:|---:|---|---:|---:|---:|---:|---|
| FaitalPRO HF1440-8 | 35.8 | 700 | 120 AES (240 max) | 109 | 6.8 | [missing] | 8.3 | [missing] |
| FaitalPRO HF146-16 | 35.6 | 900 | 80 above 0.9k (40 above 0.65k) | 109 | 11 | [missing] | 14.4 | [missing] |
| B&C DE1090TN-16 | 36.0 | 800 | 120 nominal (240 cont.) | 109 | [missing] | 0.18 | [missing] | [missing] |
| 18 Sound ND1460A-16 | 35.0 | 800 | 80 nominal (160 cont.) | 110 | [missing] | [missing] | 10.0 | [missing] |
| 18 Sound HD1480T-8 | 35.0 | 800 table / 1200 description | 100 nominal (200 cont.) | 109 | [missing] | [missing] | 8.0 | [missing] |
| Celestion CDX14-3050-8 | 36.0 | 1000 | 75 PWT (150 cont.) | 106.5 | [missing] | [missing] | [missing] | [missing] |

**Conditions (published, verbatim condensed):**

- **HF1440-8:** minimum crossover "2 h AES 2-1984 Rev. 2003; 12 dB/oct or higher slope high-pass
  filter; driver mounted on FaitalPRO LTH142 horn". Sensitivity 1 W / 1 m, averaged within the
  frequency range, LTH142. Power AES 120 W / max 240 W. Re 6.8 Ω, min Z 8.3 Ω. Datasheet graph:
  impedance peak ~100 Ω at ~750 Hz and a second peak ~40 Ω at ~1.7 kHz `[P-graph]`; net air volume
  0.55 dm³. No Xmax/Xdamage. Third-party AudioHorn test (HF1440-8, X-Shape X34, 95 dB SPL EQ-flat
  at 31.5 cm) reports low H3 but higher H2 at low crossover and a 750 Hz high-SPL voice-coil burn
  in one installation `[P-third-party]`.
- **HF146-16:** same LTH142/12 dB/oct condition at 0.9 kHz; 80 W above 0.9 kHz, 40 W above
  0.65 kHz. Re 11 Ω, min Z 14.4 Ω. Datasheet graph: impedance peak ~130 Ω at ~500 Hz and a second
  peak ~30 Ω at ~1.1 kHz `[P-graph]`; net air volume 0.55 dm³. No Xmax. No independent HF146
  distortion test found (AudioHorn tested the HF1460, a different driver).
- **DE1090TN-16:** "Recommended Crossover 0.8 kHz; 12 dB/oct. or higher slope high-pass filter;
  B&C ME 90 horn"; sensitivity 4 V for 16 Ω nominal on ME90; 120 W nominal / 240 W continuous.
  Le 0.18 mH published; **Re is not published for the 16 Ω variant**. The 8 Ω datasheet/test has
  DCR 6.2 Ω, min Z 7.9 Ω at 4.2 kHz, and free-air/ME90 impedance plots; do not copy those to the
  16 Ω Re. No Xmax.
- **ND1460A-16:** "Recommended Crossover 0.8 kHz; 12 dB/oct. or higher; XR1464C horn"; 80 W
  nominal / 160 W continuous. The 16 Ω datasheet publishes **min Z 10.0 Ω**, only 1.25× the 8 Ω
  variant's 8.0 Ω — recorded as a conflict, not resolved; **Re is not published**. The 16 Ω PDF
  has no curves; the older 8 Ω datasheet has a free-air impedance curve (~80 Ω peak at
  ~650-700 Hz, min 8 Ω at 3.5 kHz) `[P-graph, 8 Ω only]`. No Xmax. The AudioHorn "18 Sound 1460"
  result is a different/unstated variant and is not transferred.
- **HD1480T-8:** specification table says 0.8 kHz; the manufacturer description says the
  diaphragm "lowers the minimum crossover point value at 1,2kHz" — both recorded, neither chosen.
  100 W nominal / 200 W continuous; sensitivity 2.83 V on XR1464C. Min Z 8.0 Ω; **Re not
  published**. No curve in the 2-page datasheet; no Xmax. The AudioHorn "1480N" is a different
  (neodymium) variant and is not transferred.
- **CDX14-3050-8:** recommended minimum crossover 1000 Hz (12 dB/oct); power 75 W on a plane-wave
  tube (2 h AES pink noise, minimum impedance), 150 W continuous; sensitivity 106.5 dB on a
  "typical horn", 2π anechoic. The datasheet has plane-wave-tube and exponential-horn 90×40
  response+impedance graphs, but **the tube diameter, drive level and exact distance are not
  stated** `[P-graph]`. Re/Le/min Z are not published. No Xmax.

**What is missing for the model (all six):** Sd, Mmd/Mms, Fs, Cms, Qms and Bl are published for
**none** of the six; Re is published for 2/6 (HF1440, HF146), Le for 1/6 (DE1090TN); Xmax is
published for 0/6. The P12 lumped model cannot run on datasheet-complete files for any of them.
No driver file was written into `examples/drivers/`: a file with guessed Sd/Mmd/Fs/Qms/Bl would
violate the DRIVER_MODEL template rule. The assumption bracket is explicit in §4.

---

## 3. Favourite horns (stored solves)

All eight 1.4-inch favourites are 36.0 × 36.0 mm round at the coupling plane (roundness
0.994-0.997; mesh-polygon area 1011.6-1014.6 mm², equivalent diameter 35.9 mm). FAV-002/004/005 are 2-inch and are
excluded. The stored frequency grid is 18 points from 250 to 8000 Hz (250, 315, 400, 500, 643.33,
827.75, 1065.04, ...); **700/800/900/1000 Hz are log-interpolated** between 643.33/827.75/1065.04.
Every response is complete: `is_partial=false`, `cancelled=false`, 18/18 `convergence_info=0`,
73 angles, `distance_m=10.0`, `quadrants=1` (quarter model, area ×4), CUDA.

`f_loaded_grid` is the tool's `f_loaded_hz` (first stored point from which Re z stays ≥ 0.5);
`f_loaded_interp` is a log-linear crossing between the two surrounding stored points. The tool's
grid value is conservative on a 1/3-octave grid; the interpolated value is the better builder
guide. `gap` is the tool's `output_gap_at_f0_db` vs the interpolated gap at the target f0; the
tool's scalar only looks at stored points ≥ 0.95 f0, so it can read 0.00 dB while the exact f0
is still below the loaded threshold (FAV-009 is the clearest case: 0.00 vs 1.94 dB).

| FAV | Design (short) | f_loaded grid/interp Hz | Re z @700/800/900/1000 | gap grid/exact dB |
|---|---|---|---:|---:|
| FAV-001 | Crowe-X OS-SE (v11 best) | 1065 / 995 | 0.22 / 0.31 / 0.41 / 0.50 | 3.26 / 4.95 |
| FAV-003 | Crowe compact c500 xo900 | 828 / 819 | 0.31 / 0.47 / 0.62 / 0.74 | 0.00 / 0.56 |
| FAV-006 | rolled_v3_s2 | 828 / 662 | 0.63 / 0.94 / 1.22 / 1.48 | 0.00 / 0.00 |
| FAV-007 | x_s2b_fold_open_b | 643 / 597 | 1.06 / 1.82 / 1.85 / 1.63 | 0.00 / 0.00 |
| FAV-008 | sculpted_beak_r4 | 828 / 765 | 0.42 / 0.54 / 0.72 / 0.91 | 0.00 / 0.00 |
| FAV-009 | iwar_beak_pm5 | 1065 / 928 | 0.24 / 0.29 / 0.45 / 0.63 | 0.00 / 1.94 |
| FAV-010 | sculpted_sweep_r3 | 828 / 786 | 0.40 / 0.51 / 0.70 / 0.90 | 0.00 / 0.00 |
| FAV-011 | rd2c_B_y01 | 828 / 796 | 0.36 / 0.51 / 0.76 / 1.02 | 1.12 / 2.84 |

`[M]` all Re z and gaps; `f_loaded` is the tool's grid convention plus the interpolated estimate.
The run/hash/J and SHA256 of every `response.npz` and `config.yaml` are in `horn_loading.csv` and
`provenance.json`. The target f0 (700/900/1000 Hz) is the brief's band edge, **not** the crossover
being proposed; they are different quantities (route `system_crossover_phase_centre`).

**Throat fit:** the 36.0 mm horn throat passes the 0.5 mm tolerance for the HF1440 (35.8),
HF146 (35.6), DE1090TN (36.0) and CDX14 (36.0). The two 18 Sound drivers are **35.0 mm**, a
1.0 mm diameter / 0.5 mm radial step; `fits_exit` returns **NO**. Under the owner's no-adapter
rule, a 35 mm driver needs a horn modelled/printed at 35 mm, or the mismatch must be an explicit
decision. The HF1440/HF146 still have a 0.1-0.2 mm radial step; they pass the tolerance but are
not an exact 36.0 mm match.

---

## 4. Model and assumptions

**Model (`[M]`).** `hornlab_search.driver.compression.drive()` with `volts_rms =
volts_for_watts(1.0)` (2.83 V for 8 Ω, 4 V for 16 Ω), `ref_distance_m=1.0`. For the
ND1460A-16 the 4 V "1 W" convention is itself uncertain: the published min Z 10.0 Ω conflicts
with the 16 Ω nominal, so the true electrical power at 4 V is in the `p_elec_1w_xo_*` CSV columns,
not assumed to be 1 W. It uses the stored
`z_throat` (specific, normalized to ρc; BEM `exp(-iωt)` conjugated by the model), the stored
on-axis `p_h` per unit normal acceleration, the mesh throat area, dry Mmd (we use `mmd_g`, never
`mms_g`), and the series RLC mechanical circuit with optional front chamber. The pressure is
extrapolated from the stored 10 m arc to 1 m by 1/r; **this is a sensitivity convention, not a
near-field 1 m claim**, and no phase-centre correction is applied because only magnitudes are
used. No cabinet/baffle/mounting, no woofer, no crossover phase, no power compression, no
thermal model, no distortion model, no modal source. The model is a linear level/excursion
screen; it cannot establish maximum linear level, distortion or power compression (route
`driver_nonlinear_and_hom_limits`).

**Assumed bracket (`[A]`).** The 2026-11-19 Gate A bracket for 1.4-inch drivers
(`tools/analysis/xo_loading_report.py`) is the only repo precedent. It is extended here with
Re/Le ranges where the maker does not publish them. The bracket is a deterministic min/max
envelope, not a probability distribution; the "median" is the median of the output over the
envelope, not a physical driver.

| Parameter | Range | Central | Grade and basis |
|---|---:|---:|---|
| `sd_cm2` | 30.0-45.0 | 37.5 | `[A]` no maker publishes Sd; Gate A bracket |
| `mmd_g` | 1.5-3.0 | 2.25 | `[A]` no maker publishes Mmd; Gate A bracket |
| `qms` | 2.0-5.0 | 3.5 | `[A]` no maker publishes Qms; Gate A bracket (widened from fixed 3.0) |
| `front_chamber_cm3` | 0.0-3.0 | 1.5 | `[A]` no maker publishes it; Gate A bracket |
| `bl_tm` | 12.0-18.0 | 15.0 | `[A]` Gate A range; covers the two published 1.4-inch values found (ND1460A 13.5, RCF ND950 17.6) |
| `fs_hz` | per driver, see `assumptions.json` | midpoint | `[A]` constrained by the published impedance peak where one exists; no free-air Fs is published |
| `re_ohm` | per driver | midpoint or published | `[P]` HF1440 6.8, HF146 11; `[A]` the other four (ranges in `assumptions.json`) |
| `le_mh` | per driver | midpoint or published | `[P]` DE1090TN 0.18; `[A]` the other five |

Per-driver bracket sizes: HF1440 128, HF146 128, DE1090TN 128, ND1460A 256, HD1480T 256,
CDX14 256 members. The additional dimensions for the last three are the assumed Re range (and,
for ND1460A, the assumed Le range). `fs` ranges: HF1440 600-750 Hz (datasheet impedance peak
~750; curve condition not separately stated), HF146 450-550 (peak ~500; same caveat), ND1460A
600-700 (8 Ω free-air peak ~650-700), DE1090TN 450-700, HD1480T 450-700, CDX14 450-650 (all
`[A]`, no free-air curve for those variants).

**Crossover slope.** Primary: **2nd-order Butterworth, 12 dB/oct**, because every maker minimum
condition specifies "12 dB/oct or higher" and 12 dB/oct is the least selective/conservative case.
Alternative: 4th-order Butterworth, 24 dB/oct. The filter is an ideal voltage magnitude applied
to the 1 W drive; it has no impedance interaction. At the corner both orders are **-3.01 dB**;
the slope difference appears below the corner (§5.5). The driver's published minimum is defined
at 12 dB/oct or higher, so a 24 dB/oct filter is not used here to lower that minimum.

**Interpolation.** 700/800/900/1000 Hz are not stored. SPL is interpolated linearly in log f;
excursion and electrical power are interpolated log-log (excursion falls as ~1/f² below Fs).
The 1200 Hz value used for the HD1480T description conflict is also interpolated. The
interpolation is a model grid limitation, not a new solve.

---

## 5. Results

### 5.1 Builder matrix: recommended lowest 100-Hz-step crossover

Rule: `max(published minimum, ceil_to_100(f_loaded_interp))`. It combines the published driver
rating (`[P]`) with the horn's loaded crossing (`[M]`). It is **not** a full system crossover
design: directivity overlap, woofer, spacing, phase and filter order are not bounded here. "NO
FIT" = the 35.0 mm 18 Sound exit vs the 36.0 mm horn throat (0.5 mm radial step).

| Horn | HF1440-8 | HF146-16 | DE1090TN-16 | ND1460A-16 | HD1480T-8 | CDX14-3050-8 |
|---|---:|---:|---:|---:|---:|---:|
| FAV-001 | 1000 | 1000 | 1000 | 1000 NO FIT | 1000 NO FIT | 1000 |
| FAV-003 | 900 | 900 | 900 | 900 NO FIT | 900 NO FIT | 1000 |
| FAV-006 | 700 | 900 | 800 | 800 NO FIT | 800 NO FIT | 1000 |
| FAV-007 | 700 | 900 | 800 | 800 NO FIT | 800 NO FIT | 1000 |
| FAV-008 | 800 | 900 | 800 | 800 NO FIT | 800 NO FIT | 1000 |
| FAV-009 | 1000 | 1000 | 1000 | 1000 NO FIT | 1000 NO FIT | 1000 |
| FAV-010 | 800 | 900 | 800 | 800 NO FIT | 800 NO FIT | 1000 |
| FAV-011 | 800 | 900 | 800 | 800 NO FIT | 800 NO FIT | 1000 |

Each cell is a modelled rule output (`[M]`) built from the published driver minimum (`[P]`) and
the modelled horn loaded crossing (`[M]`); the fit flag compares the published exit diameter
(`[P]`) with the modelled throat (`[M]`).

HD1480T footnote: the table says 800 Hz but the manufacturer description says 1200 Hz. The
conservative alternative is **1200 Hz on every horn**; the model at 1200 is in `model_builder.csv`
(`recommended_xo_alt_hz`, `*_alt_med` columns). The 800 Hz cell is the table value, not a resolution
of the conflict.

### 5.2 Model at the recommended crossover

`[M]` 1 W into nominal impedance, 12 dB/oct corner at the listed frequency, 1 m by 1/r; `SPL`
already includes the -3.01 dB at the corner. `exc @1W` and `exc @rated` are peak mm; the latter is
the linear extrapolation to the published rated power. `max SPL` is the linear rated-power
extrapolation, **not** a guaranteed/measured maximum; it is the median, and its bracket min/max
are in `model_builder.csv` (`spl_rated_min/max`). The SPL/excursion ranges are in brackets
[minimum-maximum] (not a confidence interval). The full 48-row table is `model_builder.csv`; the
same numbers grouped by driver follow.

| Horn | Driver | XO Hz | SPL 1W dB [min-max] | Exc 1W mm [min-max] | Exc @rated mm [min-max] | Linear max SPL by rated power dB | Fit |
|---|---|---:|---|---|---|---:|---|
| FAV-001 | HF1440-8 | 1000 | 105.9 [102.4-108.9] | 0.023 [0.020-0.032] | 0.251 [0.214-0.349] | 126.7 | yes |
| FAV-003 | HF1440-8 | 900 | 106.0 [102.5-108.8] | 0.025 [0.022-0.035] | 0.278 [0.236-0.384] | 126.8 | yes |
| FAV-006 | HF1440-8 | 700 | 103.5 [100.0-106.2] | 0.033 [0.028-0.045] | 0.363 [0.306-0.498] | 124.3 | yes |
| FAV-007 | HF1440-8 | 700 | 104.9 [101.6-107.1] | 0.032 [0.026-0.043] | 0.348 [0.290-0.470] | 125.7 | yes |
| FAV-008 | HF1440-8 | 800 | 106.0 [102.5-108.9] | 0.029 [0.025-0.040] | 0.319 [0.271-0.440] | 126.8 | yes |
| FAV-009 | HF1440-8 | 1000 | 104.6 [101.1-107.4] | 0.023 [0.019-0.031] | 0.249 [0.211-0.343] | 125.4 | yes |
| FAV-010 | HF1440-8 | 800 | 105.8 [102.2-108.6] | 0.029 [0.025-0.040] | 0.320 [0.272-0.442] | 126.5 | yes |
| FAV-011 | HF1440-8 | 800 | 102.9 [99.3-105.7] | 0.029 [0.025-0.040] | 0.319 [0.271-0.441] | 123.7 | yes |
| FAV-001 | HF146-16 | 1000 | 107.3 [104.4-109.8] | 0.028 [0.023-0.038] | 0.252 [0.203-0.341] | 126.3 | yes |
| FAV-003 | HF146-16 | 900 | 107.4 [104.6-109.7] | 0.031 [0.025-0.042] | 0.280 [0.228-0.380] | 126.5 | yes |
| FAV-006 | HF146-16 | 900 | 107.5 [105.2-109.0] | 0.028 [0.022-0.038] | 0.247 [0.195-0.338] | 126.5 | yes |
| FAV-007 | HF146-16 | 900 | 110.0 [108.0-111.1] | 0.026 [0.021-0.035] | 0.233 [0.189-0.316] | 129.0 | yes |
| FAV-008 | HF146-16 | 900 | 108.8 [106.2-110.9] | 0.030 [0.025-0.041] | 0.272 [0.220-0.371] | 127.8 | yes |
| FAV-009 | HF146-16 | 1000 | 105.9 [103.1-108.3] | 0.028 [0.022-0.037] | 0.247 [0.199-0.335] | 125.0 | yes |
| FAV-010 | HF146-16 | 900 | 108.6 [105.9-110.7] | 0.031 [0.025-0.042] | 0.273 [0.221-0.372] | 127.6 | yes |
| FAV-011 | HF146-16 | 900 | 106.1 [103.5-108.0] | 0.030 [0.024-0.041] | 0.267 [0.214-0.366] | 125.1 | yes |
| FAV-001 | DE1090TN-16 | 1000 | 107.3 [103.5-111.4] | 0.030 [0.020-0.044] | 0.324 [0.216-0.482] | 128.1 | yes |
| FAV-003 | DE1090TN-16 | 900 | 107.6 [104.0-111.3] | 0.033 [0.022-0.048] | 0.358 [0.244-0.530] | 128.4 | yes |
| FAV-006 | DE1090TN-16 | 800 | 106.6 [103.5-110.0] | 0.035 [0.023-0.052] | 0.380 [0.251-0.566] | 127.3 | yes |
| FAV-007 | DE1090TN-16 | 800 | 108.7 [106.3-111.6] | 0.031 [0.021-0.046] | 0.343 [0.226-0.503] | 129.5 | yes |
| FAV-008 | DE1090TN-16 | 800 | 107.8 [104.2-111.4] | 0.038 [0.027-0.056] | 0.412 [0.291-0.609] | 128.6 | yes |
| FAV-009 | DE1090TN-16 | 1000 | 105.9 [102.2-109.9] | 0.029 [0.019-0.043] | 0.317 [0.212-0.473] | 126.7 | yes |
| FAV-010 | DE1090TN-16 | 800 | 107.6 [103.9-111.2] | 0.038 [0.027-0.056] | 0.414 [0.293-0.612] | 128.4 | yes |
| FAV-011 | DE1090TN-16 | 800 | 104.6 [101.1-108.3] | 0.038 [0.026-0.056] | 0.411 [0.285-0.610] | 125.4 | yes |
| FAV-001 | ND1460A-16 | 1000 | 108.6 [104.8-112.3] | 0.032 [0.025-0.047] | 0.288 [0.225-0.422] | 127.6 | NO |
| FAV-003 | ND1460A-16 | 900 | 108.7 [104.9-112.1] | 0.035 [0.028-0.052] | 0.315 [0.248-0.461] | 127.7 | NO |
| FAV-006 | ND1460A-16 | 800 | 107.8 [104.4-110.9] | 0.037 [0.029-0.055] | 0.334 [0.262-0.492] | 126.8 | NO |
| FAV-007 | ND1460A-16 | 800 | 110.0 [107.2-112.5] | 0.034 [0.026-0.049] | 0.307 [0.229-0.442] | 129.0 | NO |
| FAV-008 | ND1460A-16 | 800 | 108.7 [104.9-112.2] | 0.040 [0.032-0.059] | 0.360 [0.286-0.524] | 127.8 | NO |
| FAV-009 | ND1460A-16 | 1000 | 107.2 [103.5-110.8] | 0.032 [0.025-0.046] | 0.283 [0.221-0.414] | 126.2 | NO |
| FAV-010 | ND1460A-16 | 800 | 108.5 [104.6-112.0] | 0.040 [0.032-0.059] | 0.362 [0.288-0.526] | 127.5 | NO |
| FAV-011 | ND1460A-16 | 800 | 105.6 [101.8-109.1] | 0.040 [0.032-0.059] | 0.361 [0.286-0.526] | 124.6 | NO |
| FAV-001 | HD1480T-8 | 1000 | 106.1 [102.2-109.7] | 0.023 [0.019-0.034] | 0.234 [0.191-0.340] | 126.1 | NO |
| FAV-003 | HD1480T-8 | 900 | 106.2 [102.4-109.7] | 0.026 [0.021-0.037] | 0.261 [0.211-0.373] | 126.2 | NO |
| FAV-006 | HD1480T-8 | 800 | 105.4 [101.8-108.6] | 0.028 [0.023-0.040] | 0.282 [0.225-0.404] | 125.4 | NO |
| FAV-007 | HD1480T-8 | 800 | 107.8 [104.8-110.5] | 0.026 [0.020-0.037] | 0.263 [0.205-0.373] | 127.8 | NO |
| FAV-008 | HD1480T-8 | 800 | 106.2 [102.3-109.7] | 0.030 [0.024-0.042] | 0.296 [0.242-0.424] | 126.2 | NO |
| FAV-009 | HD1480T-8 | 1000 | 104.8 [101.0-108.3] | 0.023 [0.019-0.034] | 0.232 [0.188-0.335] | 124.8 | NO |
| FAV-010 | HD1480T-8 | 800 | 106.0 [102.1-109.4] | 0.030 [0.024-0.043] | 0.296 [0.243-0.426] | 126.0 | NO |
| FAV-011 | HD1480T-8 | 800 | 103.1 [99.2-106.6] | 0.030 [0.024-0.042] | 0.295 [0.242-0.425] | 123.1 | NO |
| FAV-001 | CDX14-3050-8 | 1000 | 106.2 [102.4-109.7] | 0.024 [0.020-0.034] | 0.205 [0.170-0.294] | 125.0 | yes |
| FAV-003 | CDX14-3050-8 | 1000 | 107.5 [103.8-110.8] | 0.023 [0.019-0.033] | 0.201 [0.164-0.286] | 126.2 | yes |
| FAV-006 | CDX14-3050-8 | 1000 | 107.5 [104.3-110.3] | 0.022 [0.017-0.031] | 0.188 [0.150-0.266] | 126.3 | yes |
| FAV-007 | CDX14-3050-8 | 1000 | 109.6 [106.5-112.2] | 0.022 [0.017-0.030] | 0.188 [0.151-0.264] | 128.3 | yes |
| FAV-008 | CDX14-3050-8 | 1000 | 109.1 [105.5-112.2] | 0.023 [0.018-0.032] | 0.198 [0.160-0.281] | 127.8 | yes |
| FAV-009 | CDX14-3050-8 | 1000 | 104.9 [101.2-108.3] | 0.023 [0.019-0.034] | 0.203 [0.167-0.290] | 123.6 | yes |
| FAV-010 | CDX14-3050-8 | 1000 | 108.9 [105.3-112.1] | 0.023 [0.019-0.032] | 0.198 [0.160-0.281] | 127.7 | yes |
| FAV-011 | CDX14-3050-8 | 1000 | 106.8 [103.3-109.9] | 0.023 [0.018-0.032] | 0.196 [0.157-0.277] | 125.6 | yes |

**Limiting factor.** Every row is **power-limited only because Xmax is missing**; the model's
`max_spl_db()` would label every point "power" when `xmax_mm` is null, which is not proof that
excursion is safe. The `exc @rated` column is the displacement at which thermal and displacement
limits would cross: if a measured/known Xmax is below that number, excursion binds first. No
1.4-inch driver here publishes Xmax, so the model cannot decide. The 0.19-0.41 mm values are at
*rated* power; at a domestic 100-110 dB/1 m the drive is a few watts and the linear model gives
proportionally smaller excursion. At 700 Hz on the best-loaded horns the rated-power excursion is
~0.35-0.36 mm; that is the number to compare with a measured Xmax. The third-party HF1440 750 Hz
high-SPL failure is the only direct survival evidence.

### 5.3 At each driver's published minimum crossover (all horns)

`[M]` central model at each driver's published corner, corner-filtered, range across the eight
horns. These rows include the poorly loaded FAV-001/009, so they are a worst-to-best spread, not a
recommendation.

| Driver | Published XO | SPL 1W @corner (dB) | Exc @rated (mm pk) |
|---|---:|---:|---:|
| HF1440-8 | 700 | 99.3-105.0 | 0.348-0.392 |
| HF146-16 | 900 | 104.6-110.3 | 0.233-0.291 |
| DE1090TN-16 | 800 | 103.2-109.4 | 0.343-0.436 |
| ND1460A-16 | 800 | 103.8-110.4 | 0.307-0.375 |
| HD1480T-8 | 800 | 101.0-108.1 | 0.263-0.302 |
| CDX14-3050-8 | 1000 | 105.0-109.7 | 0.188-0.205 |

### 5.4 Paired horn differences vs FAV-007 (the reliable comparison)

For each bracket member we compute the same driver's SPL difference and excursion ratio between
a horn and FAV-007; the driver bracket cancels. Table is HF1440-8, with FAV-001 shown at all four frequencies and the other horns at the key
800 Hz; the full 8 × 6 × 4 grid is in `horn_differences.csv`. ΔSPL is dB (positive = louder than
FAV-007); Δexc is dB (positive = more excursion). The range is the bracket envelope, which is ~2 dB wide instead of the ~8 dB absolute
envelope.

| Horn | f Hz | ΔSPL dB [min,max] | Δexc dB [min,max] |
|---|---:|---|---|
| FAV-001 | 700 | -3.58 [-4.29,-2.24] | +1.11 [+0.44,+2.51] |
| FAV-001 | 800 | -4.27 [-5.23,-2.54] | +1.77 [+0.81,+3.49] |
| FAV-001 | 900 | -3.94 [-4.86,-2.38] | +1.56 [+0.74,+3.04] |
| FAV-001 | 1000 | -3.32 [-4.04,-2.13] | +1.11 [+0.50,+2.22] |
| FAV-003 | 800 | -3.31 [-4.15,-1.86] | +1.52 [+0.71,+2.93] |
| FAV-006 | 800 | -2.48 [-3.00,-1.74] | +0.84 [+0.40,+1.54] |
| FAV-007 | 800 | 0.00 | 0.00 |
| FAV-008 | 800 | -1.72 [-2.51,-0.40] | +1.39 [+0.67,+2.65] |
| FAV-009 | 800 | -6.94 [-7.91,-5.20] | +1.78 [+0.82,+3.51] |
| FAV-010 | 800 | -1.98 [-2.79,-0.62] | +1.43 [+0.68,+2.73] |
| FAV-011 | 800 | -4.83 [-5.65,-3.52] | +1.41 [+0.67,+2.64] |

At 800 Hz the horn ranking (same driver, differences) is **FAV-007 > FAV-008 > FAV-010 > FAV-006 >
FAV-003 > FAV-001 > FAV-011 > FAV-009**. The absolute columns above are much wider; do not rank
horns from them.

### 5.5 Slope check

At the corner both Butterworth orders are -3.01 dB, so the corner SPL/excursion is slope-independent
by construction. The slope changes the **sub-corner** load. Example, FAV-006/HF1440, one octave
below the corner, bracket medians:

| Corner Hz | Order | Eval Hz | Filter dB | SPL 1W dB | Exc 1W mm | P elec @1W-drive W |
|---:|---:|---:|---:|---:|---:|---:|
| 700 | 2 (12 dB/oct) | 350 | -12.3 | 79.2 | 0.023 | 0.0114 |
| 700 | 4 (24 dB/oct) | 350 | -24.1 | 67.4 | 0.006 | 0.0008 |
| 900 | 2 | 450 | -12.3 | 86.5 | 0.019 | 0.0086 |
| 900 | 4 | 450 | -24.1 | 74.7 | 0.005 | 0.0006 |

`P elec` is the true electrical power at the 1 W-nominal drive after the filter, not a second
1 W convention. The 4th-order filter reduces the one-octave-below excursion by ~12 dB and the
electrical power by ~12 dB relative to 2nd order (a factor ~15 in power). The 350/450 Hz values are below the HF1440
Fs bracket (600-750 Hz), so the absolute excursion there is [inferred] and less certain; the
relative slope effect is the reliable part. A 24 dB/oct filter does **not** change the published
minimum crossover, which is defined at 12 dB/oct or higher.

Nearer the band the slope range is smaller but still real. FAV-006/HF1440 raw bracket medians at
700 Hz are 106.5 dB / 0.047 mm and at 800 Hz 108.3 dB / 0.039 mm. With a 900 Hz corner, 12 dB/oct
gives **100.8 dB / 0.024 mm at 700 Hz** and **104.1 dB / 0.024 mm at 800 Hz**; 24 dB/oct gives
**97.3 dB / 0.016 mm at 700 Hz** and **102.7 dB / 0.021 mm at 800 Hz** (a ~3.6 dB range at
700 Hz, ~1.4 dB at 800 Hz). The corner itself is -3.01 dB for both, as stated.

---

## 6. Validation

### 6.1 What could not be validated (top of document)

No same-horn/tube measurement was reproducible. The maker reference horns are not meshed here and
no numeric PWT SPL/impedance dataset with tube diameter and drive level was found. The Celestion
CDX14-3050 datasheet does publish PWT curves, but only as graphs, with no tube diameter or drive
level; it cannot be turned into an absolute SPL target without guessing. The AudioXpress
DE1090TN-8 test gives numeric DCR/min Z but its free-air/ME90 plots are images, and it is the
8 Ω variant, not the catalog's 16 Ω. Therefore **absolute SPL on a horn is not validated.**

### 6.2 Published free-air impedance check (ND1460A-8)

The older 8 Ω ND1460A datasheet publishes Re 6.2 Ω, Le 124 µH, Bl 13.5, a free-air impedance
graph with a peak ~80 Ω at ~650-700 Hz, and a stated minimum 8 Ω at 3.5 kHz. The model was run
free-air (z_throat = 0) with the published Re/Le/Bl fixed and the bracket [A] for Mmd/Fs/Qms.
Central values:

| Frequency Hz | Published Ω | Model central Ω | Model bracket Ω | Difference central |
|---:|---:|---:|---|---:|
| 100 | 6.2 (text; graph ~6-7) | 7.1 | 6.6-8.7 | +14.5% |
| 650 | ~80 (graph peak) | 75.6 | 32.6-130.3 | -5.5% |
| 700 | ~80 (graph peak, falling side) | 66.9 | 32.6-144.3 | -16.3% |
| 1000 | ~25 (graph) | 23.2 | 16.5-38.0 | -7.1% |
| 3500 | 8.0 (text min) | 6.5 | 6.3-7.4 | -18.8% |
| 10000 | ~12 (graph) | 9.0 | 8.5-9.2 | -25.0% |

Reading: the low-frequency baseline, the peak height at 650 Hz and the 1 kHz region agree within
the graph reading/bracket; the plain-Le model **under-predicts the high-frequency rise** above
~3 kHz (6.5 vs 8.0 Ω at 3.5 kHz; 9.0 vs ~12 Ω at 10 kHz). That is a known limitation of a plain
`Le` (an LR-2 semi-inductance fit would be needed). It does not materially affect the 700-1000 Hz
excursion/level conclusions (Le reactance there is ≤1.6 Ω), but it means the electrical impedance
above ~3 kHz is not validated. This is a driver-circuit check, **not** a horn/tube SPL validation.

### 6.3 Maker sensitivity reference check (not a validation)

Central model (central bracket driver) 1 W / 1 m at 1 kHz on the eight favourite horns (each raw,
no crossover), median across the horns, vs the maker's published sensitivity on their reference
horn:

| Driver | Published dB | Published condition | Model 1 kHz median dB | Model - published |
|---|---:|---|---:|---:|
| HF1440-8 | 109 | 1 W / 1 m, LTH142 | 110.3 | +1.3 |
| HF146-16 | 109 | 1 W / 1 m, LTH142 | 111.7 | +2.7 |
| DE1090TN-16 | 109 | 4 V / 16 Ω, ME90 | 112.0 | +3.0 |
| ND1460A-16 | 110 | 2.83 V note, XR1464C | 113.0 | +3.0 |
| HD1480T-8 | 109 | 2.83 V, XR1464C | 110.5 | +1.5 |
| CDX14-3050-8 | 106.5 | typical horn, 2π | 110.7 | +4.2 |

The model is in the right 107-114 dB scale but systematically 1-4 dB above the maker figures on
different (often larger) horns. This is a plausibility check only. The ND1460A 16 Ω sensitivity
condition is the 8 Ω voltage note retained verbatim; if the maker actually drove 2.83 V into
16 Ω (0.5 W), a true 1 W figure would be ~3 dB higher, which illustrates why this is not a
validation.

### 6.4 Third-party distortion/high-SPL evidence

AudioHorn's 1.4-inch test (X-Shape X34, 95 dB SPL EQ-flat, 31.5 cm; H2/H3/polar) is the only
independent distortion evidence for an exact catalog driver (HF1440-8). Its conclusion: HF1440
has excellent H3 but higher H2 at low crossover because the annular diaphragm needs more
excursion for the same SPL; one HF1440 failed with a voice-coil burn at a 750 Hz crossover in very
high SPL use and was replaced by an 18 Sound 1480. The tested "18 Sound 1460" and "1480N" are not
the catalog's ND1460A-16/HD1480T-8 and are not transferred. This is published experiential
evidence, not a controlled survival test; it is the strongest available signal that the 700-750 Hz
region is the high-SPL risk.

---

## 7. Builder guidance: which driver survives 700-900 Hz

**At 700 Hz:** only the HF1440-8 is rated (700 Hz, 12 dB/oct, LTH142). The horn must also be
loaded: FAV-006 (interp 662 Hz) and FAV-007 (597 Hz) qualify; FAV-003/008/010/011 are ~765-820 Hz
and are not loaded at 700 (Re z 0.31-0.42); FAV-001/009 are ~930-995 Hz and are not loaded at 700.
The model at 700 on FAV-006/007 gives ~103.5-104.9 dB 1W (filtered) and 0.35-0.36 mm peak at rated
power. The model cannot certify that excursion; the third-party 750 Hz failure is a warning.
Recommendation: 700 Hz is a specialist/domestic choice, not a high-SPL one. HF1440 at 700 is the
only published-rated option, and it should be treated as the limiting driver at high SPL.

**At 800 Hz:** the DE1090TN-16, ND1460A-16 and HD1480T-8 are rated 800 (HD1480T: description
conflict 1200). The well-loaded horns (FAV-006/007 at ≤662 Hz; FAV-008/010/011 at ~765-796 Hz)
are sensible at 800-900. FAV-001/009 need 1000. The HF1440 is also usable at 800 (above its
700 rating) on those horns. The 35.0 mm 18 Sound pair needs a 35 mm throat or an explicit step;
the DE1090TN is 36.0 and fits. The model ranges at 800: DE1090TN 0.34-0.41 mm at rated on the
loaded horns; ND1460A 0.31-0.36; HD1480T 0.26-0.30; all with no Xmax to compare.

**At 900 Hz:** the HF146-16 is rated 900; it also has the lowest excursion at 900 (~0.23-0.28 mm
at rated) and fits the 36 mm throat with a 0.2 mm radial step. The 800-rated drivers are also fine
at 900. The 828-grid horns (FAV-003/006/008/010/011) are all loaded by 900; FAV-001/009 still
need 1000.

**At 1000 Hz:** the CDX14-3050-8 is rated 1000; all 800/900-rated drivers are also usable. The
CDX14 has the lowest excursion at rated (~0.19-0.21 mm) but the lowest published sensitivity
(106.5 dB) and no independent distortion data. FAV-001/009 are at their practical floor by 1000
(interp 995/928 Hz); 1000 is marginal for FAV-001 and sensible for FAV-009.

**Fit is a hard filter, not a preference.** The ND1460A-16 and HD1480T-8 are 35.0 mm exits on a
36.0 mm horn; the table marks them NO FIT. The owner's no-adapter rule means the horn must be
modelled/printed at 35 mm for those drivers, or the step accepted explicitly. The HF1440/HF146
pass the 0.5 mm tolerance but still have a 0.1-0.2 mm radial step.

**What this table does not decide:** directivity overlap with the woofer, crossover phase/spacing,
cabinet/baffle loading, installed-room response, distortion/max SPL, and the choice of 12 vs
24 dB/oct (both are reported; neither changes the published minimum). Those are system tasks,
not this driver screen. The current system handoffs — SYS-18 clamp/sparse support, woofer match
and crossover phase — remain their own authority (`docs/handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md`,
`HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01.md`,
`HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md`); nothing here claims those are solved.
The model is linear; a printed horn is not claimed to measure like the simulation.

---

## 8. Gaps and boundaries

- **No Xmax for any of the six drivers.** The limiting factor is unresolved; the table reports
  the excursion at rated power and labels the thermal rating. The AudioHorn HF1440 750 Hz failure
  is the only survival evidence.
- **No published Sd/Mmd/Fs/Cms/Qms/Bl for any of the six.** The bracket is [A]; the absolute
  SPL envelope is ~8 dB and the excursion envelope is a factor ~1.5-2. Only the paired horn
  differences are tight.
- **Re missing for four, Le missing for five.** The 16 Ω ND1460A min-impedance 10.0 Ω conflicts
  with 2× the 8 Ω value; the 16 Ω DE1090TN Re is missing. The electrical level for those variants
  is the least certain input.
- **No same-horn/tube absolute SPL validation.** The only numeric check is free-air impedance
  (ND1460A-8), and it is an 8 Ω older variant, not the catalog's 16 Ω.
- **Grid:** 18 stored points; 700/800/900/1000 are interpolated. The tool's `f_loaded_hz` and
  `output_gap_at_f0_db` are grid-limited (first stored point / stored points ≥0.95 f0); the README
  reports the interpolated values beside them. This is a documented limitation, not a code change
  request.
- **No cabinet/mounting/installed response; no woofer, no phase, no crossover summation.** The
  stored pressure is a free-standing 10 m arc; the 1 m level is 1/r extrapolated. The model is
  magnitude-only; it cannot enter a phase-sensitive crossover design.
- **No nonlinear/thermal validation.** The linear model cannot establish distortion, power
  compression or maximum linear level (`driver_nonlinear_and_hom_limits`).

**Counts:** 8 favourite horns (3 others excluded as 2-inch); 6 catalog 1.4-inch drivers;
18 catalog entries total; Re published 2/6, Le 1/6, min Z 4/6, Xmax 0/6, Sd/Mmd/Fs/Cms/Qms/Bl
0/6. Bracket members 128-256 per driver; 48 builder rows; 288 corner rows; 576 slope rows;
192 paired-difference rows; 6 free-air validation summary rows (8 bracket draws × 6 frequencies
internally); 6 sensitivity rows. All model outputs
are `[M]`; all bracket inputs are `[A]` except the published Re/Le noted above.

---

## 9. Reproduce

```powershell
$env:PYTHONPATH='C:\Users\hunte\Hrns\hornfab-build-lane'
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'
C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe `
  docs/evidence/driver_crossover_2026-12-08/reproduce.py `
  --data-root C:/Users/hunte/Hrns/hornlab-search
```

Exit 0 on 2026-12-08; runtime ~20-30 s on CPU (the exact value is in `provenance.json`). It prints
the worktree `hornlab_search.__file__`, writes the CSV/JSON in this folder, and prints the
ND1460A free-air check. No solver, GPU, Julia or main-checkout write. The worktree must be at the
commit in `provenance.json`; the main checkout is read-only.

**Files in this folder:** `README.md`, `reproduce.py`, `driver_facts.csv`, `horn_loading.csv`,
`model_corner.csv`, `model_slope.csv`, `model_builder.csv`, `horn_differences.csv`,
`validation_nd1460a_freeair.csv`, `validation_sensitivity.csv`, `assumptions.json`,
`provenance.json`.

**Source URLs** (maker pages/PDFs; the catalog's retrieval date is 2026-11-27, the curve/extra
reads here are 2026-12-08):

- HF1440: https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020185 ;
  https://faitalpro.com/products/files/HF1440/8/HF1440_datasheet_8.pdf
- HF146: https://faitalpro.com/en/products/HF_Drivers/product_details/index.php?id=502020174 ;
  https://faitalpro.com/products/files/HF146/16/HF146_datasheet_16.pdf
- DE1090TN: https://www.bcspeakers.com/en/products/hf-driver/1.4/16/DE1090TN ;
  https://www.toutlehautparleur.com/media/catalog/product/datasheet/bc/DE1090TN-8.pdf ;
  https://audioxpress.com/article/test-bench-b-c-speakers-de1090tn-compression-driver
- ND1460A: https://www.eighteensound.it/en/products/hf-driver/1-4/16/nd1460a%2016ohm ;
  https://www.takesound.pt/m/1404/nd1460a.PDF (older 8 Ω)
- HD1480T: https://www.eighteensound.it/en/products/hf-driver/1-4/8/HD1480T ;
  https://www.eighteensound.it/en/products/hf-driver/1-4/8/HD1480T.pdf
- CDX14-3050: https://celestion.com/product/cdx14-3050/ ;
  https://www.lautsprechershop.de/pdf/celestion/celestion_cdx14_3050.pdf
- Third-party 1.4-inch test: https://audiohorn.net/test/compression-driver/1.4inch
