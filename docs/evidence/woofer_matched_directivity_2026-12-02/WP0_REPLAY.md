# WP0 replay — corrected v2 crossover studies re-run on HEAD 238f8b9d (lane A)

2026-12-02 | Evidence for `docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md`
§5/WP0.2 | Lane A (task D)

**Read-only replay. No stored JSON was overwritten, no solve, no mesh, no GPU, no git mutation.**
Both replays wrote into `C:\Users\hunte\AppData\Local\Temp\opencode\` (`--out`), never into
`system_runs/`.

Machine-readable companion: `wp0_replay.json`. Asset/case/driver facts: `WP0_INVENTORY.md`.

---

## 1. Commands and exit codes

Two replays were needed, and the difference between them is the whole finding.

### 1.1 Replay A — the documented 5-case command, into a temp `--out`

```
$ $env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; `
  $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
$ $out="C:\Users\hunte\AppData\Local\Temp\opencode\wp0_replay"
$ .venv\Scripts\python.exe -m hornlab_search.system.crossover_study --store system_runs --out $out `
    --calibration-dir system_runs/system/crossover_study_2026-11-30/calibration_records_real `
    --case hf_overhang_2026-11-22/20261122T212531Z-assembly-21700-98b4310e `
    --case hf_overhang_2026-11-22/20261122T212630Z-assembly-36576-7dee2536 `
    --case hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434 `
    --case hf_assemblies_2026-12-01/20261201T054733Z-assembly-64112-3be60c7e `
    --case hf_assemblies_2026-12-01/20261201T061344Z-assembly-56560-6db07e17
exit=0
```

Exact stdout (`wp0_replay\replay_stdout.txt`; the console wrote its em dash as one non-UTF-8 byte,
reproduced here as in the captured log):

```
gain range [-30.0, 0.0] dB from examples\systems\two_way_80x50_700_research.yaml (930 grid points, max_points=930)
exit rule: 0 while at least one case produces a report (refusals are listed), 1 only if every case was refused � a refused case is listed (case_refusals.json / pairing_funnel.json) and never aborts the run; the CLI exits 0 while at least one case produced a report and 1 only if every case was refused
refused 20261201T054733Z-assembly-64112-3be60c7e: CROSSOVER_BAND_INSUFFICIENT � CROSSOVER_BAND_INSUFFICIENT: only 3 stored samples lie inside the declared band [500, 2300] Hz
common comparison point: gain -19.0 dB, delay 0.0 ms, fc 1000 Hz (mean level offset +19.32 dB)
wrote crossover_study_v2_case-98b4310e.md (930 points, APPROXIMATION, records=stored_records, best=no admissible best point, winner=none, admissible=0, legacy_name=written)
key numbers: min-raw point xo900|LR4|neg|g-18.00|d+0.000 raw 0.7817116690273203 dB / masked 0.7817116690273203 dB; common-band raw 37.78526003535382 dB; branch HP/LP None / -24.68249621689647 dB/oct; sum tilt None / 2.7527089732702157 dB/oct; normalized directivity -7.038034504980526 dB; seat worst 15.513758810350833 dB; EQ uncapped/feasible 5.387036694655048/3.0 dB; admissibility ADMISSIBLE []
wrote crossover_study_v2_case-7dee2536.md (930 points, APPROXIMATION, records=lane_a_builder:replay_calibration.py, best=no admissible best point, winner=none, admissible=0, legacy_name=written)
key numbers: min-raw point xo1200|LR4|pos|g-19.00|d-0.500 raw 1.4088864986107836 dB / masked 1.4088864986107836 dB; common-band raw 17.605961607410034 dB; branch HP/LP None / None dB/oct; sum tilt None / None dB/oct; normalized directivity -3.302295545669345 dB; seat worst 14.95380093740307 dB; EQ uncapped/feasible 0.5989057387186882/0.5989057387186882 dB; admissibility ADMISSIBLE []
wrote crossover_study_v2_case-dedea434.md (930 points, APPROXIMATION, records=lane_a_builder:replay_calibration.py, best=no admissible best point, winner=none, admissible=0, legacy_name=written)
key numbers: min-raw point xo800|LR4|pos|g-16.00|d+0.000 raw 0.7323244054109637 dB / masked 0.7323244054109637 dB; common-band raw 6.448818626998925 dB; branch HP/LP None / None dB/oct; sum tilt None / None dB/oct; normalized directivity None dB; seat worst 8.39305415685214 dB; EQ uncapped/feasible 1.340026761373931/1.340026761373931 dB; admissibility REFUSED ['XO_WINDOW_OUTSIDE_BAND', 'XO_WINDOW_TOO_SPARSE', 'XO_WINDOW_SKIRT_UNRESOLVED', 'XO_WINDOW_NO_SAMPLE_NEAR_FC', 'XO_WINDOW_GAP_UNRESOLVED', 'COMMON_BAND_GAP_UNRESOLVED', 'NULL_DETECTOR_SPARSE_IN_WINDOW']
wrote crossover_study_v2_case-6db07e17.md (930 points, APPROXIMATION, records=lane_a_builder:replay_calibration.py, best=no admissible best point, winner=none, admissible=0, legacy_name=written)
key numbers: min-raw point xo800|LR4|neg|g-13.00|d+0.500 raw 0.3675814364316672 dB / masked 0.3675814364316672 dB; common-band raw 8.680699072021318 dB; branch HP/LP None / None dB/oct; sum tilt None / None dB/oct; normalized directivity None dB; seat worst 10.646839410377808 dB; EQ uncapped/feasible 2.465542207367257/2.465542207367257 dB; admissibility REFUSED ['XO_WINDOW_OUTSIDE_BAND', 'XO_WINDOW_TOO_SPARSE', 'XO_WINDOW_SKIRT_UNRESOLVED', 'XO_WINDOW_NO_SAMPLE_NEAR_FC', 'XO_WINDOW_GAP_UNRESOLVED', 'COMMON_BAND_GAP_UNRESOLVED', 'NULL_DETECTOR_SPARSE_IN_WINDOW']
wrote pairing_funnel.md (6/10 carried)
wrote crossover_study_v2_synthetic-fixture.md (930 points, legacy_name=written)
out: C:\Users\hunte\AppData\Local\Temp\opencode\wp0_replay (17 files)
summary: 4 studied, 1 refused; refusals: hf_assemblies_2026-12-01/20261201T054733Z-assembly-64112-3be60c7e=CROSSOVER_BAND_INSUFFICIENT
```

