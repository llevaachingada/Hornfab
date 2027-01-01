# 08 Senior-review proposal: fixing agent rules, skills, routing, and structural checks for two-way spacing, crossover and delay

**Status:** PROPOSAL ONLY — **NOT encoded into `AGENTS.md`, `.claude/skills/**`, `docs/START_HERE.md`, `docs/TOOLS.md`, `docs/ACTIVE_STATE.md`, or `docs/knowledge/SCORING_REFERENCE.md`.** Prepared 2027-01-01 UTC on branch `task/two-way-spacing-xo-workflow` (`5c5c93c4`, branched from `main` `2de544ce`) for review by a senior thinking agent and owner sign-off before modifying binding rules or skills.

---

## 1. Git & scope status

| Ref | Commit | Meaning |
|---|---|---|
| `main` / `origin/main` | `2de544ce` (`2de544ce3c82036bd3e1df4bd662414ef565e0af`) | PR #99 merge; **does NOT contain this branch's work** |
| `task/two-way-spacing-xo-workflow` | `5c5c93c4` + this doc commit | Contains `alignment_study.py joint-map`, tests, evidence README, 7 PNGs, `07_NEXT_AGENT_BRIEF.md`, and this proposal |

No BEM solve was run. Only `hornlab_search/system/alignment_study.py`, `tests/system/test_alignment_study.py`, `docs/evidence/two_way_workflow_2026-12-31/*`, `docs/handoffs/shape_tuning_roadmap_2026-12-31/{07_NEXT_AGENT_BRIEF.md,08_SENIOR_REVIEW_SKILLS_AND_FIXES.md}`, and tracking logs (`CONTINUITY.md`, `ISSUES.md`, `CODE_MAP.md`, `CATALOG.md`, `handoffs/README.md`) were touched on this branch.

---

## 2. Root-cause failure taxonomy (why previous agents got this wrong)

Every failure below is grounded in direct file inspection or re-executed checks from this session.

### F1. Structural discoverability blind spot (why every agent missed existing tools)

