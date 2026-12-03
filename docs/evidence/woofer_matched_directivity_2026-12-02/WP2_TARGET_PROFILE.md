# WP2 — Woofer-derived target-profile compiler (lane B)

Date: 2026-12-02 · lane B · HEAD `238f8b9d` · branch `hornfab-all-2026-11-18`
Additive research module: `hornlab_search/explorer/target_profile.py`
Tests: `tests/test_explorer_target_profile.py`
Source pin used in evidence:
`repo_head=238f8b9d`, live generation `20261202T041828Z-9eea76d0b9`.

No production objective, frozen schema, `query.py`, `launchpad.py`, `gui/`, `objective/`, or
solver was edited. No BEM/GPU/mesher/Boundary Lab job was started. Briefs in tests are written
under `tmp_path`; nothing is written to `examples/explorer/`.

---

## 1. What compiles

### 1.1 Versioned profile (`hornlab-woofer-target-v1`)

`compile_target_profile(...)` accepts, per plane:

| input | required | meaning |
|---|---|---|
| `references` | yes | `analytic_piston_reference(...)` (uses `system/piston.py::first_minus6db_angle`) or `level_array_reference(...)` (caller-supplied dB level array) |
| `plateaus_deg` | yes | declared HF plateau **total** width per plane (e.g. H 80, V 50/65/70) |
| `transitions_hz` | yes | `(onset_hz, plateau_start_hz)` per plane (e.g. 1200/1800 H, independent V) |
| `supported_hz` | yes | declared reference support `(lo, hi)` per plane; the scored band is `[onset, support_hi]` |
| `weights` | no | v9 weighted keys only; unknown keys refuse |
| `source_pin` | no | exact provenance (repo HEAD, generation, module, schema) |
| `uncertainties`, `case_fidelity`, `unknowns`, `width_basis` | no | declared metadata; unknown values stay `null`, never imputed |

The emitted dict carries: `schema`, `width_basis`, `band_hz`, per-plane `reference` (kind,
fidelity, array digests/identity), `case_fidelity`, `transition_hz`, `start_width_deg`,
`blend{direction,monotone,interpolation}`, `anchors`, `support_hz`,
`declared_reference_support_hz`, `reference_sample`, `uncertainties`, `unknowns`, plus global
`weights`, `unknowns`, `source_pin` and `brief_contract`.

`constant_profile(plateaus_deg={"h":80,"v":50}, band_hz=(700,8000))` is the 80x50 control.

### 1.2 Brief emission

`profile_to_brief(...)` emits only the top-level keys `config.load_brief` already accepts
(`name, driver, envelope, symmetry, source, target, weights, objective`). The target profile is
carried by the existing `target.coverage_profile` block (`mode: target`,
`interpolation: log_frequency`, `h`/`v` anchors) and existing `target.f0_hz` / `target.f0_v_hz`.
No key is invented.

`write_brief(path, brief)` writes YAML and validates it through
`hornlab_search.config.load_brief` — the real loader → `Target.from_dict` → `parse_profile` path.
`validate_brief_keys(...)` refuses any top-level key outside the loader's allow-list.

### 1.3 What refuses (named, no invented value)

| input | refusal |
|---|---|
| onset below the first valid reference width | `TargetProfileError`: "not a supported width"; first valid frequency reported |
| censored / `nan` / stored `180.0` sentinel | recorded as `censored_low` / `unknown`; **never** emitted as 180 deg |
| `objective.version 11` without `objective.cd` | `MissingBriefKeyError`: names `objective.cd` (no default) |
| independent **earlier** V onset (`f0_v_hz < f0_hz`) | `MissingBriefKeyError`: names `target.f0_v_hz` / `target.f0_hz` (`targets/spec.py:107-110`) |
| `width_basis="main_lobe"` | `MissingBriefKeyError`: v9/v10/v11 price stored `bw_*_deg` (legacy) only |
| unknown brief key (e.g. `preference_profile`) | `MissingBriefKeyError`: names the key and the accepted set |
| unknown target key (e.g. `target.transition_profile`) | loader `ConfigError` wrapped with the key named |
| weights key not in the v9 term set | `MissingBriefKeyError`: names the term |

---

## 2. Test evidence

