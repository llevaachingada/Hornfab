# WP0 — archived frequency support census (parent, 2026-12-02)

**Scope:** read-only census of the pinned Explorer generation. No response was re-solved, no
snapshot rebuilt, no source file changed. This answers one gate question from
`docs/handoffs/HORN_WOOFER_MATCHED_DIRECTIVITY_PLAN_2026-12-02.md` §5 WP0/WP1: *how many archived
occurrences can actually carry a level metric and a slope metric on a declared band?*

Pinned generation: `20261202T041828Z-9eea76d0b9` (`runs/explorer/snapshot-*.json.gz` +
`*.curves.npz`, the generation the Explorer currently loads). HEAD `238f8b9d`, branch
`hornfab-all-2026-11-18`.

## Command

```powershell
cd C:/Users/hunte/Hrns/hornlab-search
.venv/Scripts/python.exe -B docs/evidence/woofer_matched_directivity_2026-12-02/census_support.py
```

## Actual output (exit 0)

```
wrote docs\evidence\woofer_matched_directivity_2026-12-02\wp0_cohort_census.json (9077 bytes)
half_octaves_0.3333
  fc=  800 band=[634.96, 1007.937] >=3:   400 >=5:   20
  fc=  900 band=[714.33, 1133.929] >=3:   717 >=5:   20
  fc= 1000 band=[793.701, 1259.921] >=3:   400 >=5:   20
  fc= 1100 band=[873.071, 1385.913] >=3:   717 >=5:   20
half_octaves_0.5000
  fc=  800 band=[565.685, 1131.371] >=3: 56448 >=5:  324
  fc=  900 band=[636.396, 1272.792] >=3: 55023 >=5:  296
  fc= 1000 band=[707.107, 1414.214] >=3: 56448 >=5:  296
  fc= 1100 band=[777.817, 1555.635] >=3: 56694 >=5:  270
grids (max stored log-gap, oct):
  addf0f077f2f2e8f n= 18 rows= 24462 f=250-8000 maxgap=0.364
  1babb6e556c33276 n= 12 rows= 18697 f=500-5500 maxgap=0.314
  87305fdc552830ee n= 12 rows= 10466 f=500-8000 maxgap=0.364
  6a201e3d589a3593 n= 12 rows=  1671 f=500-7000 maxgap=0.346
  eeef19939d78bd19 n= 12 rows=   400 f=500-6500 maxgap=0.336
  a66d7f6279974e9d n= 12 rows=   307 f=500-4500 maxgap=0.288
```

Cohort totals from the same run (`wp0_cohort_census.json`): 65,405 occurrences / 56,767 rows with
stored curves / 22 distinct frequency grids. Distance cohorts are `2.0 m`, `10.0 m`, `8 m` (1 row)
and a real `no-distance` cohort (16,179 rows); no-distance rows are **not** 0 m and must never be
merged with a measured-distance cohort.

## Findings that change the plan

1. **The legacy ±1/3-octave screen is archive-starved.** With
   `compatibility.DEFAULT_OVERLAP_HALF_OCTAVES = 1/3` and `DEFAULT_MIN_BAND_FREQS = 3`, only
   **400–717 of 65,405** occurrences pass at all at 800/900/1000/1100 Hz. Deduplicated by design
   hash, that is **325 unique horns** (129 at 10 m, 196 at 2 m) that can be screened at 900 Hz. The
   existing `screen_xo_bands` call is therefore a screen over a few hundred horns, not an archive
   ranking. This is a support fact, not a code defect.
2. **The stored grids cannot satisfy a 0.25-octave max-gap rule.** The dominant grids have largest
   consecutive log-gaps of **0.314–0.364 octave** (measured above), matching the universal-scoring
   adjudication N5 diagnosis. Any corrected onset/slope rule must derive its gap bound from the
   stored grid (e.g. `1.5 x median(dlog2 f)`), or it will refuse nearly everything.
3. **Widening to ±1/2 octave is what makes a slope metric possible, and it is still thin.** At
   ±1/2 octave, 55,000+ rows have ≥3 samples (slope minimum) but only **270–324** have ≥5 samples
   (the preferred density). Of the ≥5 cohort at 900 Hz: 10 m FREEFORM 87, 10 m OSSE 94, 2 m
   FREEFORM 29, 2 m OSSE 14, 2 m R-OSSE 6, no-distance FREEFORM 1, no-distance OSSE 64.
   Consequence: an `E_slope` claim must be declared on a **±1/2-octave** band with an explicit
   ≥5-sample cohort, or it is a ≤324-row diagnostic.
4. **Cohort separation is mandatory, not a warning.** 2 m and 10 m rows are both dense-capable, so
   any study that pools them would mix finite-radius pressures. `R-OSSE`/`ICW` have no canonical
   J at this HEAD (adjudication N1) and must be ranked only inside their own 2 m cohort.

## Worked example on a real archived response

One real occurrence (`runs/20261013T053716Z-screen-d627d9/designs/8443a5763be5`,
asset `fd1326299ff5a671`, family OSSE, 2 m), read through the existing
`horn_assets.inventory_run` + `compatibility.extract_horn_fingerprints` + `shape_mismatch`
(code path unchanged):

```
H accepted True n_freqs 12 n_dirs 25 freqs [500.0, 621.8, 773.2, 961.6, 1195.8, 1487.1]
  H fc=800 half=0.333 accepted=False E2=None nf=2
      reason=('only 2 stored frequency sample(s) inside the candidate band [634.960, 1007.937] Hz (need >= 3); refused instead of interpolating or widening the band',)
  H fc=900 half=0.333 accepted=False E2=None nf=2
  H fc=800 half=0.500 accepted=True E2=1.5540690408934694 Erms=1.24662305485398 nf=3
  H fc=900 half=0.500 accepted=True E2=0.6400255966889534 Erms=0.8000159977706405 nf=3
  H fc=1000 half=0.500 accepted=True E2=0.6400255966889534 Erms=0.8000159977706405 nf=3
  H fc=1100 half=0.500 accepted=True E2=0.40039053403612673 Erms=0.6327642009754714 nf=3
```

Two consequences, both fatal to naive archive ranking:

* The **legacy default band refuses this row at every `fc`** (2 samples where 3 are required).
  The screen population is therefore not "the archive"; it is the dense subset.
* At ±1/2 octave, `fc=900` and `fc=1000` return the **identical** E² because the same three
  stored samples (773.2, 961.6, 1195.8 Hz) are the only ones inside both bands. A coarse grid
  cannot resolve one candidate crossover from the next; reporting both values as two pieces of
  evidence would be double-counting.

## Consequence for WP1

The WP1 study is run twice, declared in advance:

* **Level cohort (broad):** ±1/3 octave, ≥3 stored samples, uniform and log-trapezoid direction
  weights, H and V separately. Rank only within `(distance, source_motion, angle_convention)`.
* **Slope cohort (narrow):** ±1/2 octave, ≥5 stored samples, ≥3 points per local fit. Report the
  cohort count (270–324) as part of every result; no slope rank is quoted as an archive-wide rank.

No claim here about whether the metric is *predictive*; that is WP1's job and WP3's falsification.
