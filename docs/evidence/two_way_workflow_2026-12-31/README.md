# Two-way spacing, crossover and delay workflow (2026-12-31 / 2027-01-01 UTC)

CPU-only audit, verification, and extension of [`hornlab_search/system/alignment_study.py`](../../../hornlab_search/system/alignment_study.py) (`JOINT_MAP_ID = "alignment_joint_map_v1"`). No BEM solve was run. No rule file (`AGENTS.md`, skills, `docs/START_HERE.md`, `docs/TOOLS.md`) was edited pending owner approval.

Branch: `task/two-way-spacing-xo-workflow` (from `main` `2de544ce`).  
Restored data: 40 solved speakers via `docs/evidence/two_way_solves_2026-12-29/solves.py restore` (gitignored `runs/` and `system_runs/`).

## 1. Audit of `crossover_map.py` (14 December) and `cross_validation.csv`

Direct re-analysis of [`cross_validation.csv`](../crowex_1in_system_2026-12-14/data/cross_validation.csv):

- **Total rows:** 155 (31 unique cases: 24 × `12in` sharing one `420×620×420` box, 7 × `10in` sharing one box; 5 crossovers `800–1200 Hz`).
- **Both feasible:** 134 rows, verdict agrees (`<= 6.0 dB`) in **126 / 134**.
- **Dropped rows:** 19 rows dropped because only one side found a feasible alignment (`only_est=15`, `only_sol=4`; plus `neither=2`). Two dropped rows sit at ≤1000 Hz:
  - `a6b3a35c9367__10in` @ 800 Hz: solved infeasible, est `4.28 dB`
  - `e3225da2241d__12in` @ 900 Hz: solved `5.30 dB` (PASS), est infeasible
  - 16 rows dropped at 1200 Hz (est feasible `27/31` vs solved `17/31`); 1 at 1100 Hz.
- **By crossover:**

| fc (Hz) | Feas sol / est | Both | Verdict match | Sol / est pass | Bias (est − sol, dB) | Max \|err\| (dB) |
|---:|---:|---:|---:|---:|---:|---:|
| 800 | 29 / 30 | 29 | 28 / 29 | 28 / 29 | −0.16 | 0.78 |
| 900 | 31 / 30 | 30 | **24 / 30** | 10 / 6 | +0.33 | 1.14 |
| 1000 | 31 / 31 | 31 | 30 / 31 | 0 / 1 | +0.37 | 0.89 |
| 1100 | 30 / 31 | 30 | 30 / 30 | 0 / 0 | **−1.18** | **2.25** |
| 1200 | 17 / 27 | 14 | 14 / 14 | 0 / 0 | +0.04 | 1.46 |

- At **900 Hz** (where the 6 dB threshold actually separates cases), 6 of 30 disagreed: 5 false fails (`5.86–5.93` solved vs `6.23–6.51` est) and 1 false pass (`LEAD-420__10in`: `6.20` solved vs `5.83` est).
- **Correction to `06_FIND_THE_WORKFLOW.md`:** forward overhang positions *were* checked once — **R1** (`7432`, +80 mm forward, 12-inch), [`r1_decomposition.txt`](../reference_speaker_2026-12-14/data/r1_verification/r1_decomposition.txt). Translating the horn matched the solved horn within **0.32 dB / 2.0°** (±20° V), while the **woofer field shifted 3.01 dB / 6.8°** (±20° V) and **3.11 dB / 16.2°** (±40° V), turning an estimated 900 Hz pass (`5.13 dB` robust) into a real fail.
- **Why agents missed existing tools:** `docs/TOOLS.md` lists only `tools/system/assembly_render.py` for system layout/alignment — none of `alignment_study.py`, `alignment_refinement.py`, `crossover_study.py`, `component_assembly.py`, or `crossover_map.py`.

## 2. Paper-move accuracy on 6 real same-horn, different-pose pairs

Checked against restored solves (moving horn vs moving woofer gives identical normalized V-map error):

| Pair (Δy, Δz mm) | Conf | Raw 850 Hz LR4 V-map RMS / max | `joint_map` LR4 (800–1000 Hz) d20 err | `joint_map` Vxo err | Delay (est vs true ms) |
|---|---|---:|---:|---:|---:|
| `long_throat` S220→S230 (+10, 0) | GREEN | 0.85 / 7.5 dB | −0.2..+0.0 dB | +0.07..+0.18 dB | 0.437 vs 0.437 |
| `long_throat` fwd80→70 (0, −10) | GREEN | 0.67 / 5.6 dB | −0.0..+0.2 dB | +0.09..+0.11 dB | 0.466 vs 0.466 |
| `long_throat` S220→S240 (+20, 0) | YELLOW | 1.53 / 10.4 dB | −0.3..+0.1 dB | +0.15..+0.33 dB | 0.437 vs 0.438 |
| `long_throat` fwd80→95 (0, +15) | YELLOW | 0.96 / 6.8 dB | −0.4..−0.2 dB | −0.22..−0.17 dB | 0.394 vs 0.394 |
| `B1_12p` (+30, −45) | RED | 2.64 / 15.5 dB | +2.4..+3.5 dB | −0.04..+0.22 dB | 0.476 vs 0.477 |
| `w3_2` (−30, +35.4) | RED | 2.21 / 12.1 dB | −0.7..−0.2 dB | −0.46..−0.24 dB | 0.199 vs 0.197 |