### 1.2 Replay B — the same code on exactly the three case set that produced the stored v2 files

```
$ .venv\Scripts\python.exe -m hornlab_search.system.crossover_study --store system_runs `
    --out C:\Users\hunte\AppData\Local\Temp\opencode\wp0_replay3 --no-pairing `
    --calibration-dir system_runs/system/crossover_study_2026-11-30/calibration_records_real `
    --case hf_overhang_2026-11-22/20261122T212531Z-assembly-21700-98b4310e `
    --case hf_overhang_2026-11-22/20261122T212630Z-assembly-36576-7dee2536 `
    --case hf_assemblies_2026-12-01/20261201T054239Z-assembly-64500-dedea434
exit=0
```

Exact stdout, with the three `key numbers:` lines for the cases already quoted in §1.1 elided by
`...` (they are character-identical in both runs; the full text is in
`wp0_replay3\replay_stdout.txt`):

```
gain range [-30.0, 0.0] dB from examples\systems\two_way_80x50_700_research.yaml (930 grid points, max_points=930)
exit rule: ... (same text as 1.1)
common comparison point: gain -19.0 dB, delay 0.0 ms, fc 1000 Hz (mean level offset +18.54 dB)
wrote crossover_study_v2_case-98b4310e.md (930 points, APPROXIMATION, records=stored_records, best=no admissible best point, winner=none, admissible=0, legacy_name=written)
key numbers: min-raw point xo900|LR4|neg|g-18.00|d+0.000 raw 0.7817116690273203 dB / masked 0.7817116690273203 dB; common-band raw 37.78526003535382 dB; branch HP/LP None / -24.68249621689647 dB/oct; sum tilt None / 2.7527089732702157 dB/oct; normalized directivity -7.038034504980526 dB; seat worst 15.513758810350833 dB; EQ uncapped/feasible 5.387036694655048/3.0 dB; admissibility ADMISSIBLE []
wrote crossover_study_v2_case-7dee2536.md (930 points, APPROXIMATION, records=lane_a_builder:replay_calibration.py, best=no admissible best point, winner=none, admissible=0, legacy_name=written)
key numbers: min-raw point xo1200|LR4|pos|g-19.00|d-0.500 raw 1.4088864986107836 dB ...
wrote crossover_study_v2_case-dedea434.md (930 points, APPROXIMATION, records=lane_a_builder:replay_calibration.py, best=no admissible best point, winner=none, admissible=0, legacy_name=written)
key numbers: min-raw point xo800|LR4|pos|g-16.00|d+0.000 raw 0.7323244054109637 dB ... admissibility REFUSED [...seven tokens...]
wrote crossover_study_v2_synthetic-fixture.md (930 points, legacy_name=written)
out: C:\Users\hunte\AppData\Local\Temp\opencode\wp0_replay3 (12 files)
summary: 3 studied, 0 refused
```

The `--no-pairing` flag was used only to keep replay B confined to the three study files; replay A
also regenerated `pairing_funnel.md` (6/10 carried, unchanged rule).

---

## 2. Parity result: the three stored v2 reports are reproduced **byte-identically**

`Get-FileHash -Algorithm SHA256`, stored vs replayed:

| file | stored SHA-256 | replayed SHA-256 (3-case set) | equal |
|---|---|---|---|
| `crossover_study_v2_case-98b4310e.json` | `3B2C8597…1CD01538` | `3B2C8597…1CD01538` | **yes** |
| `crossover_study_v2_case-7dee2536.json` | `8ABE9BF7…D41197` | `8ABE9BF7…D41197` | **yes** |
| `crossover_study_v2_case-dedea434.json` | `B6545F90…1032C2` | `B6545F90…1032C2` | **yes** |

Full values: `3b2c85976ba83dde5ad5043d9c9021a5dd750c5528cfee36d1d3b2dd1cd01538`,
`8abe9bf7d182a39814db9505dd3f5e7b901d991beafbb2595776a042ffd41197`,
`b6545f901daec36244aa87b947903987be6f5e851818d7275b9d5775201032c2`.

Independent structural check (appendix A): a recursive leaf walk over the **entire** JSON document
with 1e-9 relative tolerance reports **0 differing leaves** for all three cases. So the corrected
metrics (branch slopes, normalized directivity, raw/null support, admissibility tokens, scenario
binding) are bit-reproducible on this HEAD; nothing in the v2 correction drifted since the stored
files were written (stored mtimes 2026-12-01 20:31, untouched by this replay).

```
$ .venv\Scripts\python.exe <tmp>\wp0_compare.py     # exit 0
== 98b4310e: summary diffs=3 point value mismatches=0 max_abs_diff=0.0
== 7dee2536: summary diffs=3 point value mismatches=0 max_abs_diff=0.0
== dedea434: summary diffs=3 point value mismatches=0 max_abs_diff=0.0
== 6db07e17: stored=False replay=True
```

That run compares the **5-case** replay A against the stored v2 files — hence 3 summary diffs per
case and the "stored=False" for the case that has no stored v2 report. With the 3-case set:

```
98b4310e full-json leaf diffs: 0 []
7dee2536 full-json leaf diffs: 0 []
dedea434 full-json leaf diffs: 0 []
```

---

## 3. Divergence ledger (exact numbers)

### 3.1 The only divergence in replay A is the cross-case comparison point

All three cases, all 930 points, identical. The three summary diffs per case are the same field:

| field | stored | replay A | why |
|---|---|---|---|
| `validity.comparison_point.mean_level_offset_db` | `18.53664722996466` | `19.320515335462854` | the documented command adds case `6db07e17`, so the mean spans four cases instead of three |
| `comparison_point.per_case_channel_level_offset_db["20261201T061344Z-assembly-56560-6db07e17"]` | absent | `21.672119651957424` | new case in the set |
| `comparison_point.per_case_ripple_optimal_gain_db["20261201T061344Z-assembly-56560-6db07e17"]` | absent | `-22.5` | new case in the set |

`common comparison point: gain -19.0 dB, delay 0.0 ms, fc 1000 Hz` is unchanged in both runs; only
the reported mean of the per-case offsets moves (and it still rounds to the same −19 dB gain).

### 3.2 A case that previously had no v2 report now produces one

`crossover_study_case-6db07e17` exists only as a **v1** report (2026-12-01 01:19). The documented
command includes it, so replay A writes a *new* `crossover_study_v2_case-6db07e17` report that was
not present in the stored set. Its numbers (210.2 mm 10PR320 proxy radiator on the DEMO motor,
7 nodes, 700–1400 Hz):
min-raw `xo800|LR4|neg|g-13.00|d+0.500` raw **0.3676 dB**, common-band raw **8.6807 dB**, branch
slopes `None/None`, directivity `None`, seat worst **10.6468 dB**, EQ 2.4655/2.4655 dB, and
**930/930 points REFUSED**. So this case is *studied but not admissible*; it must not be quoted as
a result.

---

## 4. Per-case agreement table (replayed values; stored identical where a stored file exists)

Band/support and scenario binding first, because they bound every number below. All four reports
declare `model_fidelity = COUPLED_VENTED_FEM_BEM_LEM`, `calibration_state = CALIBRATED`,
`calibration_source = physics_provenance.calibration`, `calibration_quality = APPROXIMATION`,
`calibration_per_input = {vented/voltage: V_rms, excitation:horn: V_rms}` after transfer,
`sum_basis = shared_sensitivity_reference`, `quality_tokens = ["APPROXIMATION"]`, and the
`driver_model_note` "the compression-driver model is a declared SYNTHETIC demonstration input …
never driver-informed, never manufacturer evidence".

| | `98b4310e` (P1, 21700) | `7dee2536` (P3 overhang, 36576) | `dedea434` (R1, 260.5 mm proxy) | `6db07e17` (10PR320, 210.2 mm proxy) |
|---|---|---|---|---|
| stored frequencies in band | 17 (526.6–2281.1) | 17 (526.6–2281.1) | **7** (700, 1000, 1050, 1100, 1150, 1250, 1400) | **7** (same grid) |
| declared band / comparison band | 526.6–2281.1 / 526.6–1697.06 | same | 700–1400 / 700–1400 | 700–1400 / 700–1400 |
| calibration source | `stored_records` (6 records bound to this case) | `lane_a_builder:replay_calibration.py` (index declares only 21700; the guard refuses a foreign record) | `lane_a_builder:replay_calibration.py` | `lane_a_builder:replay_calibration.py` |
| min-raw point | `xo900\|LR4\|neg\|g-18.00\|d+0.000` | `xo1200\|LR4\|pos\|g-19.00\|d-0.500` | `xo800\|LR4\|pos\|g-16.00\|d+0.000` | `xo800\|LR4\|neg\|g-13.00\|d+0.500` |
| raw ripple / masked | **0.7817116690 / 0.7817116690** dB | **1.4088864986 / 1.4088864986** dB | 0.7323244054 / 0.7323244054 dB | 0.3675814364 / 0.3675814364 dB |
| common-band raw ripple | **37.7852600354** dB | **17.6059616074** dB | 6.4488186270 dB | 8.6806990720 dB |
| branch acoustic HP / LP slope | `None` / **−24.6824962169** dB/oct | `None` / `None` | `None` / `None` | `None` / `None` |
| summed tilt HP / LP | `None` / 2.7527089733 dB/oct | `None` / `None` | `None` / `None` | `None` / `None` |
| normalized directivity step | **−7.0380345050** dB | **−3.3022955457** dB | `None` | `None` |
| seat variation (worst) | **15.5137588104** dB | **14.9538009374** dB | 8.3930541569 dB | 10.6468394104 dB |
| EQ demand uncapped / feasible | 5.3870366947 / **3.0** dB | 0.5989057387 / 0.5989057387 dB | 1.3400267614 / 1.3400267614 | 2.4655422074 / 2.4655422074 |
| raw null detector at min-raw point | **FAIL: vertical/oblique null** — v−30 dips **10.9026788336 dB** at 1000 Hz (v+30 1.1398, h±30 ≈1.00) | **FAIL** — v+30 dips **10.4980008990 dB** at 1201.1 Hz | **SCREEN_ONLY**, token `NULL_DETECTOR_SPARSE_IN_WINDOW`: only 4 samples in 565.7–1131.4 Hz (minimum 5) | **SCREEN_ONLY**, same token, same 4 samples |
| bracket evidence (stored nulls) | stored dip at 632.5 Hz (bracket 577.1/693.1), 22.76 dB below local level | same stored dip, 18.37 dB | study-level `external_null_findings`: 1077 Hz null bracketed by 1000/1096 Hz, `resolved_by_this_grid: false`; no per-point null (sparse window) | same study-level finding |
| admissibility status / tokens | `ADMISSIBLE []` | `ADMISSIBLE []` | `REFUSED` — `XO_WINDOW_OUTSIDE_BAND, XO_WINDOW_TOO_SPARSE, XO_WINDOW_SKIRT_UNRESOLVED, XO_WINDOW_NO_SAMPLE_NEAR_FC, XO_WINDOW_GAP_UNRESOLVED, COMMON_BAND_GAP_UNRESOLVED, NULL_DETECTOR_SPARSE_IN_WINDOW` | identical token set |
| per-point gate census | 744 ADMISSIBLE / 186 REFUSED (`XO_WINDOW_OUTSIDE_BAND`) | 744 / 186 | **930 / 930 REFUSED** | **930 / 930 REFUSED** |
| ranking `admissible_rows` / `best_point` | `[]` / `null` | `[]` / `null` | `[]` / `null` | `[]` / `null` |
| stored-vs-replay agreement | 0 leaf diffs (3-case set), byte-identical | 0 leaf diffs, byte-identical | 0 leaf diffs, byte-identical | no stored v2 to compare |

### 4.1 Why the three-case reports show `admissible=0` although 744 points say `ADMISSIBLE`

This is an evidence-semantics fact, not a numerical disagreement (both stored and replayed reports
say it, identically):

- the **per-point gate** (`metrics.admissibility.status`) checks the XO-window raw ripple and its
  sample support only — for `98b4310e`/`7dee2536` the min-raw point passes it (`tokens: []`);
- the **ranking admission** (`ranking.admissible_rows`, feeding `best_point`) additionally requires
  (a) `common_band_ripple_raw_db <= 1.0 dB`, (b) the crossover-physics null detector not FAIL, and
  (c) interior gain **and** delay. Here (a) and (b) both fail for every row: common-band raw is
  **37.79 dB** / **17.61 dB**, and the detector FAILs with a 10.90 dB v−30 / 10.50 dB v+30 dip.
- consequence: the CLI line `admissibility ADMISSIBLE []` describes the *row*, while
  `admissible=0, winner=none` describes the *ranking*. The two uses of the word "admissible" in one
  report should be read with this distinction; flagging it for lane C's API vocabulary review, not
  asserting a defect.

### 4.2 Missing-frequency support (explicit)

- `98b4310e` / `7dee2536`: XO windows of fc 700/800/900/1000/1200 Hz are supported (5–7 samples,
  max gap 0.1324 oct, nearest sample 0.0197 / 0.0013 oct from fc), but 186 points (fc 700 with the
  526.6–2281.1 band edge) are `XO_WINDOW_OUTSIDE_BAND`.
- `dedea434` / `6db07e17`: the 700–1400 Hz grid has a **0.5146-oct gap** between 700 and 1000 Hz
  (max allowed 0.3333), coverage fraction **0.1375** in the fc 800 window and **0.4854** over the
  common band, nearest sample **0.1926 oct** from fc (allowed 0.1667). These are exactly the
  SYS-18 sparse-support conditions; the refusal is the corrected behaviour, not a regression.

### 4.3 SYS-18 sparse-window refusal — confirmed

```
refused 20261201T054733Z-assembly-64112-3be60c7e: CROSSOVER_BAND_INSUFFICIENT —
  only 3 stored samples lie inside the declared band [500, 2300] Hz
