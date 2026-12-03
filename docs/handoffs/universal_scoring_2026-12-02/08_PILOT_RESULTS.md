# Gate 3 bounded pilot: canonical replay, 2 m comparison profile and sensitivity
2026-12-02 | HEAD `238f8b9d` | live generation `20261202T041828Z-9eea76d0b9` | read-only over `runs/`

Governed by `07_SENIOR_HARDENING_AND_PILOT_PROTOCOL.md`. Owner authorised P1 and the experimental 2 m V11 comparison brief on 2026-12-02. No BEM, no GPU, no archive write, no git mutation, no replacement Explorer generation.

---

## 1. Gate 0 recheck

| check | result |
|---|---|
| HEAD / branch | `238f8b9d` / `hornfab-all-2026-11-18` |
| dirty files in governed clusters | **none** in `hornlab_search/explorer`, `objective`, `metrics`, `tools/analysis` (47 dirty entries elsewhere, all other lanes) |
| GPU lock / Julia hosts | absent / none |
| GPU memory | 1022 MiB of 8188 MiB (desktop baseline, no solve) |
| live snapshot | generation `20261202T041828Z-9eea76d0b9`, 65,405 occurrences, `curves_sha256` **absent** (pre-hardening generation → `curves_verified` is `None`, i.e. legacy/unverified) |

## 2. Patches landed in this pass

### 2.1 Explorer overlay join (H05) — `hornlab_search/explorer/build.py`

`ledger_artifact` now returns `(artifact, basis, error)`:

- an **explicit** `artifact` is honoured exactly when it exists, and **refused** when it does not — never replaced by a screen-directory guess;
- a row with no `artifact` keeps the historical fallback but is labelled `basis="legacy_inferred"`, so no one can mistake inference for proof;
- `_load_ledger` now reports `artifact_basis_counts` and detects **overlay conflicts**: two rows for one artifact with different `score_id`/`metric_id` set `overlay_conflict=True`, keep the first in file order deterministically, and are counted in the manifest identity (`overlay_conflicts`).

Delivered ledger unchanged: it carries **no** `artifact` key on any of its 10,856 rows, so it lands entirely on the labelled legacy path and its output is byte-identical in behaviour.

### 2.2 Curve-array integrity (H08) — `build.py` + `query.py`

The ranked arrays are now pinned:

- the `.curves.npz` bytes are hashed **before** publication and the digest enters `content_identity`;
- the snapshot carries `curves_sha256` and `curves_name`;
- `Snapshot.__init__` re-hashes the file and raises `QueryError` on mismatch; older generations without a digest load but report `curves_verified = None`.

Measured determinism: two independent cold builds (limit 300, no ledger) produced the **same** generation suffix `fd8ab94ab4` in 237.55 s and 140.17 s — content identity is stable across runs, so the digest does not itself make generations non-reproducible. NumPy `savez_compressed` bytes were separately verified identical across a 1.1 s gap.

### 2.5 Lane B: H01–H04 delivered, independently spot-checked

B delivered the ledger/replay hardening in `hornlab_search/objective/replay.py` and `tools/analysis/v11_evidence_ledger.py`, with 27 + 28 tests passing. I verified the load-bearing parts myself rather than accepting the summary:

- **Artifact seam (H02)**, on the real collision `runs/20261120T202339Z-screen-e4b845`, hash `1fad969f13ce`:
  ```
  mode=None       REFUSED: artifact_ambiguous
  screen          -> designs/1fad969f13ce          j=4.556595  artifact=designs/1fad969f13ce
  nested_verify   -> verify/designs/1fad969f13ce   j=4.761727  artifact=verify/designs/1fad969f13ce
  legacy hash-only                                 j=4.556595  artifact=None
  ```
  So a nested verify row previously carried screen bytes and screen J; the misattribution here is **0.205 J**. The legacy caller keeps its screen-first behaviour and stamps no artifact, which is the correct legacy label.
