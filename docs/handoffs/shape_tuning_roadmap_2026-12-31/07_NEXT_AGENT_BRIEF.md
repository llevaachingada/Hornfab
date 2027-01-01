# 07 Next-agent brief: Config 6 & 7 renders, mistakes to stop repeating, and research gaps

Written 2027-01-01 UTC on branch `task/two-way-spacing-xo-workflow` (after [`alignment_study.py joint-map`](../../evidence/two_way_workflow_2026-12-31/README.md)). **No BEM solve was run. No rule file (`AGENTS.md`, skills, `START_HERE.md`, `TOOLS.md`) was changed yet — ask the owner first.**

## 1. Visuals and verified mechanical dimensions (from real meshes)

All drawings are built directly from `bodies/open12/faces.npz` (Config 6) and `bodies/open10/faces.npz` (Config 7), plus FaitalPRO / BMS specs from [`MECHANICAL_INPUTS.md`](../../research/compression_driver_measurements_2026-12-14/MECHANICAL_INPUTS.md):

- [3D views & internal driver cutaway](../../evidence/two_way_workflow_2026-12-31/renders_cfg6_cfg7_3d.png)
- [Config 6 (`open12`) dimensioned section cuts](../../evidence/two_way_workflow_2026-12-31/sections_cfg6_open12.png)
- [Config 7 (`open10`) dimensioned section cuts](../../evidence/two_way_workflow_2026-12-31/sections_cfg7_open10.png)
- [Joint spacing × crossover screening maps](../../evidence/two_way_workflow_2026-12-31/map_cfg6_cfg7.png), [Config 6 beam maps](../../evidence/two_way_workflow_2026-12-31/top3_isobars_cfg6.png), [Config 7 beam maps](../../evidence/two_way_workflow_2026-12-31/top3_isobars_cfg7.png), [Delay & paper-move validation](../../evidence/two_way_workflow_2026-12-31/validation_and_delay.png)

| Item | Config 6 (`open12`) | Config 7 (`open10`) | Source / note |
|---|---:|---:|---|
| Woofer in `body.json` | **12PR300** (alt: 12PR320) | **10PR320** | `bodies/*/body.json` |
| Woofer `Sd` / cutout / BC / OD (mm) | 260.5 / 283 / 298.5 / 315.2 | 210.2 / 230 / 246 / 261.0 | `MECHANICAL_INPUTS.md` |
| Woofer depth / Xmax / net air | 140.6 mm / 4.92 mm / 1.90 L | 110.0 mm / 7.37 mm / 1.30 L | `12PR320`: d=135, Xmax=7.37 |
| Axis-to-axis spacing `S` (start) | **265 mm** (alt test: 290) | **240 mm** (alt test: 265) | Unsettled start values |
| Horn throat diameter / z | **Ø25.4 mm** (1″), `z = −243.7 mm` | **Ø25.4 mm** (1″), `z = −243.7 mm` | **Not 1.4″!** See catch below |
| Direct bolt-on CD reference | BMS 4550 (Ø123×52, 800 Hz) | BMS 4550 / 4552ND (1000 Hz) | `HF1440` (Ø35.8) needs adapter/resize |
| Horn mouth W × H (`x=0`) | 444.3 mm overall × 236.9 mm | 444.3 mm overall × 236.9 mm | `407.6 mm` inside `z > −12 mm` |
| Horn mouth `y` range (`x=0` / `x=±116`) | `−102.4..+134.5` / `−127.3..+127.7` | same | Midpoint **`+16.1 mm` above axis** at `x=0` |
| Mouth forward / cone hidden | `+0.02 mm` / **`0.0%`** | `+0.02 mm` / **`0.0%`** | `free_view.py`: open front |
| Lip → cone top edge (`x=0`) | 32.4 mm | 32.5 mm | Front elevation |
| Horn → woofer **flange OD** (`z = −10..0`) | **`+5.0 mm`** at `(0, −102.4, −0.7)` | **`+7.1 mm`** at `(0, −102.4, −0.7)` | **Tight for screws/gasket!** |
| Horn → woofer behind flange (`z < −10`) | `+16.7 mm` OD / `+32.8 mm` cutout | `+18.8 mm` OD / `+34.3 mm` cutout | Measured on `faces.npz` |
| Clearance behind BMS 4550 / woofer mag. | `124.3 mm` / `279.4 mm` | `124.3 mm` / `310.0 mm` | Placeholder box depth `420 mm` |
| Start cabinet `W × H × D` / gross vol | `580 × 900 × 420` / **208.8 L** | `580 × 800 × 420` / **185.0 L** | Oversized placeholders; `Ø60` port |
| Flush EQ'd+geo woofer delay | **`0.685 ms`** (LR2/4: `0.445`) | **`0.671 ms`** (LR2/4: `0.431`) | + CD internal path (TBD) |

