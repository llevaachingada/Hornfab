# Senior adjudication — woofer-matched directivity, 2026-12-02

Baseline HEAD `238f8b9d`, branch `hornfab-all-2026-11-18`. CPU only: no GPU solve, no BEM, no
mesher, no Boundary Lab staging or solve, no campaign, no production objective/scoring change, no
git mutation. Boundary Lab probe: pinned checkout `C:/Users/hunte/Github/boundary-lab` at
`15f9a89245a9adfec8c2f0006c164953ce381e58`, clean, `BL_CAPABILITY_OK` (9 files hashed).

## 1. Verdict

| item | verdict |
|---|---|
| **WP0 data integrity** | **PASS.** Inputs are reproducible from the pinned generation, cohorts are separable, the legacy parity anchor is exact, and the current-code replay of the three stored v2 crossover studies is **byte-identical** (`wp0_replay.json`: 0 leaf diffs, 0 point mismatches, `byte_identical: true`). One documented five-case replay differs only in a cross-case aggregate mean because one extra case joins the set, and one case is explicitly refused for band support (`CROSSOVER_BAND_INSUFFICIENT`, 3 samples). Open: the published generation's curve arrays are not digest-verified (pre-dates the fix; an active lane is landing it). |
| **WP1 research overlay** | **ACCEPTED as research code.** 17 scoped tests, analytic oracles reproduce the handoff table, `E_level` is bit-identical to `sqrt(legacy e_shape_db2)` on real data. |
| **WP1 incremental value of `E_slope`** | **NOT ESTABLISHED (indeterminate).** No production objective, no hard cutoff, no brief term. Keep as a named diagnostic. |
| **WP2 target-profile compiler** | **ACCEPTED; the module is complete, the product journey is BLOCKED.** It compiles, refuses censored onsets/unknown keys/`main_lobe`/earlier V onset, `patch_brief` keeps the parent objective/weights/grid byte-identical (18/18 alternatives load), and the size5 envelope is applied to v11+. Only the launchpad/server wiring is missing (another lane's files, owner approval). |
| **WP3 experimental plan** | **PRE-REGISTERED, NOT AUTHORIZED.** The smallest discriminating experiment is **one** new cabinet-only solve for a 10PR320 proxy in the existing 420×620×420 box, on the stored grid of the existing installed case `6db07e17`, compared against that case's voltage field. It is blocked only by owner GO and BL `validate`; the driver remains a declared proxy (BL defaults, Sd-equivalent 210.2 mm). |
| **WP4 (objective/optimisation)** | **DO NOT START.** The pre-condition (demonstrated predictive utility) is not met. |

## 2. What is now established, with evidence

### 2.1 The archive cannot carry the plan's assumed ranking (parent census)

Pinned generation `20261202T041828Z-9eea76d0b9`: 65,405 occurrences, 56,767 with stored curves, 22
distinct frequency grids. At the legacy ±1/3-octave band (`DEFAULT_OVERLAP_HALF_OCTAVES = 1/3`,
`DEFAULT_MIN_BAND_FREQS = 3`) only **400–717** occurrences are eligible at 800/900/1000/1100 Hz —
**325 unique horns** after design-hash dedup (129 at 10 m, 196 at 2 m), which is the real population
of the production screen at 900 Hz. At
±1/2 octave, 55,000+ have ≥3 samples but only **270–324** have ≥5. The dominant grids' largest
stored log-gaps are **0.314–0.364 octave**, so a fixed 0.25-octave max-gap rule is unsatisfiable —
confirming adjudication N5's diagnosis on measured data, not inference.

A worked real case: `runs/20261013T053716Z-screen-d627d9/designs/8443a5763be5` is **refused** by the
legacy screen at every `fc` (2 samples where 3 are required); at ±1/2 octave, `fc=900` and
`fc=1000` return the **identical** E² because they select the same three stored samples. A coarse
grid cannot distinguish one candidate crossover from the next. The WP3 horn itself
(`fe4c45e1dbcc`) has only **2** samples in the ±1/3 band at 900 Hz (827.8, 1065.0) and **3** at
±1/2 — the production screen refuses it at 900 Hz, and WP1's slope cohort (≥5) excludes it. Any
claim of "archive-wide woofer matching" from stored widths is therefore unsupportable.

### 2.2 Identity and folds (lane B, spot-checked by parent)

`content_identity` covers `key, metrics_sha256, dims_mm, physical_id, method, features` only. On the
sampled fold pair the two `response.npz` files are byte-identical (`861331ad…`) and `p_h`,
`p_balloon`, `z_throat`, `freqs` have `maxabsdiff = 0.0`; fold links carry no features (N3), so a
folded row loses its cohort key. The live snapshot records `curves_sha256: None` and
`build_logic: None`, i.e. it was built before the identity binding; `Snapshot.__init__` verifies the
digest only if present. **Reconciliation:** while this session ran, another lane's uncommitted work
added `build.py:446-467` (bind `curves_sha256` into identity) and `query.py:130-141` (verify on
load, refuse on mismatch). Do not duplicate that work; do not treat the current generation as
identity-covered until it is rebuilt and the verification path is exercised.

### 2.3 `E_slope` carries different information but not demonstrated predictive value

Overlay: `hornlab_search/system/angular_match.py` (additive, not imported by production). `E_level`
on real H/V cuts is exactly `sqrt(legacy e_shape_db2)` in every accepted row checked (4 `fc`, both
planes, ±1/2 and ±1/3 octave); both refuse together when support is absent. Analytic oracles:
10PR320 D30/D45/D60 = −0.828/−1.684/−2.571 dB, first −6 dB 1148.86 Hz, 80° width 1787.31 Hz;
12PR300 −1.283/−2.637/−4.073 dB, 926.98 Hz, 1442.12 Hz; two-source nulls 49.66/39.43/32.99° at
250/300/350 mm. All match the handoff within its stated tolerance.

Study (protocol fixed before the run; 325 unique horns at ±1/3, **123** at ±1/2 after dedup):

* The weight rule is not a lever: ρ(`E_level` uniform, interval/log-weighted) median **0.998**
  (min 0.955). Do not justify a weighted objective by archive rank movement.
* `E_slope` is **not** redundant: ρ(`E_level`, `E_slope`) median 0.65 (level cohort 0.54), top-10
  overlap median 0.30. The protocol's "no incremental value" condition is not met.
* But it is **not shown to add valid discrimination**: on H the sign of ρ flips across `fc`
  (e.g. 0.42, −0.23, 0.07, 0.63); under each case's own across-`fc` slope spread (the self-calibrating
  noise model) median significance is only 1.03–5.10σ, and for 12PR300 V ±60 only **5 of 927**
  reversal pairs reach 2σ.