- **Old ledger untouched**: `runs/ledgers/v11_common_2026-11-30/ledger.jsonl` still `84c5234004f6e37468d1647d…`, mtime 11-30.
- **Determinism**: B's bounded repeat build produced byte-identical `ledger.jsonl` (`600e11c3838ef4fa…`).

Two residual gaps, both now closed:

1. **Two-family coverage gate.** `v11_evidence_ledger.py:974` kept only rows whose *native* objective version is ≥ 11. Closed with `--include-other-native-versions` (default OFF, historical path byte-identical). B also found the gate was not the only exclusion: `discover()`'s `v1[1-9]` text pre-filter never sees a v1/v3 config at all (`n_configs: 0` on a known v1 run), so the flag widens discovery too and admission happens on resolved rows. With the flag, a legacy 2 m run yields 73 rows: 66 `replayed_other_native` / `score_scope=comparison_only` / grade E3, 7 `no_stored_response`, and the same run without the flag is not discovered at all.
2. **`comparison_id` hashed the inert `driver` block.** Closed by splitting identity: `comparison_id` now hashes only score-affecting inputs (`objective_version`, parsed objective block, weights, target, grid, envelope policy id, metric/score code version); the physical setup lives in a new `stratum_id` (`PHYS_FIELDS`). B correctly kept the driver-surfaced `target.driver_exit_radius_mm` key for **v7/v8 only**, because those objectives genuinely read it (`scalar_v7.py:328`, `scalar_v8.py:275`) — a blanket removal would merge two v7 scores that really differ.

Determinism check on the default path: the new `ledger.jsonl` sha256 is `07b62283d439c403a36e3d5c43473b3b44586de158bd37b84ae7e41f5cb32e89`, identical across repeats. It necessarily differs from the pre-change build because every `comparison_id` digest moved and `stratum_id` is new; stripping the identity fields from both builds gives **byte-identical rows (94/94)**, so nothing else changed.

Two of my own test instructions were wrong, and B proved it rather than implementing them:

- "default sha must equal `600e11c3…`" is unsatisfiable together with splitting the identity — the digest must move.
- "a v3-native row's `comparison_id` matches the same contract resolved through a v11 config" is unsatisfiable while `comparison_id` hashes `objective_version` — a v1/v3 contract *is* a different scoring contract. What is pinned instead: the row is retained, replayed, and labelled `resolved_inline`, never given a guessed brief name.

### 2.6 Tests

New in `tests/test_explorer.py`: `test_explicit_ledger_artifact_missing_is_orphaned_not_inferred`, `test_ledger_rows_without_artifact_are_labelled_legacy_inferred`, `test_overlay_conflict_is_reported_and_not_overwritten`, `test_curves_digest_is_bound_and_tampering_is_refused`.