```
Reproduced identically to the stored `case_refusals.json` (same token, `samples_in_band: 3`,
`stored_frequencies: 3`). That case is a **solved** BL case (`status: complete`, 3 frequencies) and
is still refused by the study; the refusal is per-case and non-fatal (exit 0, "1 refused").

---

## 5. v1 → v2: did any case reverse from pass to refuse?

Per-case v1 (historic, 465 points, gain −12…0 dB) vs v2 (930 points, gain −30…0 dB, both polarities):

| case | v1 `best_point` | v1 `admissible_rows` | v2 `best_point` | v2 `admissible_rows` | reversal? |
|---|---|---|---|---|---|
| `98b4310e` | `xo800\|LR4\|pos\|g-21.00\|d-0.500` | `[]` | `null` | `[]` | **no pass was lost** — v1 never admitted a row; v1's "best" was a min-ripple boundary point, and v2's min-raw row is a different point (`xo900\|LR4\|neg\|g-18\|d0`) |
| `7dee2536` | `xo800\|LR4\|pos\|g-18.00\|d-0.500` | `[]` | `null` | `[]` | same: no admitted row in either revision |
| `dedea434` | `xo800\|LR4\|pos\|g-16.00\|d+0.000` | `[]` | `null` | `[]` | same point is still the min-raw row, now **REFUSED** by the sparse-window tokens; it was never in `admissible_rows` |
| `6db07e17` | `xo800\|LR4\|pos\|g-15.00\|d+0.000` | `[]` | `null` (new v2) | `[]` | same |

No case "previously passed and now refuses" at the ranking level — **no v1 or v2 study ever had a
non-empty `admissible_rows`**. What changed is the *interpretation* of the reported best point: v1
printed a min-ripple winner with no raw-support gate; v2 prints `best=no admissible best point,
winner=none` and keeps the min-raw row in `gain_edge` as a labelled diagnostic. The v1 files are
untouched (mtimes still `2026-12-01 01:19`, i.e. before this session; the replay only ever writes
under its `--out` directory).

---

## 6. No-write proof

- Both replays used `--out <temp>`; `system_runs/system/crossover_study_2026-11-30/` mtimes are
  still `2026-12-01 20:31` (v2 files) and `2026-12-01 01:19` (v1 files, `case_refusals.json`,
  `pairing_funnel.*`, synthetic fixture).
- `system_runs/` is git-ignored (`.gitignore:42: system_runs/`), so `git status` cannot show it;
  the mtime + hash evidence above is the check that was used.
- No file under `runs/` was opened for writing; the asset/census scripts are `np.load`/`zip` reads
  only.

---

## 7. What this replay does and does not license

**Licensed:** the v2 corrected metrics are reproducible on HEAD 238f8b9d for the three stored cases,
bit-for-bit; the sparse-window refusal is enforced; no case has an admissible row; the reported
directivity/seat/ripple numbers belong to a synthetic-driver approximation over 500–2300 Hz.

**Not licensed:** any ranking of the two installs, any crossover optimum, any absolute SPL, any
"driver A is better" claim, and any use of `6db07e17`/`dedea434` as a result (they are studied but
930/930 refused). The two 21-node installs are the only cases with a resolved XO window, and both
FAIL the null detector at the vertical ±30° probe.

---

## Appendix A — comparison script (verbatim, `wp0_compare.py`)

```python
import json, math
from pathlib import Path