* Verdict per the pre-declared rule: **indeterminate**. A negative is not claimed either — the metric
  is measuring a real, different property; the archive cannot price it.

### 2.4 A width-based woofer target cannot start at 900 Hz

An independent compile check forced this out: the analytic piston's first `-6 dB` width is
**1148.86 Hz** for 10PR320 and **926.98 Hz** for 12PR300. At 900 Hz the reference width is
`censored_low`, and the compiler correctly refuses (`TargetProfileError`, "an inequality, not a
number"). Therefore the handoff's 1200/1500/1800 Hz onset set is right and 900 Hz is not available
to a beamwidth corridor. A 900 Hz "match" must be a level-based (`E_level`) comparison or a declared
inequality.

### 2.5 A standalone compiled brief is not score-identical to its parent

`wp2_brief_diff.py` (exit 0): the emitted v11 brief loads, but versus
`room_landscape_80x50_700_hf1440_v11cd.yaml` it drops `target.freq_weights`,
`target.loaded_hi_hz`, and `objective.cov_below_f0`, `cov_narrow_ratio`, `cov_v_weight`,
`flat_band`, `lfp_crossover_ratio`, `lfp_re_z`, `loaded_re_z`, and applies the size5 envelope.
A different objective block is a different score identity. **No such brief may be ranked against
the parent horn** until a `patch_brief(parent, profile)` clones the parent and changes only the
coverage profile/onset, with the objective block proven unchanged.

### 2.6 Active-lane reconciliation

The dirty set grew from 47 to 72 paths during this session. New work appeared in
`hornlab_search/explorer/{build,query}.py`, `tests/test_explorer.py`, `objective/replay.py`,
`tools/analysis/v11_evidence_ledger.py`, `gui/study_jobs.py`, `.opencode/oh-my-opencode-slim.json`
and several `tests/test_*.py` files. None of it was edited, reverted or staged by this task. It
means: (a) the Explorer curve-digest fix is being landed by its owner, so do not duplicate it;
(b) the scoped test evidence in `README.md` is a point-in-time result, not a claim about those
lanes' final state; (c) a final integration run belongs to the parent checkpoint after those lanes
settle, not to this task.

## 3. Structural facts that constrain every future experiment

1. **The screen cannot see a cabinet.** `system/woofer_seed.py:1379-1382` screens each driver once
   from fingerprints + analytic piston, before any box or pose. Every box/pose shares the same
   mismatch. WP3 Question A tests this omission directly; no amount of CPU re-ranking can.
2. **The piston is a baseline.** D30/D45/D60 above; it ignores surround, cone, cabinet edge, port
   and the horn. A perfect match to it is not an installed result.
3. **Mesh convergence is frequency-specific.** Only 1000 Hz is converged in the recorded C4 ladder
   (0.085 dB); 1100/1400/1600 Hz spread 1.17/9.04/14.69 dB. No claim above 1000 Hz without its own
   L0/L1 control.
4. **BL requires five transducer-geometry fields** (`parameters.py:13-27`); the Faital YAMLs
   declare only cutout/frame/depth. `motor_map.py:355-370` refuses cone depth, surround, cap and
   driver Y, and derives `driver_diameter_m` from `Sd` — an Sd-equivalent proxy, not the moving
   diameter including surround. Lane A's census shows the existing solved cases go further: **every**
   one of the 32 solved cases uses BL default transducer geometry (cone depth 0.04 m, surround
   0.012 m, cap 0.05 m) even where the motor is the real 12PR300. Any "reuse" of them is a proxy
   comparison, never a driver-accurate one.
5. **Existing installed cases already show a real vertical null.** In `98b4310e` the raw null
   detector FAILs with a **10.90 dB** dip at `v-30` and 1000 Hz (`v+30` 1.14, `h±30` 1.00); in
   `7dee2536` a **10.50 dB** dip at `v+30` and 1201.1 Hz. These are the kind of installed
   vertical-lobe events the equal-point-source oracle predicts (first null 36.2°/32.5° at
   1000/1100 Hz for a 290.5 mm separation). They are not proof of the model, but they make Question C
   empirically live rather than hypothetical.
6. **An exact installed 10PR320-proxy case exists, and no 10PR320 solve exists anywhere.** The 47
   case dirs (32 solved, 15 staged-only) contain `6db07e17`: 420×620×420, Sd-equivalent 210.2 mm
   radiator, both excitations, 7 complete frequencies in 700–1400 Hz, 37-point polars. Every one of
   the 29 solved assemblies imports the same horn `9e02db06ecc3`. That is why the base experiment is
   **one** cabinet-only solve, not two: the installed half is already bought.

## 4. Blockers, exact

| id | blocker | exact location | unblocks |
|---|---|---|---|
| **B1** | Driver moving profile absent | `examples/systems/driver_geometry/faitalpro_10pr320.yaml` / `_12pr300.yaml`; `system/boundarylab/motor_map.py:355-370`; BL `geometry_providers/vented_enclosure/enclosure/parameters.py:13-19` | owner calipers or maker CAD for cone depth, surround, cap, moving diameter |
| **B2** | No product-proportion cabinet | `system/bass_reference.py:192-261` never reads `external_*_mm_range`; `bassbox.box_dimensions_mm` gives a driver-size square footprint + depth from gross volume | a generator decision by the system owner; the 500×300 intent cannot be expressed |
| **B3** | Feasibility flags partly stubs | `bass_reference.py:180-189` (`neck_fits`, `driver_rear_depth_fits` literals) | rely on BL `validate` at staging, not on `fits` |
| **B3b** | Port flare not resolved | `bass_reference.py:255` carries the range floor; docstring says ignored at this tier | declare NFR explicitly in the case identity |
| **B4** | In-repo BL solve is inert | `system/boundarylab/run.py::solve_project` raises `BlockedByGate` | Stage 4 only via BL CLI under owner GO + GPU lock |
| **B5** | Draft cannot carry a compiled brief | `explorer/launchpad.py:122` (no brief/profile arg), `:225-230`, `:287-297`; `gui/server.py:867` allow-list | owner-approved additive `brief_override` + lineage `brief_sha256` |
| **B6** | Live snapshot curves not digest-verified | `runs/explorer/...curves_sha256: None`; loader verifies only if present | the active Explorer lane's rebuild + the now-present verification path |

## 5. Recommended next steps (in order)

1. **Do not fund WP4.** No production objective, no size5 objective work, no BO/CMA around
   `E_slope`. The evidence does not support it and the handoff forbids it before this gate.
2. **Owner decision D1 — driver geometry.** Obtain the moving profile for 10PR320 and 12PR300
   (calipers or maker CAD): moving diameter incl. surround, cone depth, surround width, dust-cap
   diameter, mounting depth behind baffle. Without it every installed claim is a declared proxy.
   This is the cheapest unblock and it gates WP3 requests 1–3.
3. **Owner decision D2 — cabinet proportions.** Either accept the resolved deep boxes as the
   controlled cabinet-effect cases, or commission the generator change that makes external W/H a
   search variable. Do not hand-author dimensions that the generator cannot reproduce.
4. **WP3 GO decision.** First spend **zero** new requests: replay the existing installed case
   `6db07e17` (10PR320 Sd-proxy, 420×620×420, horn `9e02db06ecc3`, 7 frequencies in 700–1400 Hz,
   both excitations) through the legacy and WP1 metrics as the baseline. Then authorize **one**
   request: cabinet-only 10PR320 proxy in the same box on the identical grid/observations, compared
   against `6db07e17`'s voltage field (`Δ_horn` and `Δ_screen`, 1.0 dB / 3× convergence effect size,
   decision frequency **1000 Hz** — the only converged anchor).
   Horn A (`fe4c45e1dbcc`) is step 2 and needs a new GO; it has never been staged in a box. Do **not**
   require the product-proportion cabinet for the base experiment — the 420×620×420 box already
   compiles and solves.
