# Four-case cohort closure (R3.1) — 2026-12-14

Scores the four solved installed cases that sit outside the 33-case
`campaign_home_2026-12-11_epw8` cohort with the **existing** reconcile and guarded rules, closing
the 33/37 gap Claude reported. CPU only; no solve, no GPU, no modification of any case.

The four cases are `system_runs/home_next_2026-12-09_epw8/cases/{HOME-A,HOME-B}__{10in,12in}`. Their
`freqs_hz` vector is element-wise equal to the 51-point control grid (`g51_a7aba877`) of
`7432736f593c__12in`, checked before any scoring, so the comparison is numerically matched.

## Reproduction

```powershell
$env:OMP_NUM_THREADS='1'; $env:OPENBLAS_NUM_THREADS='1'; $env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'; $env:VECLIB_MAXIMUM_THREADS='1'; $env:HORNLAB_GPU_LOCK='refuse'
.venv\Scripts\python.exe -B docs/evidence/cohort_closure_2026-12-14/scripts/cohort4.py
```

`scripts/cohort4.py` **imports** `docs/evidence/reference_speaker_2026-12-14/scripts/{modes,
reconcile,guarded}.py` as modules and rebinds each module's own `CASES` global; no rule, band,
tolerance, delay step, gain or crossover list is re-implemented or edited (those files are the
acoustics lane's). Outputs: [`data/cohort4_reconcile.csv`](data/cohort4_reconcile.csv),
[`data/cohort4_guarded.csv`](data/cohort4_guarded.csv),
[`data/cohort4_summary.txt`](data/cohort4_summary.txt).

## Result (verbatim from `cohort4_summary.txt`)

- All four vectors match the control: `all_four_matched=True`.
- Four rules at every crossover, 4/4 feasible at 800–1100 Hz; at 1200 Hz `frozen_L`/`window` find 3
  admissible settings.
- Guarded rule at 900 Hz: the two **10-inch** cases pass (`HOME-A__10in` L 2.979, `HOME-B__10in`
  3.038, both LR4, drop 5.86/5.72 dB), the two **12-inch** cases fail (no admissible setting that
  also meets the guarded SYS-18 drop). Same direction as the 33-case cohort: the smaller box is the
  one that meets the guarded rule at 900 Hz on this evidence.

This is a **relative research reading on stored ideal-drive fields**, not a preference or product
result, and it adds no new threshold.
