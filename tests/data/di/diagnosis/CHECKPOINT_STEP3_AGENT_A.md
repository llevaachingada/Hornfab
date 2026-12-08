# Agent A — step-3 checkpoint (diagnose.py + mechanisms.py static table + tests)

Date: 2026-12-03. Status: step 3 complete; **step 4 not started** (blocked on the parent's reply,
per the brief). Full report for the parent integrator; the compact notification was sent by
task_report.

## Files changed (Agent A ownership only; verified with `git status --porcelain`)

1. `hornlab_search/design_intelligence/diagnose.py` (replaced stub): full `di-rules-v1` rules
   R-SUPPORT, R-COV, R-LOBE, R-BASIS, R-DI, R-LOAD, R-RIPPLE, R-SIZE; caveat table; report-status
   vocabulary; per-bin corridor states with the exact `_corridor_rows` censoring semantics (ADR
   11.1.4); episodes; signed corridor deviations; per-rule(-plane) check entries; summary counts;
   byte-deterministic output through `contracts.canon`.
2. `hornlab_search/design_intelligence/mechanisms.py` (replaced stub): the 13-row rulebook
   mechanism table verbatim as data + symptom/position/band matching + hypothesis builder.
   Candidate evidence links are recorded in the table but **not attached**: `evidence` arrays are
   empty, `applicability` is `unknown` ("no verified evidence item yet"); claim verification is
   step 4. `MECH_UNKNOWN` always attached by `diagnose`; `MECH_NUMERICAL_DISCRETIZATION` for
   screen-tier HF findings (HF = overlaps the top third of the goal band in octaves, rulebook
   section 6's own definition); `MECH_SOURCE_MODAL_LIMIT` when a finding band reaches
   >= 0.9 x f_c (D-08 radius).
3. `tests/test_di_diagnose.py` (new, 39 tests).

No other file was touched. The other modified files under `hornlab_search/design_intelligence/`
in git status belong to the parent and Agent B lanes working in parallel.

## Test commands and real terminal output

Environment: `OMP/OPENBLAS/MKL/NUMEXPR/VECLIB_NUM_THREADS=1`; interpreter `.venv\Scripts\python.exe`.
pytest's `-q` summary line does not print in this environment (HANDOFF_01 deviation 6), so counts
come from junitxml.

```
.venv\Scripts\python.exe -m pytest tests/test_di_diagnose.py tests/test_di_contracts.py tests/test_di_service_api.py -q -p no:cacheprovider --junitxml=di_step3_final.xml
  -> ................................................ [100%]
  JUNIT: {'tests': '87', 'failures': '0', 'errors': '0', 'skipped': '0', 'time': '1.630'}
```

Isolated / regression runs (same env, same junitxml method):

| Run | JUNIT counts |
|---|---|
| `tests/test_di_diagnose.py` alone | tests 39, failures 0, errors 0, skipped 0, time 0.911 s |
| `tests/test_explorer.py` + `test_di_contracts.py` | 129 / 0 / 0 / 0 (= DI0 G0 baseline 94+35) |
| `tests/test_di_lineage.py` + `test_di_operators.py` (Agent B, no conflict) | 28 / 0 / 0 / 0 |
| `tests/test_di_contracts.py` alone (incl. `test_di_imports_no_solver` with my modules imported) | 35 / 0 / 0 / 0 |
| `tests/test_di_service_api.py` (parent) | 13 / 0 / 0 / 0 |

No test was skipped, xfailed or widened. Measured-decimal prints from the analytic tests:
`[measured] deficit=0.6238324625 coverage=1.000000`, `[measured] gapped deficit=0.2079441542
coverage=0.333333`.

## Gold-fixture status table (02 section 8, diagnosis rows)

Fixtures are synthetic real-pipeline archives (real `response.npz` -> `analyze_response` features
-> `B.build` snapshot), mirroring `tests/test_explorer.py::repo`; the parent's
`tests/di_fixtures.py` landed mid-flight (see "Integration notes").

| # | Fixture | Expected | Result |
|---|---|---|---|
| 1 | CD horn, V narrow in two adjacent bins | one `COV_V_NARROW` observed, band_top | PASS (n_bins 2, worst dev -9.95 deg) |
| 2 | same, one bin only | incomplete with isolated_bins | PASS (`missing=["isolated_bins"]`) |
| 3 | censored lower bound inside corridor | indeterminate bins; no observed | PASS (`COV_V_INDETERMINATE`, all bins indeterminate+censored) |
| 4 | censored lower bound above corridor max | `COV_*_WIDE` observed | PASS (censored fail_wide, whole_band) |
| 5 | non-CD goal (no V target) | V not_applicable; never "healthy" | PASS (`COV_V_NOT_APPLICABLE`; json blob word check) |
| 6 | sparse grid 0.6-oct gap, policy 0.5 | coverage unsupported, numbers | PASS (`COV_{H,V}_UNSUPPORTED`, max_internal_gap 0.6 recorded) |
| 7 | goal 2 m, horn 10 m | loading refused across conv; coverage allowed | PASS (R-LOAD/R-RIPPLE skipped `conv_key_mismatch`; coverage evaluated; `FINITE_RADIUS`) |
| 8 | legacy-only row | LEGACY_WIDTH_ONLY caveat, legacy basis | PASS |
| 9 | no `re_z` | R-LOAD skipped `no_re_z` | PASS |
| 10 | `outside_peak = -6.0` exactly | no lobe finding (declared tie) | PASS (`LOBE_DETACHED_H` not_observed) |
| 11 | `outside_peak = -4.0` in band | `LOBE_DETACHED_*` observed | PASS (worst_peak -4.0) |
| 12 | DI cuts estimate | DI incomplete, caveat present | PASS (`DI_CUTS_ESTIMATE` caveat; findings incomplete) |
| 13 | goal unresolved | report insufficient_evidence | PASS |
| 14 | folded mirror key | resolves to representative, FOLDED_MIRROR caveat | PASS |

Additional coverage beyond the gold table: the parent's exact `refs._unresolved` goal shape
(band `[None, None]`, mode `none` planes) -> `insufficient_evidence`; the parent's v1-v8
target-mode plane shape (anchors with min/max `None`, derivation `unknown`) ->
`COV_*_NO_TOLERANCE` incomplete (`no_coverage_tolerance_in_goal`), never a violation;
`NO_RESPONSE` caveat; `REZ_RIPPLE` typed; `SIZE_OVER_ENVELOPE` observed trade-off that does NOT
make the report `findings_present`; `LOAD_ONSET_LATE` only for an explicit goal with
`load_onset_max` (historical never emits it); onset `[F,F,F,T]` -> `not_reached` agreeing with a
direct `sustained_onset_bounded` call; recorded onset max gap = 1.5 x median delta-log2 f;
source-radius precedence; options validation (`unknown_field`, `bad_value`); unknown key ->
`DIError("unknown_key")`; byte-identical `canon` on identical inputs; no "healthy"/"good"/"passes"
in any output; every rule appends a check entry (ran or skipped with a reason).

## Equality checks required by the brief

- **Corridor.** The typed per-bin states reproduce the corridor oracle. Important: `corridor_eval`
  cannot carry censor flags (no CH/CV parameters), so the oracle is `Q._corridor_rows` directly —
  the exact code path `run_query` uses — called per plane with a one-plane `q`. `frac`,
  `mean_dev`, `worst_dev`, `n_indeterminate` all agree within 1e-12/1e-9 on four fixtures
  (all-indeterminate, all-censored-wide, all-pass, legacy); `corridor_eval` is additionally
  asserted equal for the legacy (uncensored) case.
- **DI roughness.** Calls `objective/scalar_v9._di_roughness` directly through a
  `SimpleNamespace(di_db=...)` shim over the stored array (D-03: no new formula). Linear archived
  DI -> 0.0 within 1e-9 float-fit noise; jagged array -> equals the hand-computed population std
  of residuals (rel 1e-9) AND equals a direct `_di_roughness` call on the same stored array
  (D-03 equality test). Fewer than 3 finite in-band bins -> incomplete
  (`fewer_than_3_stored_di_bins`); 0.0 is never emitted as a measured roughness. The full-sphere
  DI is reported separately as `measure.di_fullsphere` labelled "Explorer DI (area-weighted)",
  never substituted.
- **Loading deficit.** Reported measures equal a direct `integrated_deficit` call. Analytic
  constants asserted exactly: `0.3*ln(8)` (coverage 1.0) and `0.3*ln(2)` (coverage ln2/ln8).

**Measured-vs-quoted discrepancy:** the brief and adjudication §8 quote "deficit 0.6236" but the
measured analytic value is `0.3*ln(8) = 0.6238324625...` (rounds to 0.6238). The second quoted
value (0.2079 / 0.3333) matches exactly. Likely a digit transposition in the adjudication text;
recorded here, no tolerance was widened and the tests assert the exact analytic identity.

## Live integration probe (read-only, CPU only; no locks touched)

GEN 20261202T041828Z-9eea76d0b9 (65405 observations; snapshot load 1.978 s), through the parent's
real `refs.observation_ref` / `refs.goal_ref` into my `diagnose`:

- FAV-001 `runs/20261120T185832Z-verify-e5de4a/designs/4140768780f0`, historical goal: v11 ->
  goal `unresolved` -> report `insufficient_evidence` (matches the adjudicated V-06 gap).
- FAV-001, selection 700–8000 Hz, h 60–90, v 40–60: `findings_present`;
  `COV_H_NO_VIOLATION` not_observed (22 bins); `COV_V_WIDE` observed, band_bottom, 9 bins,
  worst deviation 23.97 deg; `LOBE_DETACHED_{H,V}` not_observed; `LOAD_DEFICIT` observed
  (integrated deficit 0.0995, coverage 0.9547); `REZ_RIPPLE` not_observed; caveats
  `[FINITE_RADIUS]`; hypotheses per table (MOUNTING + MOUTH_APERTURE for V-wide band_bottom,
  FLARE_LOADING for the load deficit).
- FAV-001, explicit + DI slope/roughness targets: additionally `DI_SLOPE_OFF_TARGET` observed
  (archived DI slope 1.3344 dB/dec vs target 2.0).
- Screen-tier FREEFORM horn (`runs/20261013T234724Z-screen-ff569c/designs/003984da2312`): the
  selection band's support failed on that grid -> exactly two `COV_{H,V}_UNSUPPORTED` findings,
  LOBE/BASIS/DI skipped with typed reasons, `LOAD_DEFICIT` observed; caveats
  `[FIDELITY_SCREEN_ONLY, FINITE_RADIUS]`.
- Timings on the live snapshot: diagnose cold 0.048–0.067 s, warm 0.0039 s — well inside the
  01 §2 `/di/improve` budget (<= 1.0 s warm / <= 3 s cold). Note: `service.improve` itself still
  raises at `recommend.investigations` (my step-5 stub) — expected sequencing.

## Integration notes (parent files landed mid-flight; consumed, not edited)

- `refs.py` shapes drove three robustness fixes in `diagnose.py`: unresolved goals carry
  `band_hz [None, None]` (typed skipped checks `no_band_in_goal`, never a raise); historical
  v1–v8 planes are `mode: target` with anchors `[f, pref, None, None]` (classified `no_tolerance`
  -> incomplete, never a violation); selection no-corridor planes are `mode: none`
  (not_applicable).
- `http._options` forwards exactly `{max_gap_oct, width_basis}` — matches my options validation.
- `tests/di_fixtures.py` landed after my fixtures were built. My test module carries its own
  builders (real `response.npz` -> features -> snapshot pipeline) covering cases `di_fixtures`
  does not have (DI equality, loading analytics, onset, size ledger, source radius, tie,
  censoring-episode cases) and has no dependency either way. Consolidation on request.

## Documented interpretations / rule gaps (rulebook-silent cases, typed, not invented acoustics)

a) The frozen Finding schema has no `kind` field: "method note" / "trade-off" semantics live in
   the codes (`WIDTH_BASIS_DIVERGENCE`, `SIZE_OVER_ENVELOPE`), which are excluded from
   `findings_present` and future recommendations; summary counts remain raw statuses.