STORED = Path(r"C:\Users\hunte\Hrns\hornlab-search\system_runs\system\crossover_study_2026-11-30")
REPLAY = Path(r"C:\Users\hunte\AppData\Local\Temp\opencode\wp0_replay3")
CASES = ["98b4310e", "7dee2536", "dedea434"]

def load(p):
    return json.load(open(p, encoding="utf-8"))

def walk_diff(a, b, path=""):
    """yield (path, a, b) for scalar leaves that differ beyond 1e-9 relative"""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a:
                yield (f"{path}/{k}", "<absent>", b[k])
            elif k not in b:
                yield (f"{path}/{k}", a[k], "<absent>")
            else:
                yield from walk_diff(a[k], b[k], f"{path}/{k}")
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            yield (f"{path}[len]", len(a), len(b))
        for i, (x, y) in enumerate(zip(a, b)):
            yield from walk_diff(x, y, f"{path}[{i}]")
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if a != b:
            if isinstance(a, float) and isinstance(b, float):
                scale = max(abs(a), abs(b), 1e-12)
                if abs(a - b) <= 1e-9 * scale:
                    return
            yield (path, a, b)
    elif a != b:
        yield (path, a, b)

for case in CASES:
    s = load(STORED / f"crossover_study_v2_case-{case}.json")
    r = load(REPLAY / f"crossover_study_v2_case-{case}.json")
    diffs = list(walk_diff(s, r, ""))
    print(case, "full-json leaf diffs:", len(diffs))
```

Replacing `REPLAY` with `...\wp0_replay` (replay A) yields exactly three diffs per case, all in
`validity.comparison_point` (§3.1).
