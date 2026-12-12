# Phase 1.6 - cohort labelling (D-11, R-05)

Window: runs whose `run.json` `started_utc` is in 2026-12-09T20:00Z .. 2026-12-10T23:59Z.
Source: read-only `scratch/closeout_code_2026-12-10/cohorts_probe.py` and a digest probe over the
first rows of `search.ndjson` (no dataset write, no solve).

```text
runs parsed: 130 (unreadable: 0)
== hornlab_search sha 118fae69341f  runs 102
== hornlab_search sha 0d1e30f6e393  runs 17
== hornlab_search sha a0d758777eea  runs 8
== hornlab_search sha 23ccca8b6078  runs 3
```

| `lib_shas.hornlab_search` | runs | rows_bb digest seen in a first-rows sample | status |
|---|---|---|---|
| `118fae69341f` | 102 | `3c0e0079b926...` | **non-poolable** (D-11) |
| `0d1e30f6e393` | 17 | `3c0e0079b926...` | **non-poolable** (D-11) |
| `23ccca8b6078` | 3 | none in the sampled rows (dimple/x-waist/roll configs; generator rows are `parent_spec` / `parent_grid` / `fav008_roll_v2`) | **non-poolable** (D-11: optimised-grid state, rows_bb digest `e339...`) |
| `a0d758777eea` | 8 | `3c0e0079b926...` | **not named by D-11**; same rows digest as HEAD, so geometry-identical, but a distinct library SHA. Use only with an explicit same-digest provenance check (R-05); never pool silently. |

Rule applied (D-11 and R-05): `23ccca8b`, `0d1e30f6` and `118fae69` rows are **never** pooled into
any rows-family statistic with each other or with other cohorts. A rows-family statistic names the
`hornlab_search` SHA and the generator digest of every contributing run. The digest column above is a
first-rows sample (up to the first 40 rows of one run per group), not a distribution; it is
consistent with the labels but the definitive check is `provenance.json` from now on. The `a0d75877`
group is listed because it falls in the window; it is not a poolable label.

The 3 `23ccca8b` runs are `20261210T031103Z-screen-a40838` (home_extension_dimple),
`20261210T034712Z-screen-b81d1d` (home_extension_xwaist) and `20261210T041749Z-screen-89b33a`
(home_extension_roll); their configs do not use `rows_bb_v1` in the sampled rows, so the D-11 label
is a cohort decision, not a claim that these three rows are rows-family rows.

Starting from this pass, every new run also carries `provenance.json` (Q2, D-11), so the generator
tree hash and family digest are recorded per start/resume instead of inferred from `lib_shas`.