b) Internal finding codes not named by the rulebook (statuses are all frozen vocabulary):
   `COV_{P}_NO_VIOLATION` (all-pass, not_observed), `COV_{P}_INDETERMINATE` (only-indeterminate,
   incomplete), `COV_{P}_NO_TOLERANCE` (derivation unknown, incomplete),
   `COV_{P}_NOT_APPLICABLE` (non-CD plane / no applicable bins), `COV_{P}_UNSUPPORTED`
   (band_support_failed). `missing[]` doubles as the reason-code list (`isolated_bins`,
   `no_coverage_tolerance_in_goal`, `censored_bins_indeterminate`, `di_cuts_estimate`,
   `fewer_than_3_stored_di_bins`, `no_band_in_goal`, `no_coverage_target_in_goal`,
   `width_array_absent`, `evaluation_band_outside_sampled_support`,
   `no_consecutive_finite_samples_in_band`, `onset_unresolved`, `no_applicable_bins`).
c) "Applicable bin": in goal band for R-LOBE/R-BASIS/R-DI/R-LOAD/R-RIPPLE; R-COV additionally
   excludes bins below the plane's onset (rulebook R-COV step 2). Only R-COV gates on the
   R-SUPPORT policy (the rulebook scopes "unsupported" to coverage rules); LOBE/BASIS get skipped
   checks with reason `band_support_failed`; R-LOAD/DI/RIPPLE run on in-band finite bins with
   their own typed handling.