Standalone horn → installed horn (6 restored cases): V±20° rel `0.36–0.62 dB / 2.9–4.3°`, V±60° rel `1.20–1.87 dB / 8.5–12.1°`, H±40° rel `0.18–0.21 dB`. Woofer scattering under overhang dominates move error; moves >25 mm or across overhanging donors stay **RED** until solved.

## 3. Delay reconciliation (0.25 ms vs 0.51 ms vs 0.54 ms)

Resolved on Config 4 (`sloop_pl_spk_lt_load_12_280__0_full`, 40 Hz–4 kHz, driver exit 183.7 mm behind cone = `0.536 ms`):

- After minimum-phase EQ (`reconcile_delay`): horn excess `0.540 ms`, woofer excess `0.030 ms`, **`minphase_woofer_delay_ms = 0.510 ms`** (max residual `0.77°`).
- Raw `speaker_score.phase_delay_tau` (un-EQ'd constant-acceleration fields): **`0.246 ms`** at 900 Hz (`raw_tau_fit_ms = 0.763 ms`).
- Minimum-phase gap at 897.97 Hz: `minphase_bias_at_fc_ms = −0.260 ms` (`84.0°`). Reconciled residual: **`0.004 ms`** (Config 6 proxy) and **`0.005 ms`** (Config 7 proxy, 300 Hz truncated low end, residual `10.31°`).
- On real EQ'd speakers, start from the EQ'd physical delay (`geom_ms − 0.02..0.03 ms + CD internal path`), then include the filter-phase offset when slopes are asymmetric.

![Delay reconciliation and held-out move verification](validation_and_delay.png)

## 4. Joint spacing × crossover screening maps (Config 6 & 7 proxies)

All cells below are **RED confidence** (donor horns overhang 60 mm / 80 mm; one-surface flush bodies are not yet solved). Legal floor = 0% cone tuck (`free_view.py`).

![Joint spacing x crossover maps for Config 6 and Config 7 proxies](map_cfg6_cfg7.png)

### Config 6 proxy — 12-inch (`sloop_pl_spk_lt_load_12_280__0_full`, `dz=-60 mm`, `s_min_legal=265 mm`, flush geo+EQ base `0.685 ms`)

| Option | S (mm) / fc (Hz) | S/λ | Filter (gain, pol, woofer delay) | Actual fx | Cost | Vxo / Hxo (dB) | d20 (dB) | xo lobe (dB) | Tilt (°) | H / V (° ± RMS) |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| Start (ref) | 265 / 850 | 0.66 | LR4@850 / LR4@850 (0, +, 0.685 ms) | 850 | 9.87 | 4.40 / — | 5.17 | −3.15 | 4.54 | 77.4±3.7 / 54.8±3.8 |
| #1 legal | 265 / 850 | 0.66 | LR2@680 / LR4@935 (+1, −, 0.445 ms) | 800 | **6.73** | 3.68 / 2.32 | 5.46 | −7.24 | 3.32 | 78.0±3.9 / 53.5±4.0 |
| #2 legal | 290 / 850 | 0.72 | LR2@680 / LR4@935 (+1, −, 0.445 ms) | 800 | **6.81** | 3.74 / 2.32 | 5.98 | −6.47 | 3.51 | 78.0±3.9 / 53.4±5.5 |
| #3 legal | 265 / 900 | 0.70 | LR4@720 / LR4@990 (0, +, 0.805 ms) | 844 | **7.22** | 4.21 / 2.45 | 5.21 | −6.47 | 3.45 | 76.1±5.0 / 53.7±5.2 |

Driver note: `LR2@680 Hz` (options #1, #2) sits below the BMS 4550 rating (800 Hz) and only barely touches HF1440 (700 Hz @ 12 dB/oct); check excursion before committing. Option #3 (`LR4@720 Hz`) is still below 4550's 800 Hz nominal rating.

![Config 6 proxy full 500 Hz - 4 kHz beam maps](top3_isobars_cfg6.png)

### Config 7 proxy — 10-inch (`sloop_gb29_spk_long_S240`, `dz=-80 mm`, `s_min_legal=240 mm`, flush geo+EQ base `0.671 ms`)

| Option | S (mm) / fc (Hz) | S/λ | Filter (gain, pol, woofer delay) | Actual fx | Cost | Vxo / Hxo (dB) | d20 (dB) | xo lobe (dB) | Tilt (°) | H / V (° ± RMS) |
|---|---|---:|---|---:|---:|---:|---:|---:|---:|---|
| Start (ref) | 240 / 900 | 0.70 | LR4@900 / LR4@900 (0, +, 0.671 ms) | 900 | 9.40 | 4.13 / — | 4.82 | −1.94 | 6.91 | 77.3±3.4 / 53.8±3.6 |
| #1 legal | 240 / 1000 | 0.70 | LR2@900 / LR4@1100 (+2, −, 0.431 ms) | 937 | **6.64** | 3.56 / 2.82 | 6.02 | −6.88 | 3.87 | 79.2±2.9 / 49.9±3.8 |
| #2 legal | 265 / 900 | 0.70 | LR2@810 / LR4@990 (+2, −, 0.431 ms) | 843 | **6.89** | 3.43 / 2.64 | 5.36 | −6.28 | 4.39 | 78.3±3.5 / 51.6±4.0 |
| #3 legal | 265 / 1000 | 0.77 | LR2@800 / LR4@1000 (0, −, 0.431 ms) | 928 | **6.93** | 3.60 / 2.77 | 5.88 | −7.13 | 5.25 | 78.0±2.2 / 49.4±4.6 |

Driver note: `driver_note` in `alignment_study.py` currently checks the target `fc_hz`, not the horn high-pass corner `fh`. On #1 (`240/1000`), `LR2@900` fits BMS 4550 (800 Hz) and HF1440 (700 Hz), but is below BMS 4552ND (1000 Hz).

![Config 7 proxy full 500 Hz - 4 kHz beam maps](top3_isobars_cfg7.png)

## 5. Reproduce

```bash
python -m hornlab_search.system.alignment_study joint-map \
  system_runs/campaign_home_2026-12-11_epw8/cases/sloop_pl_spk_lt_load_12_280__0_full \
  --spacings 200,220,240,265,290,320 --fcs 650,700,750,800,850,900,1000,1100 \
  --dz-mm -60 --s-min-legal 265 --out-json map_cfg6.json
```

PC-only files still needed to replay Dec 14's exact `crossover_map.py`:
- `system_runs/campaign_home_2026-12-11_epw8/cases/` (all 31 flush cases, `LEAD-500__12in__pose_x0_y50`, and solved R1 case)
- `runs/analysis/senior_review_2026-12-14/full.csv`
- standalone `response.npz` for `7432`, `X01`, `4f95`, `ddef`

## 6. Verification run

- `pytest tests/system/test_alignment_study.py -q` → **16 passed**
- `python -m hornlab_search.system.alignment_study joint-map --help` → exit 0 (after escaping `0%%` in `--s-min-legal` help text)
- `tests/test_family_map.py::test_every_registered_family_has_a_map_row` fails in the cloud venv (`ModuleNotFoundError: No module named 'hornlab_mesher'`), unrelated to these changes.

## 7. Combined 3D renders, dimensioned section cuts & mechanical catches

Measured directly on `bodies/open12/faces.npz` and `bodies/open10/faces.npz` (next-agent brief: [`07_NEXT_AGENT_BRIEF.md`](../../handoffs/shape_tuning_roadmap_2026-12-31/07_NEXT_AGENT_BRIEF.md)):

- **1-inch throat catch:** both `open12` and `open10` have a **Ø25.4 mm** exit at `z = −243.7 mm` (`BMS 4550` Ø123×52 bolts directly; `HF1440` Ø35.8 / 1.4″ needs a throat resize or adapter).
- **Tight flange clearance catch:** horn-to-woofer **front flange OD** (`z = −10..0`) is **`+5.0 mm`** (`open12`, `12PR300`) and **`+7.1 mm`** (`open10`, `10PR320`) at `(0, −102.4, −0.7)` (`+16.7 / +18.8 mm` behind flange; `+32.8 / +34.3 mm` to cutout).
- **Flush & open:** `ahead = +0.02 mm`, `cone hidden = 0.0%` (`free_view.py`). Mouth midpoint sits **`+16.1 mm` above driver axis** on `x = 0` (`y = −102.4..+134.5`), dipping to `−127.3 mm` at `x = ±116 mm`.
- **Oversized placeholder enclosures:** `208.8 L` gross (`open12`) / `185.0 L` gross (`open10`) with `Ø60 mm` placeholder port — size with `bass_reference.py` / `tools/bassbox.py` before cutting wood or printing.

![3D studio renders and internal cutaway of Config 6 and Config 7](renders_cfg6_cfg7_3d.png)

![Dimensioned section cuts for Config 6 (open12)](sections_cfg6_open12.png)

![Dimensioned section cuts for Config 7 (open10)](sections_cfg7_open10.png)