- **Observation:** Searching `docs/TOOLS.md`, `docs/START_HERE.md`, and `.claude/skills/` for `alignment_study`, `crossover_map`, `free_view`, `tune_surface`, `system_best`, and `phase_delay_tau` returns **0 hits**. Only `docs/TOOLS.md:281` mentions `tools\system\assembly_render.py` for system layout/alignment, and only `docs/CODE_MAP.md:732` mentions `alignment_study.py`.
- **Structural root cause:** [`tools/agent/docs_health.py:73-77`](../../../tools/agent/docs_health.py#L73-L77) checks `hornlab_search/**/*.py` only against `CODE_MAP.md`, and checks only `tools/**/*.py` against `CODE_MAP.md + TOOLS.md`:
  ```python
  modules = [p... for p in (root / "hornlab_search").rglob("*.py") if ... not _named(p.stem, code_map)]
  tools   = [p... for p in (root / "tools").rglob("*.py")          if ... not _named(p.stem, both)]
  ```
  Yet `hornlab_search/system/` contains **9+ runnable CLI modules** (`if __name__ == "__main__":`): `alignment_study.py:1138`, `alignment_refinement.py:457`, `crossover_study.py:4950`, `bass_reference.py:954`, `woofer_seed.py:1900`, `screen_calibration.py:1120`, `installed_work_audit.py:309`, `fixed_preview.py:537`, `cli.py:609`. None of them trigger a `TOOLS.md` gap warning.
- **Secondary root cause:** [`.claude/skills/hornlab-find/SKILL.md:12-60`](../../../.claude/skills/hornlab-find/SKILL.md#L12-L60) stops at `START_HERE.md`, `TOOLS.md`, `docs/knowledge/`, `docs/research/README.md`, and `docs/evidence/CATALOG.md`. It never greps `hornlab_search/system/*.py` for `__main__` / `_cli` or `docs/evidence/*/scripts/`. As a result, successive agents wrote 10+ one-off scripts (`spacing_check.py`, `time_align.py`, `crossover_free.py`, `proportions.py`, `blend.py`, `system_best.py`, `crossover40.py`, `spacing_sweep.py`, `delay_check.py`, etc.).

### F2. Locking spacing/crossover separately & forcing equal `LR4/LR4` slopes

- **Evidence:** On Config 6 proxy (`open12`, `S=265 mm`, `dz=-60 mm`), locking textbook `LR4@850/LR4@850` (`0.685 ms`) gave `cost=9.87 | Vxo=4.40 dB | xo_lobe=−3.15 dB | tilt=4.54°`; freeing slopes, independent HP/LP corners, polarity, gain, and delay gave `LR2@680/LR4@935, +1 dB, p−1, 0.445 ms` (`cost=6.73 | Vxo=3.68 dB | xo_lobe=−7.24 dB | tilt=3.32°`) — see [`two_way_workflow_2026-12-31/README.md` §4](../../evidence/two_way_workflow_2026-12-31/README.md#4-joint-spacing--crossover-screening-maps-config-6--7-proxies).
- On Config 7 proxy (`open10`, `S=240 mm`, `dz=-80 mm`), textbook `LR4@900` gave `cost=9.40 | Vxo=4.13 dB | xo_lobe=−1.94 dB | tilt=6.91°`; free DSP gave `240/1000 LR2@900/LR4@1100, +2 dB, p−1, 0.431 ms` (`cost=6.64 | Vxo=3.56 dB | xo_lobe=−6.88 dB | tilt=3.87°`).
- **Rule gap:** [`.claude/skills/hornlab-system-integration/SKILL.md:45-47`](../../../.claude/skills/hornlab-system-integration/SKILL.md#L45-L47) states crossover is a joint property, **but prescribes no tool, grid, or free-DSP workflow**, so agents defaulted to one fixed `fc` and symmetric `LR4`.

### F3. Trusting prose summaries over raw CSVs and solved data

- **Evidence 1 (`126/134` headline):** Direct analysis of [`crowex_1in_system_2026-12-14/data/cross_validation.csv`](../../evidence/crowex_1in_system_2026-12-14/data/cross_validation.csv) (155 rows, 31 cases: 24 × `12in` on one `420×620×420` box, 7 × `10in` on one box, 5 crossovers):
  - **19 single-sided rows dropped** (`only_est=15`, `only_sol=4`; plus `neither=2`), including `a6b3a35c9367__10in` @ 800 Hz (sol infeasible vs est `4.28 dB`), `e3225da2241d__12in` @ 900 Hz (sol `5.30 dB` PASS vs est infeasible), and 16 rows at 1200 Hz (est feasible `27/31` vs sol `17/31`).
  - At **900 Hz** (where the 6 dB limit actually bites): **`24/30` (80%)** agreement (5 false fails `5.86–5.93` vs `6.23–6.51`; 1 false pass `LEAD-420__10in` `6.20` vs `5.83`).
  - At **1100 Hz**: bias **`−1.18 dB`**, max `|err|` **`2.25 dB`** (all 30/30 failed, masking error inside base-rate agreement).
- **Evidence 2 (false claim in handoff):** [`06_FIND_THE_WORKFLOW.md:30`](06_FIND_THE_WORKFLOW.md#L30) states: *"Forward positions were never checked."* In fact, **R1** (+80 mm forward, `12in`) *was* solved on 15 Dec ([`r1_decomposition.txt`](../../evidence/reference_speaker_2026-12-14/data/r1_verification/r1_decomposition.txt)): horn translated within `0.32 dB / 2.0°` (±20° V), while the **woofer shifted `3.01 dB / 6.8°`** (±20° V) and `3.11 dB / 16.2°` (±40° V), turning an estimated 900 Hz pass (`5.13 dB` robust) into a real fail (`NaN`).
- **Evidence 3 (propagated prose):** [`ACTIVE_STATE.md:17`](../../ACTIVE_STATE.md#L17) and [`CONTINUITY.md:13`](../../CONTINUITY.md#L13) repeated `"126 of 134 verdicts right"` uncritically.
- **Skill gap:** [`.claude/skills/hornlab-acoustic-integrity/SKILL.md:52-56`](../../../.claude/skills/hornlab-acoustic-integrity/SKILL.md#L52-L56) flags NaN/sentinel fills, **but does not explicitly require checking dropped single-sided feasibility rows, per-stratum agreement (at the active threshold), or donor concentration before citing a validation ratio**.

### F4. Time-convention (`exp(−iωt)` vs `exp(+jωt)`) and raw-vs-EQ'd delay conflation

- **Evidence:** Stored BEM fields use `exp(−iωt)` while causal DSP filters use `exp(+jωt)`. On Config 4 (`sloop_pl_spk_lt_load_12_280__0_full`, 40 Hz–4 kHz, driver exit 183.7 mm behind cone = **`0.536 ms`**):
  - [`speaker_score.py:1061`](../../../hornlab_search/system/speaker_score.py#L1061) `phase_delay_tau` reads **raw un-EQ'd constant-acceleration fields** → **`0.246 ms`** at 900 Hz (`raw_tau_fit_ms = 0.763 ms`).
  - [`alignment_study.py:512`](../../../hornlab_search/system/alignment_study.py#L512) `reconcile_delay` strips minimum-phase (what real DSP EQ does) → `0.540` (horn) − `0.030` (woofer) = **`0.510 ms`** (max residual `0.77°`).
  - Minimum-phase difference at `897.97 Hz` = **`−0.260 ms`** (`84.0°`). Reconciled residual = **`0.004 ms`** (`0.005 ms` on Config 7 proxy).
- **Skill gap:** [`hornlab-system-integration/SKILL.md:16-24`](../../../.claude/skills/hornlab-system-integration/SKILL.md#L16-L24) states the `exp(+jωt)` contract, **but neither it nor `hornlab-acoustic-integrity/SKILL.md:24-36` warns about `phase_delay_tau` returning raw un-EQ'd delay (~86° off at 900 Hz if pasted into an EQ'd speaker)** or points to `reconcile_delay` / [`KH-068`](../../knowledge/claims/KH-068_woofer_delay_is_the_horn_path.md).

### F5. Wrong score for the job & clipped frequency/angle windows

- **Evidence:**
  - [`docs/handoffs/two_way_six_2026-12-29/scripts/system_best.py:66`](../two_way_six_2026-12-29/scripts/system_best.py#L66) evaluates the horn's vertical beamwidth **alone from 2000 Hz up** (`("V", r.spl_v_db, r.v_angles_deg, 2000.)`) and has no throat-loading term — steering toward `400–600 Hz`.
  - Yet [`docs/knowledge/SCORING_REFERENCE.md:24`](../../knowledge/SCORING_REFERENCE.md#L24) **still recommends `system_best.py`** for `"A complete two-way, best possible"` without mentioning that blind spot!
  - [`AGENTS.md:97-98`](../../../AGENTS.md#L97-L98) also points straight to `system_best.py` without that caveat.
  - Quoting `"55 ± 4°"` starting at `800 Hz` ([`05_NEXT_AGENT.md:62`](05_NEXT_AGENT.md#L62)) hid the **`+45..+60°` upper null**, **`−50..−65°` lower lobe**, and **`500–750 Hz` downward lean** ([`05_NEXT_AGENT.md:19-26`](05_NEXT_AGENT.md#L19-L26)).

### F6. Stale overhang/tuck defaults & conflicting owner-rule eras

- **Evidence:**
  - All 40 restored two-way solves hang the horn mouth `60–130 mm` forward (ruled out for new designs on 2026-12-31, [`AGENTS.md:56-71`](../../../AGENTS.md#L56-L71)).
  - [`tune_surface.py:48`](../../evidence/one_surface_2026-12-27/scripts/tune_surface.py#L48) still defaults to `ahead=30.` (and lets the lip pull over the cone without `free_view.py` inside the step).
  - [`AGENTS.md:160-175`](../../../AGENTS.md#L160-L175) still reads `"Start the present 10PR320, 900–1000 Hz study at 220 mm"` without noting that `220 mm` violates `0%` cone tuck on a flush one-surface `10PR320` (`s_min_legal = 240 mm` on `open10`).
  - [`.claude/skills/hornlab-system-integration/SKILL.md:88-93`](../../../.claude/skills/hornlab-system-integration/SKILL.md#L88-L93) still points to `wrap_speakers.py` (which uses overhanging boxes AND has the `2026*` bug at line 32!).

### F7. Mechanical provenance trusted from prose instead of `faces.npz`

- **Evidence** (direct vertex measurement on `bodies/{open12,open10}/faces.npz`, [`07_NEXT_AGENT_BRIEF.md` §1](07_NEXT_AGENT_BRIEF.md#1-visuals-and-verified-mechanical-dimensions-from-real-meshes)):
  - Both meshes have a **Ø25.4 mm (1″) throat** at `z = −243.7 mm` — NOT `35.8 mm` (1.4″) for `HF1440`!
  - Front **flange OD** (`z = −10..0`) clearance is **`+5.0 mm`** (`open12`, `12PR300`) and **`+7.1 mm`** (`open10`, `10PR320`) at `(0, −102.4, −0.7)`, whereas [`05_NEXT_AGENT.md:64`](05_NEXT_AGENT.md#L64) stated `"12 mm, tight | 15 mm"`. (Behind the flange `z < −10`: `+16.7 / +18.8 mm` OD, `+32.8 / +34.3 mm` cutout.)
  - Mouth midpoint sits **`+16.1 mm` above driver axis** on `x = 0` (`y = −102.4..+134.5`, dipping to `−127.3` at `x = ±116 mm`).
  - Cabinet start sizes are oversized placeholders (`208.8 L` / `185.0 L` gross, `Ø60 mm` port).
- **Skill gap:** [`hornlab-acoustic-integrity/SKILL.md:37-42`](../../../.claude/skills/hornlab-acoustic-integrity/SKILL.md#L37-L42) checks throat/mouth/symmetry *acoustically*, but does **not** instruct agents to verify **bolt-on exit diameter vs chosen driver, flange OD clearance (not just cutout/basket rear), and cabinet gross volume/port area** directly from the mesh before quoting compatibility or clearances.

### F8. Concrete code bugs left unflagged

1. **Year-glob bug (`2026*`, live failure since `2027-01-01 00:00 UTC`):** 7 scripts miss every new solve folder:
   - [`tools/analysis/gp_calibration.py:78`](../../../tools/analysis/gp_calibration.py#L78)
   - [`docs/evidence/crowex_1in_loading_2026-12-14/scripts/archive_scan.py:10`](../../evidence/crowex_1in_loading_2026-12-14/scripts/archive_scan.py#L10)
   - [`docs/evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py:32`](../../evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py#L32)
   - [`docs/evidence/reference_speaker_2026-12-14/scripts/speaker_loop.py:38`](../../evidence/reference_speaker_2026-12-14/scripts/speaker_loop.py#L38)
   - [`docs/evidence/reference_speaker_2026-12-14/scripts/cma_night.py:61`](../../evidence/reference_speaker_2026-12-14/scripts/cma_night.py#L61)
   - [`docs/evidence/reference_speaker_2026-12-14/scripts/wall_night.py:66`](../../evidence/reference_speaker_2026-12-14/scripts/wall_night.py#L66)
   - [`docs/handoffs/two_way_six_2026-12-29/scripts/two_way_set.py:92`](../two_way_six_2026-12-29/scripts/two_way_set.py#L92)
2. **[`alignment_study.py:764-772`](../../../hornlab_search/system/alignment_study.py#L764-L772) `_driver_rating_note(fc_hz)`:** checks target `fc_hz` instead of the **actual horn HP corner `fh_hz`**, ignores **filter slope** (`LR2` vs `LR4`), and ignores **throat exit diameter** (`25.4` vs `35.8 mm`). On Config 7 #1 (`240/1000`, `LR2@900/LR4@1100`), it printed `BMS 4552ND (1000 Hz)` even though `fh = 900 Hz`.
3. **Hash-refusal deadlock:** `assembly-fit` and `alignment_refinement.py` refuse restored two-way solves when installed case and standalone horn carry different design hashes (documented in `docs/ISSUES.md`, not yet fixed).

### F9. Paper-move trust boundaries were unstated

- Verified on 6 real same-horn, different-pose pairs ([`two_way_workflow_2026-12-31/README.md` §2](../../evidence/two_way_workflow_2026-12-31/README.md#2-paper-move-accuracy-on-6-real-same-horn-different-pose-pairs)): `GREEN ≤10 mm` (`d20` err `−0.2..+0.2 dB`), `YELLOW 10–25 mm` (`−0.4..+0.1 dB`), `RED >25 mm / overhanging donor` (`+2.4..+3.5 dB` on `B1_12p`). Note also: `MoveH` and `MoveW` give **identical** normalized V-map error (the physics difference is donor baffle scattering, not algebra). All Config 6/7 donor maps today are **RED** until flush one-surface solves exist.

---

## 3. Exact proposed fixes (for senior review — NOT applied yet)

> **Propagation rule ([`tools/agent/sync_skills.py:1-18`](../../../tools/agent/sync_skills.py#L1-L18)):** Edit `.claude/skills/<id>/SKILL.md` **only**, then run `python tools/agent/sync_skills.py` to regenerate `.agents/skills/` (Codex + OpenCode). Never create `.opencode/skills/` (it shadows shared skills).

### P1. `AGENTS.md` (keep lean; replace stale pointers, do not bloat)

- **Lines 73–78** (replace interim note pointing to `06_FIND_THE_WORKFLOW.md`):
  > **OWNER RULE (2027-01-01): joint spacing, crossover and delay before any two-way solve or ranking.**
  > Run `python -m hornlab_search.system.alignment_study joint-map <case> ...` with free slopes, corners, polarity, gain and reconciled delay (never lock one value or force equal `LR4`). Show the **full 500 Hz–4 kHz H & V beam maps**, state **EQ'd+filter delay**, **horn HP corner `fh` + throat-exit driver match**, and **`GREEN/YELLOW/RED` confidence tier** (`RED` = donor >25 mm or overhang; never propose a layout as settled from `RED`). Method: [`docs/evidence/two_way_workflow_2026-12-31/README.md`](docs/evidence/two_way_workflow_2026-12-31/README.md).
- **Lines 97–98** (add 1-line warning on `system_best.py`):
  > *(Caveat: `system_best.py` scores the horn alone vertically from 2 kHz up and has no loading term; do not use it to choose a crossover or spacing — use `alignment_study joint-map`.)*
- **Lines 160–175** (clarify scope of Dec 15 `220 mm` start):
  > *(Superseded for flush one-surface designs by the 2026-12-31 no-tuck/no-overhang rules above; `220 mm` applies only to historical overhanging freestanding controls.)*

### P2. `.claude/skills/hornlab-system-integration/SKILL.md` (+ `sync_skills.py`)

Add a new **§2b "Joint spacing, crossover, delay and move confidence"**:
1. Canonical screening command: `python -m hornlab_search.system.alignment_study joint-map CASE --spacings ... --fcs ... --dz-mm ... --s-min-legal ... --out-json ...`.
2. **Owner flush geometry rules (2026-12-31):** `0%` cone hidden (`free_view.py`), mouth `≤ 1 mm` forward of woofer rim (`ahead=0` in `tune_surface.py`), `s_min_legal` set from actual mesh geometry before running the map.
3. **Delay rule (`reconcile_delay` / `KH-068`):** never plug raw `speaker_score.phase_delay_tau` (`0.246 ms` on Config 4) into an EQ'd speaker. Always report `geom_woofer_delay_ms`, `minphase_woofer_delay_ms`, `raw_phase_delay_tau_ms`, plus filter-phase offset when slopes are asymmetric.
4. **Driver-fit check:** check actual **horn HP corner `fh_hz`** (not nominal `fc_hz`), **filter slope** (`LR2` loads much harder than `LR4`), AND **throat exit diameter** (`25.4 mm` 1″ vs `35.8 mm` 1.4″) directly from `faces.npz` — never assume `HF1440` fits a 1″ horn.
5. **Move confidence tiers:** `GREEN` (≤10 mm, non-overhanging change), `YELLOW` (10–25 mm), `RED` (>25 mm or overhanging donor — screening only; **re-run `joint-map --dz-mm 0` after solving finalists**). Cite R1 (`r1_decomposition.txt`: `3.01 dB` woofer shift).
6. **Whole-map judging:** show both H and V from **500 Hz to 4 kHz** (flag `±30–60°` floor/ceiling dips and lobes, `500–750 Hz` tilt, `20–60°` pinches). Never rank on `"55 ± 4°"` from 800 Hz alone or `system_best.py`.
7. Mark **§Complete-speaker search line 91** (`wrap_speakers.py`) as historical overhanging workflow (and warn about its `2026*` glob bug until fixed).

### P3. `.claude/skills/hornlab-acoustic-integrity/SKILL.md` (+ `sync_skills.py`)

Targeted additions in 3 existing sections (no bloat, zero invented thresholds):
- **§2 (Units, sign and normalisation):** add **time-convention conjugation** (`exp(−iωt)` stored BEM fields vs `exp(+jωt)` causal DSP filters) and **raw vs min-phase EQ'd delay** (`phase_delay_tau` includes raw constant-acceleration quarter-turn / min-phase tilt; use `reconcile_delay` for EQ'd systems).
- **§3 (Geometry provenance):** add **mechanical fit on the mesh** — read actual `throat` diameter, front **flange OD** clearance (`z = −10..0`, not just cutout or rear basket), mouth midpoint offset vs driver axis, and gross box volume/port diameter directly from `faces.npz` before quoting driver compatibility or clearance.
- **§4 (Sampling, distance and censoring):** add **dropped single-sided feasibility rows & base-rate inflation** — when quoting a validation match (e.g., `126/134`), always report total rows, dropped single-sided counts, per-stratum agreement where the threshold actually separates cases, and donor-box concentration.

### P4. `.claude/skills/hornlab-find/SKILL.md` (+ `sync_skills.py`)

Add **step 2b** after `docs/TOOLS.md`:
- Also check runnable package CLIs and evidence scripts before concluding no tool exists:
  ```bash
  rg -n "if __name__ ==|def _cli\(|def main\(" hornlab_search/system/
  rg -n "<topic>" docs/evidence/*/scripts/ docs/handoffs/*/scripts/
  ```
- Note cross-platform `rg` equivalents alongside PowerShell examples (Linux cloud agents don't have `Get-Content` / `Test-Path`).

### P5. `docs/START_HERE.md:49`

Replace row 49 with:
`| **Choose spacing, crossover and delay for a horn over a woofer** | ` + "`python -m hornlab_search.system.alignment_study joint-map`" + ` + [two-way workflow & evidence](evidence/two_way_workflow_2026-12-31/README.md) + [Config 6/7 brief](handoffs/shape_tuning_roadmap_2026-12-31/07_NEXT_AGENT_BRIEF.md). Historical Dec 14 predecessor: [crossover_map.py](evidence/crowex_1in_system_2026-12-14/README.md) |`

### P6. `docs/ACTIVE_STATE.md` (must stay ≤ 90 lines per `docs_health.py:30`, currently 71 lines)

- Replace **line 17** (`06_FIND_THE_WORKFLOW.md`, `"126 of 134 verdicts right"`) with `alignment_study joint-map` + link to `07_NEXT_AGENT_BRIEF.md` & `08_SENIOR_REVIEW_SKILLS_AND_FIXES.md`.
- Update **line 18** (`Config 6/7`): note `25.4 mm` 1″ throat, `+5.0/+7.1 mm` front flange OD clearance, and `RED` screening status until solved.
- Flag **line 23** (`system_best.py` / `400–600 Hz`): explicitly note horn-alone V from 2 kHz up.
- Promote the **`2027-01-01` `2026*` glob failure** from buried line 40 to a live caution in "Rules that catch people out" until fixed.
- Update **line 47** to point to `alignment_study joint-map` instead of `06_FIND_THE_WORKFLOW.md`.

### P7. `docs/TOOLS.md` (add table under System tools near line 281)

Add verified rows (command, GPU `n`, source link) for:
- `python -m hornlab_search.system.alignment_study joint-map <case_dir> ...` (canonical joint spacing × crossover × delay screening tool)
- `python -m hornlab_search.system.alignment_refinement <case_dir> [fc ...]`
- `python -m hornlab_search.system.crossover_study` / `bass_reference` / `woofer_seed` / `installed_work_audit`
- `docs/handoffs/shape_tuning_roadmap_2026-12-31/scripts/free_view.py` (binding 0% cone-tuck check) & `build_open.py`
- `docs/evidence/crowex_1in_system_2026-12-14/scripts/crossover_map.py` (labeled **historical Dec 14 predecessor — hardcoded PC paths**)

### P8. `docs/knowledge/SCORING_REFERENCE.md:24`

- Mark `system_best.py` row with its real blind spot: **"Horn vertical beam evaluated alone from 2000 Hz up; no throat loading; do NOT use to pick crossover/spacing."**
- Add row: **"Choosing spacing, crossover, delay, slopes & level together (screening)"** → `alignment_study.py joint-map` (`alignment_joint_map_v1`), noting its own limits (`RED` on overhanging donors, ideal piston/no real driver motor or box air, weights uncalibrated against CTA-2034).

### P9. `docs/knowledge/claims/KH-068_woofer_delay_is_the_horn_path.md`

Add `alignment_study.py:reconcile_delay` to `code_anchors` and `docs/evidence/two_way_workflow_2026-12-31/README.md` (`§3`) to `evidence` (adds exact `0.004 ms` reconciliation between `phase_delay_tau` and min-phase EQ'd delay on Config 4).

### P10. Structural enforcement in code & tests (prevents silent drift)

Prose rules decay; automated checks hold:
1. **`tools/agent/docs_health.py:69-77`:** also scan `hornlab_search/system/*.py` files containing `if __name__ == "__main__":` (or `def _cli(`) and require them to be named in **`docs/TOOLS.md`** (not just `CODE_MAP.md`). Add a unit test in `tests/test_docs_health.py`.
2. **`hornlab_search/system/alignment_study.py:764-772` (`_driver_rating_note`):** pass `(fh_hz, hp_slope, throat_diameter_mm)` instead of `fc_hz` alone — explicitly flag `fh < rated_hz`, shallow `LR2`, and `1″ vs 1.4″` exit mismatch. Add unit test in `tests/system/test_alignment_study.py`.
3. **Fix all 7 `2026*` globs → `20*`** (exact list in F8 above) and add a small regression test scanning live `tools/` and `docs/{evidence,handoffs}/*/scripts/` for `runs/2026*` or `.glob("2026*`.
4. **`tune_surface.py:48`:** change default `ahead=30.` → `ahead=0.` (or require explicit `--ahead` with owner override) and call `free_view.view()` inside the step constraint — prevents accidental tucking/overhang.
5. **Optional pre-solve guard:** add a small check in `build_open.py` / queue preflight refusing a two-way solve proposal lacking a `joint-map` JSON path, `free_view` pass, stated `fh`/driver exit, and `confidence` tier.

---

## 4. Questions for the senior reviewing agent (attack these first)

1. **`AGENTS.md` weight vs discoverability:** should the joint-map requirement live as a 2-line hard pointer in `AGENTS.md` with full details only in `hornlab-system-integration/SKILL.md`, to avoid bloating `AGENTS.md` further?
2. **`alignment_study.py` cost weights & `LR2` bias:** `joint_map` currently picked `LR2@680–900 / LR4@935–1100` on 5 of 6 shortlist entries. Is that physically sound (phase/lobing gain outweighs thermal/excursion cost), or should `joint_map` carry a driver-excursion / sub-corner slope penalty (or separate "driver-safe `LR4+`" vs "unconstrained" shortlist columns)?
3. **Exact home for the canonical tool:** is extending `alignment_study.py` (`joint_map`, 1,141 lines now) the cleanest long-term seam, or should `joint_map` be split into a sibling module (e.g. `hornlab_search/system/joint_map.py`) once `crossover_study.py` / `component_assembly.py` are reconciled?
4. **Scope of `docs_health.py` expansion:** should it enforce `TOOLS.md` coverage for `hornlab_search/**/*.py` CLI modules only, or also flag `docs/evidence/*/scripts/` tools referenced by `ACTIVE_STATE.md` / `START_HERE.md`? (Flagging *all* historical evidence scripts would create noise.)
5. **Hardening `tune_surface.py`:** since `docs/evidence/one_surface_2026-12-27/scripts/tune_surface.py` is inside a dated evidence folder, should we patch its default `ahead=30.` in place (breaking historical default replay) or promote a flush-safe wrapper/flag instead?
6. **Flush error bounds:** should `GREEN/YELLOW/RED` stay strictly `RED` whenever `donor_overhang_mm > 0`, and once 2–3 flush one-surface solves exist, what exact validation metric (e.g. `|ΔV_xo_rms|`, `|Δdrop20|`, `|Δrefl_dip|`) sets the flush thresholds?
7. **PC archive parity:** is replaying Dec 14's exact `crossover_map.py` on PC-only `system_runs/` worth doing, or are the 40 restored speakers + upcoming flush Config 6/7 solves sufficient to retire `crossover_map.py` as historical reference?

---

## 5. Citations

- **Repo evidence & data:** [`docs/evidence/two_way_workflow_2026-12-31/README.md`](../../evidence/two_way_workflow_2026-12-31/README.md), [`docs/evidence/crowex_1in_system_2026-12-14/data/cross_validation.csv`](../../evidence/crowex_1in_system_2026-12-14/data/cross_validation.csv), [`docs/evidence/reference_speaker_2026-12-14/data/r1_verification/r1_decomposition.txt`](../../evidence/reference_speaker_2026-12-14/data/r1_verification/r1_decomposition.txt), [`docs/handoffs/shape_tuning_roadmap_2026-12-31/spacing_check.txt`](spacing_check.txt), [`docs/handoffs/shape_tuning_roadmap_2026-12-31/07_NEXT_AGENT_BRIEF.md`](07_NEXT_AGENT_BRIEF.md), [`docs/research/compression_driver_measurements_2026-12-14/MECHANICAL_INPUTS.md`](../../research/compression_driver_measurements_2026-12-14/MECHANICAL_INPUTS.md), [`docs/knowledge/claims/KH-068_woofer_delay_is_the_horn_path.md`](../../knowledge/claims/KH-068_woofer_delay_is_the_horn_path.md).
- **Code & automation:** [`hornlab_search/system/alignment_study.py`](../../../hornlab_search/system/alignment_study.py), [`hornlab_search/system/speaker_score.py:1061`](../../../hornlab_search/system/speaker_score.py#L1061), [`tools/agent/docs_health.py:73-77`](../../../tools/agent/docs_health.py#L73-L77), [`tools/agent/sync_skills.py:1-18`](../../../tools/agent/sync_skills.py#L1-L18), [`docs/handoffs/two_way_six_2026-12-29/scripts/system_best.py:66`](../two_way_six_2026-12-29/scripts/system_best.py#L66), [`docs/evidence/one_surface_2026-12-27/scripts/tune_surface.py:48`](../../evidence/one_surface_2026-12-27/scripts/tune_surface.py#L48).
- **External references cited in [`04_SOURCES.md`](04_SOURCES.md) & [`KH-068`](../../knowledge/claims/KH-068_woofer_delay_is_the_horn_path.md):** Smith, Keele & Eargle 1983 (JBL 4430), PURIFI acoustic-center/delay tech note, Rane Note 160, Meyer Sound `US8406445B1`, plus Horbach–Keele (2007), Vanderkooy acoustic-center shift, and CTA-2034 (Toole/Olive) early reflections.