d) Episodes: a pass bin or a missing bin breaks a run (consecutive = adjacent among evaluable
   bins); a lone indeterminate at a run edge is never "inside".
e) R-SIZE runs only for `historical_brief` goals (the only recorded utilisation is the run's own
   ledger brief block against the run's own envelope); selection/explicit -> skipped
   `no_size_envelope_in_goal`; no ledger utilisation -> skipped `no_recorded_size_utilization`.
f) conv-key comparability uses the goal's declared distance vs the row's recorded distance (the
   only conv component the GoalRef carries); mismatch -> loading/ripple skipped
   `conv_key_mismatch`.
g) Source radius (D-08): recorded artifacts only — design-dir `mesh_meta.json`
   `source_cap.radius_mm`, then the run's config snapshot `source.cap` (explicit only; auto/0 is
   not a radius), then `driver.exit_radius_mm`; never a guess;
   `f_c = 3.8317 * 343.0 / (2 pi a)` (the rulebook's own example: 11 620.7 Hz at 18 mm).
h) Step-1 hypothesis state: applicability `unknown` + empty evidence arrays until step 4 verifies
   the candidate links; the "omit mechanisms with no surviving evidence" rule activates with
   evidence in step 4.
i) HF (for `MECH_NUMERICAL_DISCRETIZATION` and verify-first later) = the finding band overlaps
   the top third of the goal band in octaves — the rulebook's own section-6 definition.
j) R-DI historical slope has no tolerance in `refs` (`slope_tolerance` None) -> not_applicable
   unless a roughness tolerance exists — consistent with "target AND a tolerance" and the
   adjudication §5.

## Open cases / requests for the parent

1. **Reply needed** to proceed to step 4 (mechanism link verification + `evidence.py`).
2. **Public corridor wrapper request** (per the brief's "ask for a small public wrapper if the
   private signature does not fit"): a small public per-bin corridor helper in
   `explorer/query.py` (e.g. `corridor_bins(sup, widths, censored, lo, hi)` returning the
   per-bin `(e, indet, viol, det)` arrays). My code works without it (equality-tested local
   re-expression), but with it `diagnose` stops re-expressing the per-bin semantics; the swap is
   a small edit and the tests stay.
3. Consolidate my test fixtures onto `tests/di_fixtures.py`? (my builders are complementary;
   no dependency either way today).
4. The adjudication "0.6236" vs measured 0.6238 quotation discrepancy — for the universal-scoring
   lane's records; no DI action.