5. **WP2 wiring (owner-approved, additive).** `patch_brief`/`brief_diff` are landed and tested (the
   parent objective block is proven unchanged; 18/18 declared alternatives load through the real
   loader). What remains is the seam: `brief_override` in `explorer/launchpad.py`,
   `gui/server.py:867`, and lineage `brief_sha256`; then one complete non-launching journey from an
   exact archived horn to a saved draft. Those are another lane's files and need approval.
6. **Explorer integrity.** Let the active lane finish the curves-digest binding/verification, then
   rebuild the generation and re-run the 183 scoped Explorer tests before any ranking is quoted as
   identity-covered.
7. **Record the archive-support fact in the system lane.** The legacy ±1/3-octave screen is a
   **325-unique-horn** screen at 900 Hz (400–717 occurrences). That is not a bug to patch in this
   task, but the production screen should not be described as an archive ranker.

## 6. What would change this adjudication

* A dense installed **pair** where the horn order under `E_slope` matches the installed raw
  outcome on both pairings, with the difference exceeding that case's own across-band sigma.
* Evidence that cabinet/port radiation moves `E_level` by more than 1 dB at 1000 Hz — which would
  invalidate the level screen for installed use even though it is cheap.
* A converged mesh/frequency control at 1100 Hz that shows the 900–1100 Hz null structure is real.

