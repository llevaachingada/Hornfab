# Reusable acoustic components — senior reconciliation and CPU evidence (2026-12-16)

**Status:** CPU-only implementation and paired diagnostic evidence. No new BEM solve, GPU job,
engine upgrade, installation or production scoring change. The installed reference remains the
only verified loudspeaker result; component preview carries `SCREEN_COMPLEX_APPROX`, no installed
pass badge.

**Canonical checkout:** `C:/Users/hunte/Hrns/hornlab-search` at `8314dca1` (`task/rev55-sci-2026-12-11`)
with other lanes' uncommitted docs/explorer work preserved. Active GPU lane left untouched
(reference-speaker P3 night / Julia pid 5972; no lock file at inspection). Old `hornlab-runtime-rev6*`
worktrees remain read-only provenance.

## 1. Reconciliation with Rev 6 and the 2026-12-15 Installed GUI

| Amendment item | Decision | Current state / evidence |
|---|---|---|
| Existing stored-case replay, A/B, DSP, fit, geometry, library, deliberate installed plan/job | **Already done — keep unchanged** | Dec-15 implementation in `system/installed_replay.py`, `gui/data_installed_*.py`, `gui/static/hw_installed.js`, `gui/jobs.py`; focused tests pass on this tree. |
| Replay existing complex fields; inventory actual complex horn + cabinet fields | **Extended** | New `system/component_assembly.py` inventory/binding/loader; real census below. |
| BL-style validated complex interpolation / portable component reference / cached coherent evaluation | **Extend, with corrections** | Borrowed only the delay-compensated linear frequency formula and nearest-direction sampling as an independent NumPy implementation; no upstream code copied. |
| Instant approximate assembly + deliberate promotion in existing GUI | **Extended, currently refused on real 10in_28L** | Additive “Component preview (CPU)” panel in `#/hw/installed`, GET `/api/hw/component-inventory`, POST `/api/hw/assembly-preview`; returns the typed missing-cabinet refusal + labelled ideal-piston magnitude fallback and keeps installed replay available. |
| Real woofer/cabinet library with provenance; agent API/batch | **Partial** | BL independent cabinet results are discoverable/loadable as prototype components; no independent 10in_28L/12in current reference cabinet field exists. `system.cli` adds `component-inventory` and `assembly-preview`; core Python API exposes `component_from_bl_headless`, `evaluate_components`, `preview_for_case`. |
| Trace-backed near-field reconstruction / cheap scattering correction | **Refuse for now (P2 conditional)** | 127 `traces.npz` exist only in horn-only sculpt runs (no installed-case traces, no cabinet traces). No near-field or correction math was added. |
| Deploy boundary/coupled ROM, factor cache, RHS reuse | **Refuse/defer** | Local BEAT fork `38e5b1f` has no Deploy files; upstream `63b199df` is not the local runtime identity. No engine change. |
| New solver/objective/scheduler/parallel GUI/crossover engine | **Refuse** | None created; `dsp.py`, `combine.py`, `installed_replay.py`, `speaker_score.py`, `speaker_fitness.py` identities unchanged. |

### Data census (live tree, CPU metadata only)

```
163 solved installed cases / 116 designs (live tree; count drifts as other lanes finish)
 42 have a standalone horn response (74 missing)
127 traces.npz files (horn-only sculpt runs; none installed/cabinet)
Boundary Lab results: 9 independent cabinet/woofer results, 25 assembled (not usable as cabinet)
   incl. ev_wide_default_real: V_rms (2.83 V ref), 25 freqs 200-2500 Hz, 37+37 H/V cuts at 2 m,
   box 320x500x360 mm, 12PR300 real motor / 200 mm geometry proxy; not a 10in_28L field.
Internal `hornfab-component-artifact-v1` registry: 0 entries
Installed fields: tags (2,3,4) = throat, cone, port; 51 or 28 freqs; 10 m; no independent cabinet.
Preview binding line: standalone horn response is a symmetry-reduced quadrants="1" mesh
(digest 43f1cf673681), while the installed case horn mesh is sha f8f1cfc8e2ae... / quadrants
"1234"; `component_binding.mesh_lineage.same_mesh_identity=false` is now explicitly disclosed and
warned on the preview/refusal path (a preview is NOT the installed reference's mesh).
```

