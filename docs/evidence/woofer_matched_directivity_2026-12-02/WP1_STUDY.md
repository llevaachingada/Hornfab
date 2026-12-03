# WP1 — CPU study result: does `E_slope` add discrimination beyond `E_level`?

Executed 2026-12-02 on HEAD `238f8b9d`, pinned Explorer generation `20261202T041828Z-9eea76d0b9`.
Protocol fixed before the run: `WP1_STUDY_PROTOCOL.md`. Read-only over `response.npz`; no solve,
no BEM, no mesher, no Boundary Lab, no objective change.

Artifacts (all reproducible from the commands below):

| file | content |
|---|---|
| `census_support.py` / `wp0_cohort_census.json` | frequency-support census (WP0) |
| `tools/analysis/woofer_match_study.py` | study runner (read-only over the archive) |
| `wp1_study_level.json` | ±1/3-octave level cohort, 4 `fc`, 2 drivers, H/V angle sets |
| `wp1_study_slope.json` | ±1/2-octave slope cohort, same grid |
| `wp1_summary.py`, `wp1_significance.py`, `wp1_empirical_sigma.py` | the three analyses quoted below |

## 1. Commands and measured runtime

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
.venv/Scripts/python.exe -B tools/analysis/woofer_match_study.py --half 0.3333333333333333 --min-freqs 3 --out docs/evidence/woofer_matched_directivity_2026-12-02/wp1_study_level.json
# exit 0;  candidates after grid prefilter: 325 (1.95s);  runtime 73.448 s;  output 4,865,587 bytes
.venv/Scripts/python.exe -B tools/analysis/woofer_match_study.py --half 0.5 --min-freqs 5 --out docs/evidence/woofer_matched_directivity_2026-12-02/wp1_study_slope.json
# exit 0;  candidates after grid prefilter: 123 (2.43s);  runtime 28.144 s;  output 1,802,894 bytes
```

Both runs are single-process, deterministic, and read each `response.npz` once. Duplicates of the
same `design_hash` are collapsed to one occurrence (repeats inflate ranks); folded `dup_of` rows and
`physical_id_conflict` rows are excluded. Rankings are computed **within** a
`(distance_m, source_motion, angle_convention)` cohort; no cohort is pooled.

Unique horns surviving: **325** at ±1/3 octave (129 at 10 m, 154 at 2 m normal, 42 at 2 m axial) and
**123** at ±1/2 octave (79 / 2 / 42). **All three** slope cohorts are below the protocol's 100-row
floor at 900 Hz, and the four `fc` disagree in sign on H — the protocol's own indeterminate trigger
is therefore met twice over, before any judgement about the metric is made.

## 2. Level cohort (±1/3 octave, ≥3 stored samples)

### 2.1 Refusal ledger

`wp1_refusals.py` (writes `wp1_refusals.json`) counts, per cohort and `fc`, how many cases keep a
level and a slope value and how many are refused for band support:

| study | cohort | fc | level H/V | slope H/V | band-refused |
|---|---|---:|---:|---:|---:|
| level | 10 m normal | 800/900/1000/1100 | 129/129 | 129/129 | 0 |
| level | 2 m axial | 800/900/1000/1100 | 42/42 | 42/42 | 0 |
| level | 2 m normal | 800 | 2/2 | 2/2 | **152** |
| level | 2 m normal | 900 | 154/154 | 154/154 | 0 |
| level | 2 m normal | 1000 | 2/2 | 2/2 | **152** |
| level | 2 m normal | 1100 | 154/154 | 154/154 | 0 |
| slope | 10 m normal | 800/900/1000/1100 | 79/79 | 79/79 | 0 |
| slope | 2 m axial | 800 | 42/42 | 42/42 | 0 |
| slope | 2 m axial | 900/1000/1100 | 0/0 | 0/0 | **42** |

Two structural facts follow. First, **eligibility is per-`fc`, not per-horn**: the same 500–5500 Hz
grid can hold 3 samples at 900 Hz and 2 at 1000 Hz, so a cohort size quoted for one `fc` is not a
cohort size for the next. Second, the dense-capable 2 m cohorts are effectively **single-`fc`
cohorts**; only the 10 m normal cohort supports all four `fc`, which is why its ρ table is the one
that can be read as a trend.

| statistic (50–100 groups) | value |
|---|---|
| Spearman `E_level_uniform` vs `E_level_weighted` | min 0.955, **median 0.998**, max 1.000 |
| median `E_level` (uniform) | 1.784 dB |
| median `E_slope` | 1.464 dB/oct (computed on 3-point fits; see §3 caveat) |

**Finding L1 — the direction/frequency weighting rule is not a ranking lever here.** Uniform and
interval/log-trapezoid weights agree at ρ ≥ 0.955 everywhere and 0.998 typically. Any future
argument for a weighted objective must come from physics, not from an archive rank change.

## 3. Slope cohort (±1/2 octave, ≥5 stored samples)

`E_slope` is a 5-point least-squares `dD/dlog2(f)` per angle. Gap bound derived from the stored grid
(`max(0.35, 1.05 × largest in-band gap)`), per the adjudication N5 rule; a fixed 0.25-octave bound
would refuse the whole archive (stored max gaps 0.314–0.364 octave).

| cohort | plane/set | driver | n | ρ(L,S) at 800/900/1000/1100 | sign-stable |
|---|---|---|---|---|---|
| 10 m normal | H ±30 | 10PR320 | 79 | 0.42, −0.23, 0.07, 0.63 | no |
| 10 m normal | H ±30 | 12PR300 | 79 | 0.16, −0.29, −0.11, 0.38 | no |
| 10 m normal | H ±60 | 10PR320 | 79 | −0.11, −0.05, 0.28, 0.28 | no |
| 10 m normal | V ±15 | 10PR320 | 79 | 0.71, 0.75, 0.88, 0.87 | yes |
| 10 m normal | V ±30 | 12PR300 | 79 | 0.72, 0.67, 0.47, 0.40 | yes |
| 10 m normal | V ±60 | 12PR300 | 79 | 0.74, 0.57, 0.30, 0.21 | yes |
| 2 m axial | V ±15/±30 | both | 42 | 0.99 at 800 only (other `fc` unsupported) | n/a |

Aggregate: ρ(L,S) min −0.292, **median 0.646**, max 0.994; top-10 overlap **median 0.30**. So the
two metrics are *not* the same ranking — the protocol's "no incremental value" condition (ρ ≥ 0.95
on ≥90 % of the cohort) is **not** met.

But the differences are fragile. Two uncertainty models were applied to the pairs that meet the
protocol's positive criterion (`|ΔE_level| < 1 dB`, `|ΔE_slope| > 0.5 dB/oct`, slope order stable
across all four `fc`):

| noise model | result |
|---|---|
| fit residual / span (optimistic) | median significance 4.2–18.7σ — i.e. the fits themselves are smooth |
| **case's own across-`fc` slope spread** (self-calibrating, stricter) | median significance **1.03–5.10σ**; e.g. 12PR300 V ±60: only **5 of 927** pairs reach 2σ; 10PR320 H ±60: 312 of 813 |

The across-`fc` sigma is the honest model: the same stored samples re-weighted by a 100 Hz band
shift already move `E_slope` by as much as the "reversal" being claimed.

## 4. Pre-declared verdict

The protocol's three rules can co-fire, so the order applied is stated here: **(1)** if a declared
cohort is below the support floor (<100), the result cannot be promoted regardless of any pair hit;
**(2)** a positive pair must survive the case's own across-band sigma. With 79/2/42 horns the floor
rule applies, and the pair differences mostly do not survive the sigma test. The verdict is therefore
**indeterminate**, not positive.

**Indeterminate — do not introduce a production objective.**

* `E_slope` is not redundant with `E_level` (median ρ 0.65, top-10 overlap 0.30): it measures a
  different property of the pattern.
* It is not demonstrated to add *predictive* discrimination: the sign of ρ is unstable across `fc`
  on H, and on V a large fraction of candidate pair differences fall inside the band-shift sigma.
* The archive cannot settle the question further: 123 unique dense horns, level-only magnitudes, no
  enclosure, no crossover sum. More CPU rankings on this archive would manufacture confidence.

Retain `E_slope` as a **diagnostic** on named cases (it is stable and cheap), and let WP3 decide
whether it predicts the installed/crossover outcome. That is the only experiment that can.

**Do not** promote `E_slope` into a weighted objective, a hard cutoff, or a brief term. The
adjudication's §3 is unchanged: no new production weighted objective now.

## 5. Scoped validation

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
.venv/Scripts/python.exe -m pytest tests/system/test_angular_match.py -q -p no:cacheprovider
```
`17 passed`, exit 0 (lane C). Independent parent check of the legacy parity claim on a real archived
response (`H` and `V`, 4 `fc`, ±1/2 and ±1/3 octave): `sqrt(legacy e_shape_db2) == E_level` exactly
in all accepted rows, and both refuse together at ±1/3 octave where only 2 samples exist.