## 7. What was not done

No solve, staging, mesh or BL job; no active campaign interrupted; no queue file edited; no
objective, contract, scoring or historical artifact modified; no git mutation; no new worktree.
No claim is made that `E_slope` is useless, only that its predictive value is not established on the
available evidence.

## 8. Lane status at handback

| lane | files | status |
|---|---|---|
| B (Explorer identity + target profile) | `WP0_EXPLORER_IDENTITY.md`, `WP2_TARGET_PROFILE.md`, `explorer/target_profile.py`, `tests/test_explorer_target_profile.py` | delivered; 12 tests pass; parent reconciliation appended (§2.4, §2.5) |
| C (metric oracle) | `WP1_METRIC_EVIDENCE.md`, `wp1_oracle.json`, `system/angular_match.py`, `tests/system/test_angular_match.py` | delivered; 17 tests pass; parent re-verified parity and oracles |
| A (system/BL inventory + replay) | `WP0_INVENTORY.md`, `wp0_inventory.json`, `WP0_REPLAY.md`, `wp0_replay.json` | delivered and reconciled: byte-identical replay on the three stored v2 cases; 15 verified assets; `fe4c45e1dbcc` confirmed (v04 waist, FAV-010, 4 distinct contents); FAV-007 = `ce14b43d58c8` (narrower than v04); best horn-B candidate `6d4802e7ac73`; 47 cases (32 solved / 15 staged-only, all demo transducer geometry, no 10PR320 solve anywhere); driver refusals and BL probe independently match §2.3/§4 |
| parent | census, study protocol/result, WP3 pre-registration, this adjudication, README, scoped run | complete |