Scoped run (single file, thread caps set, no `-n auto`):

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv\Scripts\python.exe -B -m pytest tests/test_explorer_target_profile.py -q -p no:cacheprovider
```

Pasted output:

```
............                                                             [100%]
EXIT=0
```

12 tests. They cover: profile parser/provenance, monotone blend vs censored input, level-array
width derivation, corridor-vs-target pull semantics through the real
`objective.scalar_v9._plane_cov_cost`, the 80x50 control loaded through `load_brief` and scored
neutral, v11 `objective.cd` refusal, earlier-V-onset refusal, main-lobe refusal, unknown-key
refusal, parent-lineage/immutable-raw-bytes, size5 admission + documented draft gap, and a static
AST assertion that the module imports no solver/mesher/Boundary Lab code.

`git status --porcelain -- <owned paths>`:

```
?? docs/evidence/woofer_matched_directivity_2026-12-02/
?? hornlab_search/explorer/target_profile.py
?? tests/test_explorer_target_profile.py
EXIT=0
```

(`238f8b9d`, `hornfab-all-2026-11-18`.)

### 2.1 Control: 80x50 constant profile, loader-accepted and neutral

`test_constant_80x50_control_loader_accepted_and_neutral` compiles
`constant_profile(plateaus_deg={"h":80,"v":50}, band_hz=(700,8000))`, writes it to `tmp_path`,
loads it through `load_brief`, asserts both anchors per plane are 80/50 and `mode: target`, then
scores a response exactly equal to the target through
`objective.scalar_v9._plane_cov_cost`. Observed `{"h": 0.0, "v": 0.0}`.

### 2.2 Woofer example (10PR320 piston, H onset 1200, plateau 1800)

Command (exact):

```powershell
.venv\Scripts\python.exe -B -c "
import tempfile,os
from hornlab_search.explorer import target_profile as T
freqs=[600,800,1000,1200,1500,1800,2400,3000,4000]
rh=T.analytic_piston_reference('h',347.0,freqs); rv=T.analytic_piston_reference('v',347.0,freqs)
p=T.compile_target_profile(references={'h':rh,'v':rv},plateaus_deg={'h':80.0,'v':50.0},transitions_hz={'h':(1200.0,1800.0),'v':(1200.0,1800.0)},supported_hz={'h':(600.0,4000.0),'v':(600.0,4000.0)},source_pin={'repo_head':'238f8b9d','snapshot_generation':'20261202T041828Z-9eea76d0b9'})
b=T.profile_to_brief(p,name='woofer_h1200_v1200',driver={'exit_radius_mm':18.0,'exit_angle_deg':2.0},envelope={'max_mouth_w_mm':600.0,'max_mouth_h_mm':480.0,'max_depth_mm':480.0},description='WP2 research brief')
fd,path=tempfile.mkstemp(suffix='.yaml'); os.close(fd)
try:
  out=T.write_brief(path,b)
  print('SCHEMA',p['schema'])
  print('BAND_HZ',p['band_hz'])
  print('H_ANCHORS',p['planes']['h']['anchors'])
  print('V_ANCHORS',p['planes']['v']['anchors'])
  print('BRIEF_TOP_KEYS',sorted(out.keys()))
  print('LOADED_OBJECTIVE_VERSION',out['objective']['version'])
  print('LOADED_PROFILE_MODE',out['target']['coverage_profile']['mode'])
  print('NEUTRAL_SELF_COST',T.neutral_self_cost(p))
finally:
  os.unlink(path)