## 2. What previous agents did wrong (do NOT repeat)

1. **Missed existing tools and wrote 10+ one-off scripts.** Nobody checked `alignment_study.py`, `alignment_refinement.py`, `crossover_study.py`, `component_assembly.py`, or `crossover_map.py` because `docs/TOOLS.md` did not list them.
2. **Locked spacing and crossover separately.** Previous runs fixed `S` (240/250/265/280/310 mm) and tested a single `fc` or forced equal `LR4/LR4` slopes. Freeing slopes, independent HP/LP corners, polarity, gain, and delay dropped `joint_map` cost from `9.87 → 6.73` (Config 6) and `9.40 → 6.64` (Config 7).
3. **Trusted prose summaries over raw CSVs and solve files.**
   - `126/134` in Dec 14's `cross_validation.csv` hides **19 dropped single-sided rows**, `24/30` (80%) agreement at 900 Hz, and `−1.18 dB` bias (`2.25 dB` max error) at 1100 Hz.
   - `06_FIND_THE_WORKFLOW.md` claimed forward overhang poses were never checked. **R1** (+80 mm, `12in`) *was* solved on 15 Dec (`r1_decomposition.txt`): the woofer shifted `3.01 dB / 6.8°` (±20° V), breaking the paper move and turning an estimated pass into a fail.
4. **Mixed time conventions and raw vs EQ'd delay.** Stored fields use `exp(−iωt)` while filters use `exp(+jωt)`. And `speaker_score.phase_delay_tau` reads raw un-EQ'd constant-acceleration fields (`0.246 ms` at 900 Hz on Config 4) instead of min-phase EQ'd delay (`0.510 ms`, matching geometry `0.536 ms` within `0.026 ms`; reconciled residual `0.004 ms`).
5. **Used the wrong score and clipped frequency/angle windows.** `system_best.py` / `speaker_v1` looked only at the horn above 2 kHz (steering to 400–600 Hz); `home_w1_12k7_v1` marked down horns that widen toward the woofer; quoting "55 ± 4°" from 800 Hz hid the `+45..+60°` upper null and `−50..−65°` lower lobe.
6. **Tucked the woofer or overhung the mouth.** All 40 stored speakers hang the mouth 60–130 mm forward; `tune_surface.py` still defaults to `ahead=30` and pulls lips over the cone unless constrained.
7. **Missed the 1-inch throat and tight flange clearance in `open12`/`open10`.** Several notes assumed `HF1440` (35.8 mm / 1.4″) drops onto the horn; the actual mesh throat is **25.4 mm (1″)**, and the horn lip clears the woofer's **outer flange ring** by only `+5.0 mm` (`open12`) / `+7.1 mm` (`open10`), not 12–15 mm.
8. **Left `2026*` folder globs in 7 scripts.** From `2027-01-01 UTC` onward they silently miss every new run folder (see `docs/ISSUES.md`).

## 3. What to do next (in order)

**Phase A — Housekeeping & rules (0 solves; ask owner first):**
1. Apply the 4 owner-approved rule/doc updates (`AGENTS.md`, `.claude/skills/hornlab-system-integration/SKILL.md` + `sync_skills.py`, `docs/START_HERE.md`, `docs/TOOLS.md`).
2. Fix `driver_note` in `hornlab_search/system/alignment_study.py` to check the **horn high-pass corner `fh`** (not target `fc_hz`), especially for asymmetric `LR2/LR4` splits.
3. Fix the 7 `2026*` globs listed in `docs/ISSUES.md` to `20*`.
4. Confirm with the owner: keep **1-inch (`25.4 mm`)** throat (BMS 4550 / 4552ND) or resize the wrapped horn throat to **1.4-inch (`35.8 mm`)** for `HF1440` / `DCX464`?