## 9. Reconciliation matrix (where each governing document lands)

| governing source | what this task took from it | where it lands |
|---|---|---|
| `HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md` | WP0–WP3 scope, the CPU-first gate, the four no-duplication rules, the request ladder | WP0–WP3 artifacts; no request authorized |
| `universal_scoring_2026-12-02/06_ORCHESTRATOR_ADJUDICATION.md` | N1/N2 cohort separation (2 m ≠ 10 m, no canonical-J gate), N3 folds lack features, N5 derived gap bound, N7 `width_basis` is identity, N9 band-coverage refusal, N11 curves digest | §2.1, §2.2, §2.4; study cohort grouping; no cross-cohort rank |
| `HORN_EXPLORER_PIPELINE_PLAN_2026-12-02.md` (P2/P3) | `build_draft`/`save_draft` are the only draft seam; brief identity is shown, never silently replaced | B5; §2.5 |
| `HORN_WOOFER_SYSTEM_ARCHITECTURE_IMPLEMENTATION_2026-12-01.md` | contracts/state machine, calibration scenarios, "no parallel schema/solver/optimizer", parent owns git | no contract/schema/solver change; additive modules only |
| `HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md` | 1000 Hz convergence 0.085 dB; 1100+ non-converged; 2 m reference 9.33° below horn axis | WP3 §6 effect size and observation geometry |
| pinned Boundary Lab `15f9a892` | 5 transducer fields required, port NFR explicit, solve adapter inert | B1, B3b, B4 |
| `AGENTS.md` | one working tree, 3 writer cap, scoped tests with thread caps, no objective change without owner, size5 for new v11+ | lane split (3), scoped junit runs, no objective edit |