The 10in_28L/10PR320 reference speaker has **no** independent complex cabinet/woofer field on
disk. The only existing matched 12″ pair is `ev_wide_default_real` (cabinet-only) and
`ev_assembled_motor_real` (assembled), plus standalone horn response for design `9e02db06ecc3`
(12 frequencies, 2 m, quarter mesh). This pair is a retrospective diagnostic, not the current
10in_28L box.

## 2. Upstream review — exact reuse map and corrected claims

Pinned review commits (read-only): Boundary Lab `9213da7d886718f9d395ca1396bb4981ea728aac`,
Boundary Lab Deploy `9640d89d32eeba2bdbf7ee9f0ba8baa1f93f18d9`, BEAT Engine
`63b199df4d72b4b8c68c6a6fb31b72494bee2685`. Upstream files were fetched to a temporary review
folder; nothing was vendored. Local runtime identity is installed `hornlab-beat-bem 0.2.0`
(`38e5b1f8ca840ebf6351c54611a08fedb1a0750f`, fork HEAD `perf/skip-fused-identity-cache`), no
Deploy files; local fork contains `BeatEngineSpeakerRom.jl` (parity PG ROM, not API-exposed and
not BL continuous ROM).

| Upstream source | Actual finding | HornFab decision |
|---|---|---|
| `boundary-lab/src/blab/adaptive_pattern.py` + `tests/test_adaptive_pattern.py` | Delay-compensated linear interpolation is exact at knots, 9-log-spaced start + midpoint/off-centre checks, 512 default budget. `pattern_errors` is a worst-direction port-vector relative error and per-direction port-max ratio — not “per-port sphere RMS/peak-normalized max” as the amendment phrased it. | Adopt the **formula and validation design** independently in `component_assembly.py`; no 512-solve mandate; no continuous certification for sparse HornFab data. |
| `boundary-lab/src/blab/speaker_package.py` | Package rotation `(x,y,z)->(x,z,-y)` proper det +1; new exports label `exp(+iωt)` but unlabelled schema-v1 packages default to legacy `exp(-iωt)` and must be conjugated once. `validate_speaker_package` checks schema/version/checksums and `allow_pickle=False`, but has **no** archive-size/member/path-traversal/little-endian limits. | Do not attribute security limits to BL. Internal artifacts use our own bounded fail-closed reader; BL package import not added in this pass (no blocker for internal preview). |
| `boundary-lab/src/blab/speaker_preflight.py`, `speaker_symmetry.py` | Preflight is a Level-3 storage/working-set estimator, not acoustic/coordinate QA. `speaker_symmetry.py` expands full-domain meshes; actual trace expansion is `expand_bem_boundary_symmetry` (x/xy P1/DP0 winding/shared-node copy). | Not reused now; P2 only. Existing `solve/traces.py` and mesh QA remain authoritative for HornFab. |
| `boundary_lab_deploy/src/boundary_deploy/{package_format,packages,phasor,geometry,filters,solve,continuous}.py` | Python reader is a contract subset; Deploy TS loader does not verify checksums. `prepare_deploy_solve_request` is a CPU stager requiring Level 2 fixed sources and an exact exported frequency, not a CPU pattern evaluator. Level 1 TS `field.ts` does nearest-direction angular lookup + delay-compensated frequency interpolation + `(radial ratio) exp(-jk Δr)` propagation; no angular phase interpolation. | Reuse formulas independently; keep HornFab DSP (`dsp.filter_bank`) rather than Deploy filters; no boundary/ROM backend work. |
| BEAT Engine `julia_local/deploy_*.jl`, `continuous_speaker_rom.jl`, docs | Upstream performance/ROM reference only; local fork pin is older/different and active solves must not change. | No migration; record only. |

### Licensing / attribution facts

- Boundary Lab and Deploy ship GPLv3 text only (no SPDX/`license` field): treat as **GPL-3.0**, do
  not assume “or later”.
- Local `hornlab-beat-bem` is **GPL-3.0-or-later** (installed metadata and `pyproject.toml`);
  `VENDORING.md` is its GPL-3 §5(a) modification notice.
- HornFab declares **AGPL-3.0-or-later** (`pyproject.toml:10`, `README.md:234`); the checkout has
  **no root `LICENSE` file** — owner/legal should add the AGPLv3 text before distribution.
  GPLv3 + AGPLv3 can be combined under AGPLv3 with GPL notices/source preserved and AGPL §13
  network-source offer met.