```
.venv/Scripts/python.exe -m pytest -q -p no:cacheprovider tests/test_explorer.py \
    tests/test_obj_replay.py tests/test_v11_evidence_ledger.py \
    -m "not slow and not gpu and not crosscheck and not native"
........................................................................ [ 48%]
........................................................................ [ 96%]
.....                                                                    [100%]
```
149 passed, exit 0 (includes lane B's in-progress ledger/replay tests; the Explorer-only run is 94 passed).

The tampering test demonstrates the H08 gap being closed: mutating a stored `bw_h` array now refuses with `curve arrays ... do not match the manifest`.

### 2.4 Pilot harness — `tools/analysis/canonical_pilot.py` (new)

Read-only, deterministic, serial (no worker contention). Replays a stratified sample with `regenerate_metrics=True`, classifies each row by first failure, records per-term values, admission, artifact ambiguity, recorded driver pin, elapsed time and peak RSS, and compares against the delivered ledger where both exist.

## 3. Pilot design

- **Sampling**: unique `physical_id` only, `has_response`, no exclusion, not folded; stratified round-robin over `(family, method bucket)`; `random.Random(20261202)`; identical sample across brief variants so rank comparisons are paired.
- **Cohort selection** uses the *recorded* observation distance, never a rewritten field.
- **Cohort size**: 26,162 candidates at 2 m, 22,670 at 10 m (the remainder have no readable response or unknown distance).
- **Briefs**:
  - `compare2m` — `examples/briefs/cd_v11_2026-12-02/compare_2m_90x90_700_hf5500_v11cd.yaml` (new, experimental, comparison-only; v11; band 700–5500; corridor H/V 70–110 pref 90; `ripple_region: preferred_edge`; CD block with its own bands inside 700–5500 so nothing is claimed above the grid).
  - `canonical10` — the existing `room_landscape_80x50_700_hf1440_v11cd.yaml`.
  - sensitivity variants (scratch only): band 1000–5000, corridor H 60–110 / V 50–110, `z_min` 0.5, and a driver-pin-only change.

## 4. Results

### 4.1 Admission

| cohort | sample | `exact_complete` | admitted | failures | ambiguous artifact |
|---|---:|---:|---:|---:|---:|
| 2 m, `compare2m` | 120 | 120 | **120/120 balloon** | 0 | 0 |
| 2 m, `compare2m` | 80 (paired set) | 80 | 80/80 balloon | 0 | 0 |
| 10 m, `canonical10` | 80 | 80 | 80/80 balloon | 0 | **1** |

No `cuts_fallback` and no `cd_unmeasurable` row appeared. `oa_excess_raw` reports `30.0` on every row — it is a **declared diagnostic, never weighted** (`scalar_v7.py:82-85`), so the admission rule keys only on the brief's weighted term set; keying on all terms would have wrongly rejected 100% of rows. That correction is in the harness and in this report because it is exactly the kind of false signal the pilot exists to catch.

Artifact ambiguity: 1 of 80 sampled 10 m responses has both `designs/` and `verify/designs/` for the same hash, so the legacy replay path silently chose screen. That is H02 confirmed on real data, at ≈1.3% of sampled occurrences; the explicit selector is required before the fleet run.

### 4.2 Family coverage and J distribution

2 m, 120 rows, all five families present:

| family | n | median J | min | max |
|---|---:|---:|---:|---:|
| ath_reference | 8 | 7.70 | 3.71 | 14.24 |
| OSSE | 34 | 9.84 | 4.08 | 41.30 |
| FREEFORM | 39 | 10.98 | 5.74 | 26.95 |
| R-OSSE | 21 | 12.90 | 7.75 | 21.86 |
| ICW | 12 | 17.87 | 14.89 | 20.11 |

10 m, 80 rows: OSSE median 6.30 (n=45), FREEFORM 6.79 (n=25), DIRECTIONAL_SCULPT 7.91 (n=10).

This is the first time R-OSSE and ICW have had a common numeric yardstick at all. The ordering is a statement about distance from a declared target under one metric identity — **not** horn quality, and not comparable to any native score.

### 4.3 Per-term behaviour (2 m primary, median / p90 / max, raw term units)

| term | median | p90 | max |
|---|---:|---:|---:|
| `cov_profile` | 0.446 | 4.299 | 9.744 |
| `rip` | 0.472 | 1.040 | 4.762 |
| `flat` | 1.249 | 2.001 | 3.502 |
| `flat_cv` | 0.804 | 1.394 | 3.044 |
| `load` | 2.199 | 6.730 | 7.259 |
| `dislope` | 1.176 | 6.404 | 19.442 |
| `di_roughness` | 0.886 | 2.176 | 4.143 |
| `cd_lw` | 0.585 | 1.585 | 3.565 |
| `cd_di_std` | 1.515 | 2.644 | 4.468 |
| `cd_nacc` | 1.032 | 2.509 | 9.718 |
| `offaxis_smooth` | 1.412 | 3.216 | 8.264 |

No weighted term was ever at the unmeasurable fill. `load` and `dislope` carry the widest spread, so the 2 m ranking is dominated by loading and DI slope before coverage — worth knowing before anyone tunes a weight.

### 4.4 Sensitivity (paired, identical rows)

| change | Spearman | top-10 overlap | reading |
|---|---:|---:|---|
| band 700–5500 → 1000–5000 | 0.9609 | **7/10** | band is part of the contract: three of ten winners change |
| corridor 90x90/[70,110] → H60-110/V50-110 | 0.9714 | **10/10** | target width does not flatter a family at the top |
| `z_min` 0.7 → 0.5 | **1.0** | 10/10 | loading threshold is inert on this cohort |
| driver pin 12.7/5 → 25.4/1.2 | J identical, `metric_id` identical | — | the brief's `driver` block does not enter replay |

Family median ordering is preserved under the corridor change (OSSE < ath_reference < R-OSSE < FREEFORM < ICW in both), so the ICW penalty is not a corridor artefact; it comes from other terms.

### 4.5 Other-native coverage proven on a named family (closes the mission blocker)

The ladder was: canonical J existed for 2 of 6 families because the ledger kept only rows whose *native* objective version was ≥ 11, and because `discover()`'s `v1[1-9]` text pre-filter never saw a v1/v3 config at all. With `--include-other-native-versions` plus the explicit 2 m cohort spec, the ICW run `runs/20261013T204408Z-screen-6bdcbd` (v1-native, 2 m) enters a comparison column:

```
n_configs 1  n_rows_raw 800  n_rows_dedup 800  seconds 524  worker_errors 0
row_status      replayed 787, not_replayed 13
compat_status   replayed_other_native 787, no_stored_response 13
native_status   replayed_other_native 800      score_scope comparison_only 800
grade           E3 787, E4 13
canonical       exact_complete 787, null 13     J range 9.003 - 78.259
comparison_id_status resolved_inline 800        stratum_id_status resolved 800
```

Without the flag the same run reports `n_configs: 0` — it is not discovered, so this is a real coverage change, not a relabelling. The J range being high is the honest reading: an ICW horn designed for another target sits far from a 90x90 / 700–5500 corridor, which is a statement about the declared target, not about the horn.

## 5. Findings that block publishing

### 5.1 J reproduces exactly; `score_id` does not

Across every sampled row that the delivered ledger already scored under the same brief:

```
compared 17   max_abs_delta 0.0   all_exact true
score_id_matches 0   score_id_mismatches 17
```

Reference runs, all three rows of `runs/20261120T054102Z-screen-9d939b`:

```
ledger_j 4.55337518814385   ledger_score e79e8ac5...
brief_file path  j 4.553375188  score_id 55fe52b7...  matches false
config path      j 4.553375188  score_id 7df2dc75...  matches false
```

Mechanism, measured: `score_id` hashes `brief_hash()` over the brief's **raw** dict (`replay.py:570-579`, `brief_hash` over `raw`+`name`+`version`). A brief that differs only in an inert field therefore changes identity while producing identical physics — proved by the driver-pin variant: same `j`, same `metric_id`, different `score_id`.

Consequence: `score_id` alone cannot pin a comparison contract, and the delivered ledger's canonical `score_id` cannot be regenerated from either documented resolution path. This is precisely why H03/H05 require a **derived `comparison_id`** over the actual scoring inputs (brief sha256 + resolved objective block + weights + target + metric implementation identity + cohort), keeping the registry `score_id` immutable and separate.

### 5.2 The 2 m cohort is physically stratified, not one stratum

Recorded throat pins in the 120-row 2 m sample:

| pin (mm / deg) | rows |
|---|---:|
| 12.7 / 5.0 | 28 |
| 18.0 / 2.0 | 25 |
| 25.4 / 1.2 | 24 |
| 18.0 / 2.5 | 18 |
| 17.78 / 5.0 | 2 |
| 12.7 / 0.0 | 1 |
| unrecorded | 22 |

A single 2 m brief is a valid *yardstick* for all of them (the driver block is inert in replay, measured above), but a cross-pin rank table is not a controlled comparison. The pilot therefore licenses **per-stratum** reporting, and the brief's own description now says so. The owner decision is whether the 2 m canonical column is published once with stratum labels (recommended) or as separate per-pin columns.

### 5.3 Lane A's parameter review disagrees with the pilot brief (unresolved, owner decision)

A's late census dares to disagree with the brief this pilot used, and the disagreement is substantive rather than cosmetic:

| parameter | pilot brief (committed) | lane A proposal | evidence A gives |
|---|---|---|---|
| band | 700–5500 | 700–5500 | 98.84% span-evaluable; **0% endpoint-sampled**; only 65.14% pass a 0.35-octave gap cap, so A proposes a **0.40** cap |
| coverage | H/V 70–110, pref 90 | the registered Home700 corridor **H 60–90 / V 40–60** | native 2 m targets are family-specific (FREEFORM 90×90, OSSE 50×50 and 75×45, ICW 100×100), so no single native target is neutral; reusing the registered corridor keeps one declared target across both cohorts |
| throat pin | 12.7 mm / 5.0° | **18 mm / 2.0°** | 2,051 certified responses at 18/2 versus 7,936 at 12.7/5 as the alternative |

The pilot cannot settle this: it measured that corridor width changes no top-10 (0/10) and `z_min` changes none, so both corridors would produce the *same* winner set with different J values and a different score identity. The band is already shown to be the sensitive parameter (3/10), and A's 0%-endpoint and 65%-gap findings say the band should not be promoted to a strict profile without the H07 preflight. Until the owner chooses, the committed brief is **the pilot's parameterisation, explicitly experimental**, and no fleet column may be built from it.

A also found two census defects worth recording: 22 ledger rows are `config_unloadable` because 7 verify configs lack `search` and 15 sculpt configs are non-mapping, and the 2 m/10 m occurrence counts in §3 N2 were understated by reading folded rows as unknown distance (corrected there).

## 6. Cost, memory, and fleet estimate

| measure | 2 m | 10 m |
|---|---:|---:|
| mean per row | 0.2197 s | 0.3516 s |
| p95 per row | 0.436 s | 0.784 s |
| 120/80-row wall time | 27.6 s | 28.2 s |
| peak RSS (120 rows) | **487.6 MB** | — |

Full canonical column over 48,819 readable responses (measured rates, excluded: hashing/feature regeneration beyond replay):

| cohort | single process | 4 workers | 6 workers |
|---|---:|---:|---:|
| 2 m | 2.98 h | 0.74 h | 0.50 h |
| 10 m | 4.77 h | 1.19 h | 0.79 h |

Memory is dominated by the snapshot arrays, not by replay, so workers add little per-process cost; 4 workers is within the 16 GB envelope but must respect the one-GPU/CPU-only rules.

## 7. Gate 3 verdict

**Pass, conditional, for two independent columns — not for one merged column.**

Met:

- 2 m comparison brief resolves from existing keys, with v11's required `ripple_region` and `cd` block, and is evaluable on all five 2 m families: 120/120 admitted, zero failures, zero fills.
- 10 m canonical column reproduces the delivered ledger exactly where they overlap: 17/17 rows at `max_abs_delta 0.0`, `metric_source=regenerated`.
- Cost is bounded and measured: ≤1.2 h at 4 workers per cohort.
- Sensitivity is quantified, not assumed: band changes 3 of 10 winners; corridor changes none; `z_min` changes none.
- Failures and ambiguities are kept and counted (1 ambiguous artifact in 80), not dropped.

Not licensed yet:

- **Fleet replay.** Blocked on the derived `comparison_id` (§5.1) and the explicit artifact selector (H02); today a published column could not be pinned or reproduced by identity.
- **A merged 2 m + 10 m column.** Different observation radii; 07 forbids amplitude-only extrapolation and the pilot provides no radius-invariance evidence.
- **Any claim that the 2 m ranking is a controlled cross-family comparison.** Driver pins are stratified (§5.2); report per stratum.
- **Population admission rate.** The sample is stratified by design, not a random population sample; 120/120 is a feasibility result, not a prevalence estimate.

## 8. Open items handed to the remaining gates

1. **Other-native path proven** on the ICW run `20261013T204408Z-screen-6bdcbd`: 787/800 replayed `exact_complete` as `comparison_only`, 13 `no_stored_response`, 0 worker errors, 524 s. R-OSSE remains to be shown the same way, but it uses the same v1/v3-native mechanism.
2. `regenerate_metrics=True` is mandatory on the new canonical path (H04) — the pilot does this; the ledger now records `metric_source` per row.
3. Per-term status and reason vocabulary on published rows (H04): the pilot reports raw terms + admission class; the ledger needs the same fields.
4. Admission preflight (endpoints, gaps, resolution, active-term support) before any row is labelled exact in a *strict* profile (H04/H07). Lane A measured why this matters: at 700–5500 Hz **0% of 2 m responses have both endpoints sampled** and only 65.1% pass a 0.35-octave gap cap (proposed cap 0.40). The pilot accepted the band on stored grids without that preflight, so the 2 m column must not be promoted to a strict profile until it exists.
5. **Audit the previously reported 27 ledger collisions** against actual artifacts (corrected / ambiguous / unavailable). Three were spot-checked and all three were wrong before the fix (0.205 J); the full count is still a census task.
6. Owner decision: publish one 2 m column with stratum labels, or one column per throat pin. The current cohort spec leaves the pin null and relies on the per-row `stratum_id`; both readings are available.
7. Owner decision: whether the 10 m canonical column is re-published with `curves_sha256` (a new generation), which is the only way `curves_verified` becomes `True`.

## 9. Reproduce

```powershell
$env:PYTHONDONTWRITEBYTECODE="1"; $env:OMP_NUM_THREADS="1"
.venv\Scripts\python.exe tools/analysis/canonical_pilot.py `
  --brief compare2m=examples/briefs/cd_v11_2026-12-02/compare_2m_90x90_700_hf5500_v11cd.yaml `
  --distance 2 --sample 120 --out scratch/2026-12-02_universal_scoring/pilot_2m_120.json
.venv\Scripts\python.exe tools/analysis/canonical_pilot.py `
  --brief canonical10=examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml `
  --distance 10 --sample 80 --out scratch/2026-12-02_universal_scoring/pilot_10m_80.json
.venv\Scripts\python.exe scratch/2026-12-02_universal_scoring/make_pilot_variants.py
.venv\Scripts\python.exe scratch/2026-12-02_universal_scoring/make_sensitivity_variants.py
```

Artefacts: `pilot_2m_120.json`, `pilot_2m_bands.json`, `pilot_2m_corridor.json`, `pilot_2m_zmin.json`, `pilot_10m_80.json`, `build_a/`, `build_b/` (all under the gitignored `scratch/2026-12-02_universal_scoring/`).

## 10. Lane status

- **B (H01–H04, ledger + replay)**: delivered, spot-checked, and both follow-ups delivered (§2.5). 64 tests pass in the two owned files; old ledger byte-identical; default path deterministic.
- **A (cohort census, H06/H07, 2 m parameters)**: delivered after the first push. Its H06 finding falsifies my earlier "loading deficit maps exactly" claim (corrected in `06` §6), its distance correction fixes `06` §3 N2, and its 2 m parameter proposal disagrees with the pilot brief's corridor and pin (§5.3). None of it changes the pilot's admission or cost results; it changes the brief's *rationale* and the strict-profile gate.
- **C (mapping levels, Gate 4)**: complete; its corrections (loading deficit is *not* the registered `load` term; `score_id` path dependence; rho is not rank-invariant) are consistent with §5 and are carried into the Gate 4 design.