**Phase B — Practical box & flange check (0 solves, CPU):**
5. Size realistic cabinet `H/D/port` with `hornlab_search/system/bass_reference.py` / `tools/bassbox.py` (`12PR300` vs `12PR320` for Config 6, `10PR320` for Config 7; subtract 18 mm walls, bracing, horn rear volume, and `1.90 L` / `1.30 L` driver displacement). Replace the placeholder `Ø60 mm` port.
6. Verify flange bolt/gasket room (`+5.0 mm` / `+7.1 mm` is tight) — decide whether a slightly wider `S` (e.g., `275–290` / `250–265 mm`) or local lip trim is needed. Confirm `free_view.py` passes (`0.0%` hidden, `ahead <= 1 mm`).

**Phase C — First flush one-surface solves (ONLY after owner "yes"):**
7. Solve **Config 6** (`265`, optionally `290 mm`) and **Config 7** (`240`, optionally `265 mm`) flush to 4 kHz (`build_open.py ... bands` + `speaker.py`).
8. **Immediately run `python -m hornlab_search.system.alignment_study joint-map <solved_dir> --dz-mm 0`** on the real solves to turn `RED` estimates into `GREEN` facts. Measure `effective_spacing_mm` from 500 Hz to 1.6 kHz and show the owner estimated vs solved 500 Hz–4 kHz H/V beam maps side by side.

**Phase D — Tuning (after Phase C):**
9. Compare cabinet width (`580` vs `530 mm`, `open12_530`/`open10_530`).
10. Run one wall map (`tune_surface.py`, `ahead=0`, `500 Hz–2 kHz`, keeping `free_view.py` enforced at every step!) targeting the `+45..+60°` upper null and `500–750 Hz` transition.
11. Final check to `12.7 kHz` in Boundary Lab with real driver motor, T/S, and box air.

## 4. Additional research still needed

1. **1-inch vs 1.4-inch compression driver data & excursion below 900 Hz:** capture missing flange/depth drawings and **internal acoustic path length** (mounting flange to diaphragm/phase plug) for `BMS 4552ND`, `HF1440-8`, `HF146`, `ND1460A`; verify excursion and thermal limits for **shallow `LR2@680–810 Hz` high-pass filters**, which load the driver far harder than `LR4@900`.
2. **Acoustic centres & upper-angle null (`+40..+55°`) on flush one-surface cabinets:** we currently have **0** solved flush one-surface speakers (all 40 stored speakers overhang 60–130 mm). Measure how much of the `+45..+60°` null and `500–750 Hz` downward lean comes from the asymmetric mouth (`+134.5` vs `−102.4` ctr, `−127.3` dip) vs borrowed overhanging woofer baffles.
3. **Flush paper-move error bounds:** our `GREEN/YELLOW/RED` tiers (`≤10`, `10–25`, `>25 mm`) were calibrated on overhanging donors; re-calibrate on flush one-surface pairs once Phase C produces 2–3 solves.
4. **Port placement, tuning & chuffing:** size port area/length for real `Xmax` and SPL; check port-to-woofer interaction below 500 Hz and internal organ-pipe resonance inside the cabinet.
5. **Perceptual weighting of the whole-map cost:** compare `alignment_study.joint_map` rankings against CTA-2034 Listening Window, Early Reflections (ceiling/floor `±30–60°`), and Sound Power once real flush solves exist.
6. **PC archive replay (optional):** retrieve `system_runs/campaign_home_2026-12-11_epw8/cases/`, `runs/analysis/senior_review_2026-12-14/full.csv`, and standalone `response.npz` (`7432`, `X01`, `4f95`, `ddef`) only if reproducing Dec 14's exact `crossover_map.py`.
7. **Commercial IP review (owner item):** Meyer Sound `US8406445` (listed active to Dec 2030) covers a horn lip contoured around the woofer rim — check before selling.