- New code is an independent implementation from the published formulas with explicit
  attribution to JW Sound / Boundary Lab and commit pins in the module docstring; no upstream
  code or tests were copied. Credit: **JW Sound / Boundary Lab** (`boundary-lab`,
  `boundary_lab_deploy`, BEAT Engine).

## 3. What was implemented (smallest change set)

New files only, plus thin parent-owned route/CLI/panel hooks:

- `hornlab_search/system/component_assembly.py` — CPU-only component artifact contract/inventory,
  standalone-horn conversion (`accel_to_canonical`), internal `hornfab-component-artifact-v1`
  loader/writer, BL headless independent-cabinet importer via `boundarylab.bl_results`,
  coherent evaluator (exact receiver distance/origin/orientation, nearest stored angular
  sampling with hard support refusal, delay-compensated linear frequency interpolation marked
  `continuous_certified=false`, phase applied once), bounded byte LRU caches, JSON-safe
  `preview_for_case`.
- `hornlab_search/gui/data_installed_preview.py` + server routes
  (`GET /api/hw/component-inventory`, `POST /api/hw/assembly-preview`).
- `hornlab_search/gui/static/hw_installed_preview.js` + 22-line additive hook in `hw_installed.js`:
  mode strip “Installed BEM (verified case)” / “Instant preview (isolated fields)”, refusal with
  reason/remedy + piston fallback, no POST when cabinet absent, no installed pass badge,
  latest-only debounce/abort.
- `hornlab_search/system/cli.py` — `component-inventory`, `assembly-preview`, `assembly-fit`
  (bounded CPU candidate fit via `fit_preview_for_case`; never auto-applied).
- `tests/system/test_component_assembly.py` (48 CPU tests),
  `tests/system/test_gui_installed_preview.py` (5 tests),
  `tests/system/test_gui_installed_preview_lifecycle.py` + `tests/gui_installed_preview_lifecycle.mjs`.
- `tools/system/component_assembly_check.py` — section A zero-pose parity, B pose-shift sign,
  C census, D existing 12″ BL paired diagnostic.

Key design decisions:
- **Two level modes are separate:** `relative_at_fc` (research branch-normalised preview,
  allowed across per-input mismatch, `combine_used=false` reported) and `calibrated` (requires
  compatible declared per-input/reference; `combine.combine` used; unknown voltage reference
  refused).
- **No 3D from cuts:** cuts-only observation runs H/V metrics only; balloon/DI/sound-power are
  unavailable and never synthesized.
- **Promotion is deliberate:** preview never creates a job; verified installed BEM remains the
  existing `installed-plan` → approval → `installed-bem` path; draft/A stay preserved.
- **No reduced-order coupling work:** P2/Deploy trace/ROM rejected until G1 shows a material
  deficit and a cheaper targeted installed solve is tested.

## 4. Paired validation results (CPU only, existing data)

Command: `.venv\Scripts\python.exe tools/system/component_assembly_check.py`
(report: `system_runs/component_assembly_check/component_assembly_check_2026-12-16.json`;
no solver/GPU/job called — 9 entry points monkeypatched to raise, `solver_called=False`).

```
[A] zero-pose parity 40a696512195__10in_28L__spacing220_p80:
    max|dp|/max|p| = 1.294e-07 (unambiguous 2.003e-16, 130 duplicate-dir columns),
    d_seated +0.000 dB, d_ripple +0.000 dB, d_drop +0.000 dB -> PASS
[B] 40a696512195 p80 -> p120 @ default (xo 900 Hz, shift [0,0,40] mm):
    band max rel correct 2.084e-01 vs static 4.348e-01 vs reversed 7.713e-01 |
    d_seated -0.711 dB, d_ripple +1.486 dB, d_drop -0.414 dB, flips 2, sign OK
[B] 570524569ede p70 -> p80 @ default (10 mm): correct 5.457e-02 vs static 1.236e-01 vs reversed 2.472e-01, flips 0
[B] 570524569ede p80 -> p90 @ default (10 mm): correct 3.636e-02 vs static 1.209e-01 vs reversed 2.402e-01, flips 0
[C] census: 162 solved cases, 115 designs, 42 standalone responses (73 missing), 127 traces
    BL: 9 independent cabinet results, 25 assembled, 12 package prototype files; internal registry 0
[D] BL 12in pair (12 LR4 points, 16 freqs 500-2500 Hz, cuts-only): band max rel 0.126..0.799, flips 0
    horn: level +2.325 dB vs installed, on-axis phase +10.684 deg, level-matched shape rms 0.239
    woofer: level +1.497 dB vs installed, on-axis phase -36.387 deg, level-matched shape rms 0.728
```