"
Write-Output "EXIT=$LASTEXITCODE"
```

Pasted output:

```
SCHEMA hornlab-woofer-target-v1
BAND_HZ [1200.0, 4000.0]
H_ANCHORS [{'hz': 1200.0, 'preferred_deg': 146.4256143374649}, {'hz': 1800.0, 'preferred_deg': 80.0}]
V_ANCHORS [{'hz': 1200.0, 'preferred_deg': 146.4256143374649}, {'hz': 1800.0, 'preferred_deg': 50.0}]
BRIEF_TOP_KEYS ['description', 'driver', 'envelope', 'name', 'objective', 'path', 'source', 'symmetry', 'target', 'weights']
LOADED_OBJECTIVE_VERSION 9
LOADED_PROFILE_MODE target
NEUTRAL_SELF_COST {'h': 0.0, 'v': 0.0}
EXIT=0
```

`path` is added by the loader; the emitted brief itself has only accepted keys. The brief is
deliberately v9 here: it needs no CD matrix and no size5 campaign envelope. A v11 emission is
supported only when the caller supplies the validated `objective.cd` block.

### 2.3 Refusal bytes

```
V11_WITHOUT_CD REFUSED MissingBriefKeyError objective v11 requires objective.cd (no default; see docs/research/cd_metrics_2026-11-20/V11_CD_MATRIX.md). ...
V_ONSET_EARLIER_THAN_H REFUSED MissingBriefKeyError independent vertical onset 1200 Hz < horizontal onset 1500 Hz is not expressible: target.f0_v_hz must be >= target.f0_hz (hornlab_search/targets/spec.py:107-110). ...
CENSORED_ONSET REFUSED TargetProfileError plane h: the reference width at the declared onset 200 Hz is outside_reference_support, not a supported width (first valid reference frequency is 1200 Hz). ...
UNKNOWN_BRIEF_KEY REFUSED MissingBriefKeyError unknown brief key(s) ['preference_profile']; the existing loader accepts [...] Do not add a key: request a versioned contract review ...
```

Exit code: `0`.

---

## 3. Size5 admission and the documented wiring gap

Compiled v11 brief + real size policy:

```
SIZE5_ADMISSION {'version': 1, 'axes': ['width', 'height', 'depth'], 'mode': 'exploration', 'product_limits_mm': (600.0, 480.0, 480.0), 'candidate_limits_mm': (780.0, 624.0, 624.0), 'mesh_limits_mm': (780.0, 624.0, 624.0), 'sanity_max_mm': 1200.0, 'max_utilization': 1.3, 'product_tolerance_mm': 0.5, 'policy_id': 'envelope-v1-5c6b45143f5ff1b3'}
BUILD_DRAFT_PARAMS ['apply_size_policy', 'bounds', 'budget', 'goal', 'key', 'policy', 'range_frac', 'root', 'sigma0', 'snap']
HAS_PROFILE_PARAM False
```

`campaign_size_policy.require_new_campaign` accepts the compiled v11 brief with the owner size5
envelope (`enforce:false`, `max_utilization:1.30`, `sanity_max_mm:1200`,
`soft_penalty:{weight:1,tolerance:0.05}`) and refuses the same brief with the size block removed.

**But `launchpad.build_draft` has no parameter that can carry a compiled brief/profile.** The
existing draft path:
`launchpad.py:137-139` loads the source horn's `config.yaml`; `launchpad.py:225-230` uses that
config's **embedded parent brief** and names the saved brief file; `launchpad.py:287-297` loads
that same brief back. It never accepts or writes a preference-derived target. The server road to
that function is `gui/server.py:861-870`, whose allow-list at `gui/server.py:867` is exactly
`range_frac, sigma0, budget, bounds, apply_size_policy, goal, policy` — no `brief`, no
`target_profile`, no `preference`.

So the complete non-launching GUI journey **cannot** be completed with this lane's output:
the match-to-woofer profile can be compiled and validated, but the launchpad draft will still
carry the parent horn's historical brief. This is the adjudication's S03 / P1.6 gap, now with the
exact call sites.

### 3.1 Exact wiring change another owner must make

1. `hornlab_search/explorer/launchpad.py::build_draft` (line 122) — add a keyword
   `brief_override: dict | None = None` (and optionally `profile_sha256: str | None`). After
   `raw = copy.deepcopy(src)` and before the checks, if `brief_override` is supplied:
   * `validate_brief_keys(brief_override)` and `load_brief` it through a temp path;
   * `raw["brief"] = brief_override`, `raw["brief_file"] = f"{raw['name']}.brief.yaml"`;
   * compute `brief_sha256` and record it in `_result` and in the lineage sidecar
     (`save_draft`, `launchpad.py:360-377`), alongside the existing `parent_key`,
     `design_hash`, `generation` and `yaml_sha256`.
   * return a per-criterion `mapping` row (`exact|approximate|unsupported`) as P1.6 requires;
     any `unsupported` must refuse the draft and write no file.
2. `hornlab_search/gui/server.py:867` — add `brief_override` (and `profile_sha256`) to the
   allow-list so the request body can carry the compiled brief. Do not relax any other field.
3. `gui/static/explorer.js` — pass the compiled brief from the match-to-woofer view; display the
   width basis, cohort and mapping status. This is a GUI lane edit, not this lane's.
4. Do **not** silently replace the parent brief in "Refine this horn"; a preference-derived
   target is a distinct mode with its own brief sha and lineage note.

Until that lands, the safe use of this module is a CPU research artifact + validated brief on
disk (not under `examples/explorer/`), never a launched search.

---

## 4. Contract gaps (file:line)

| # | gap | file:line | consequence |
|---|---|---|---|
| G1 | draft/server accept no brief or preference; launchpad copies the parent brief | `gui/server.py:867`, `launchpad.py:225-230`, `launchpad.py:287-297` | the compiled woofer target cannot reach a saved draft; GUI journey blocks |
| G2 | `target.f0_v_hz` must be `>= target.f0_hz` | `hornlab_search/targets/spec.py:107-110` | an independent **earlier** vertical onset is not expressible; compiler refuses |
| G3 | v11 prices stored `metrics.bw_*_deg` (legacy) only; `main_lobe` has no registered term | `metrics/polar.py:69-121`, `explorer/query.py:350`, `objective/scalar_v9.py:413` | a `main_lobe` reference must not be translated; compiler refuses |
| G4 | v11 requires a full `objective.cd` block with no default | `objective/scalar_v11.py:189-198, 255-257` | a v11 brief cannot be emitted without caller-supplied CD; compiler refuses and names it |
| G5 | loading onset has no registered objective term | `objective/scalar_v9.py:63-64`, `metrics/loading.py` | a transition described by loading onset cannot be a target; not emitted |

G2–G5 are refusals by design, not defects to patch in this lane. G1 is the one blocking the
product journey and needs the wiring above.

---

## 5. Boundary of the claim

* `system/piston.py` is an **ideal rigid piston in an infinite baffle**; its widths are a
  screening benchmark, not a driver measurement. The profile records this in
  `model_form_uncertainty` and `case_fidelity` and does not promote it to an installed result.
* No array from two distances/sources is merged. `distance_m` / `source_motion` are provenance
  only; the compiler does not compare across cohorts.
* No production objective, score identity, stored run, brief, snapshot or GUI file was modified.
* The 80x50 control is neutral only against a response equal to itself; that is the intended
  control, not evidence that 80x50 is optimal.

---

## 6. Parent reconciliation (2026-12-02, after lane B handback)

Two additions from the integration check, neither of which invalidates the compiler but both of
which constrain how it may be used:

1. **A standalone emitted brief is not score-identical to the parent brief.** Compiling a profile and
   calling `profile_to_brief` with the parent's driver/envelope/weights/CD produces a brief that
   loads (objective v11 accepted), but a field-by-field diff against
   `examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml` shows the child
   drops `target.freq_weights`, `target.loaded_hi_hz`, and `objective.cov_below_f0`,
   `cov_narrow_ratio`, `cov_v_weight`, `flat_band`, `lfp_crossover_ratio`, `lfp_re_z`,
   `loaded_re_z` (they fall back to scorer defaults), and applies the size5 envelope overlay.
   A different objective block is a different score identity, so a child brief must **not** be
   ranked against the parent horn. Required before any use: a `patch_brief(parent, profile)` that
   clones the parent and replaces only the coverage profile/onset fields, then asserts the
   `objective` block is unchanged (or lists every changed field explicitly). Reproduce with
   `wp2_brief_diff.py` (exit 0); it prints the exact diff quoted here.
2. **The first `-6 dB` width is a hard floor for a width-based target.** With the analytic piston,
   `compile_target_profile` correctly refuses a 900 Hz onset for 10PR320: the reference width there
   is `censored_low` (first valid 1149 Hz). 12PR300's first valid width is 927 Hz. Therefore the
   lowest defensible width-based onset is ~1200 Hz for both drivers; a 900 Hz "match" must use a
   level-based (`E_level`) comparison or a declared inequality, not a beamwidth corridor. This is a
   physical constraint, not a compiler defect.

---

## 7. Score-identity patch and the declared alternatives (parent completion pass)

`patch_brief(parent, profile)` + `brief_diff(parent, patched)` close the identity gap inside the
module:

* the parent is deep-copied, the loader-injected `path` is dropped, and **only**
  `target.coverage_profile`, `target.f0_hz`/`f0_v_hz` and the legacy scalar
  `coverage_h_deg`/`coverage_v_deg` change;
* `brief_diff` re-reads both mappings and raises if any score-bearing top-level key, any `target`
  key outside that set, or any envelope key outside the owner size5 block changes;
* v11+ gets the size5 envelope; v9/v10 keep the parent envelope unchanged;
* `f0` may be declared below the first anchor (the scorer's effective onset stays
  `max(first anchor, f0)`), and an `f0` above the first anchor is refused by the scorer's own
  `parse_profile`;
* corridor anchors are refused — a woofer-derived match is a *target* (it pulls), not a corridor.

`wp2_alternatives.py` compiles the pre-declared matrix: onsets 1200/1500/1800 Hz with a plateau
600 Hz later, H 80°, V 50/65/70°, both drivers, against the parent v11 brief. **18/18 accepted**;
every patched brief loads through `config.load_brief`, `objective` and `weights` are unchanged,
`grid` is unchanged, and size5 is applied. Result record: `wp2_alternatives.json`.

That leaves exactly one WP2 gap, and it is another lane's file: `launchpad.build_draft` and
`gui/server.py:867` cannot carry a patched brief, so the saved-draft journey still requires the
owner-approved additive wiring described in §6.1.