Interpretation, keeping the three errors separate:
- **A** (representation/transform vs identical physics) is exact on unambiguous columns to
  machine precision; the 1.29e-7 residual is on duplicated stored directions where solver noise
  differs between copies. The pose sign is validated on real paired solves: correct shift beats
  reversed by 3.7–6.7× and static-base by 2.1–3.3×.
- **B** (missing installation physics) is large: translating installed channel bases still
  leaves 13–80 % band max complex error and seated/ripple/drop shifts up to ~1.5 dB; in section D
  the isolated cabinet vs installed woofer branch differs by 73 % shape RMS and −36° phase, and
  the quarter-mesh horn substitution adds ~2.3 dB/10.7°/24 % shape. **Independent superposition
  is not a verified installed result and is refused as a pass claim.**
- **C/D** (physical model vs measurement or different mesh lineage) are not tested; no
  measurement or calibrated sensitivity claim.

Why the real 10in_28L preview refuses today: `preview_for_case` on the solved 220/+80 case
returns `REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD` with the horn component available, the
piston magnitude fallback labelled `SCREEN_MAGNITUDE`/no phase, installed replay available, and
`solver_called=False`; 70 ms cold / 15 ms warm per the core tool.

## 5. Operator walkthrough (current honest state)

1. Existing Installed workspace: open a solved speaker (e.g. `40a696512195 · 10in_28L · 220/+80`),
   replay/tune/compare/save installed settings as before — unchanged.
2. Select **Instant preview (isolated fields)** in the Installed panel: the panel fetches
   component inventory, shows the horn component availability (standalone complex response,
   band, source basis/origin policy), then the typed refusal:
   `REFUSED_NO_INDEPENDENT_COMPLEX_CABINET_FIELD` — no independent complex cabinet field for
   this box; verified installed replay remains available; ideal piston fallback is magnitude-only
   and cannot enter a coherent sum. No POST/job/solver is dispatched.
3. Agent/CLI equivalent:
   `.venv\Scripts\python.exe -m hornlab_search.system.cli component-inventory --design 40a696512195`
   `.venv\Scripts\python.exe -m hornlab_search.system.cli assembly-preview --case-dir system_runs/campaign_home_2026-12-11_epw8/cases/40a696512195__10in_28L__spacing220_p80/case`
   both return the same typed inventory/refusal; `preview_for_case`/CLI output is JSON-safe.
4. Promotion: use the existing **New combination → Review solve plan → Run one installed BEM
   solve** flow for a verified installed result; preview never bypasses this.
5. To unblock real coherent previews: prepare one approved cabinet-only complex reference field
   for the current reference box/driver (10PR320 / 10in_28L) using the existing mesh/source
   convention and a bounded crossover-band grid, or accept the existing 12″ BL prototype pair
   as a separate non-current demo. No such solve was launched here.

## 6. Tests run

```
.venv\Scripts\python.exe -m pytest tests/system/test_component_assembly.py \
  tests/system/test_gui_installed_preview.py tests/system/test_gui_installed_preview_lifecycle.py -q
62 passed (56 core + 5 GUI endpoint + 1 Node lifecycle wrapper; node available, no skips)
node tests/gui_installed_preview_lifecycle.mjs   -> hw installed preview lifecycle ok (109 checks)
node tests/gui_hw_lifecycle.mjs                  -> hw GUI lifecycle ok
focused installed/system regression (those 62 + gui_installed 8 + gui_installed_library 10 +
  installed_session 26 + alignment_study 13 + gui_hw_dsp 10 + test_gui_hw_lifecycle 1) -> 130 passed
```

The pre-existing `test_gui_installed_library` first-page query used `limit=50`; the live store
grew past 50 solved 10in_28L rows so the reference rows fell off page 1. The query now requests
the documented max page (`limit=200`); assertions unchanged and no test weakened/skipped.
Browser visual/responsive acceptance and a real new cabinet-only solve remain open;
`runs/gui_installed` currently has reviews only (no dispatches). The GUI initial GET now renders
the typed cabinet refusal in the real `ok:false` + `cabinet.refusal` shape (backend also mirrors a
top-level `refusal` as defense in depth), and keeps horn availability + piston fallback visible.
