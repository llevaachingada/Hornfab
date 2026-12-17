# Phase 1.4 - `beak_v1` identity investigation (D-03)

Run: `runs/20261126T023830Z-screen-8991b8` (config `iwar_beak_pm5`). 318 dataset records:

| parent rows digest | rows |
|---|---|
| `d6fb8c3a1154be44…` | 200 |
| `3ce85c423949e196…` | 100 |
| none (no parent digest) | 18 |

Strict-intake path measured: `hornlab_search.design.generated.design_from_recipe` (the path
`bo/data.build_native_training_set` and the census use), config
`examples/typologies/cd_pm5const_2026-11-25/iwar_beak_pm5.yaml`.
Read-only probes: `docs/evidence/closeout_2026-12-10/probes/beak_probe.py`,
`beak_diff.py`, `beak_census_probe.py` (run from the repo root).

## Recorded vs re-materialised (10 rows per group, real bytes)

```text
== parent d6fb8c3a1154be44  rows 200
   shard:row             x      recorded  re-materialised
  0106:317    de3916b8b992  24f2c40a1687  REFUSED GeneratorRecipeError: re-materialised design hash f9dfc149df7c != recorded 24f2c40a1687
  0106:318    5bdd06e57db4  fee607ea9dec  REFUSED GeneratorRecipeError: re-materialised design hash ce91720b2918 != recorded fee607ea9dec
  0106:319    897e6ca9b932  e6ec31e51221  REFUSED GeneratorRecipeError: re-materialised design hash 0b785b450d06 != recorded e6ec31e51221
  0106:320    cbb6844e0411  d2a5b025211a  REFUSED GeneratorRecipeError: re-materialised design hash cd187ede1b66 != recorded d2a5b025211a
  0106:321    0fb5db52b161  1d9379b6deb7  REFUSED GeneratorRecipeError: re-materialised design hash 6fa5b7a2b604 != recorded 1d9379b6deb7
  0106:322    837908a902dd  da401caee219  REFUSED GeneratorRecipeError: re-materialised design hash a140e6b54ea9 != recorded da401caee219
  0106:323    62ad2eb5e640  b843c1c14148  REFUSED GeneratorRecipeError: re-materialised design hash 5fd103a8ba21 != recorded b843c1c14148
  0106:324    dc6c47f1490e  7b4b278a2c11  REFUSED GeneratorRecipeError: re-materialised design hash 28558620135e != recorded 7b4b278a2c11
  0106:325    cdb5862d84d9  ff8b2dda2e72  REFUSED GeneratorRecipeError: re-materialised design hash c3fa47bbb9bd != recorded ff8b2dda2e72
  0106:326    cb110e337539  d6e24c627ff3  REFUSED GeneratorRecipeError: re-materialised design hash 014e3aa0dc87 != recorded d6e24c627ff3

== parent 3ce85c423949e196  rows 100
   shard:row             x      recorded  re-materialised
  0101:201    de3916b8b992  b0ef6e6d3ba3  REFUSED GeneratorRecipeError: re-materialised design hash f9dfc149df7c != recorded b0ef6e6d3ba3
  0101:203    5bdd06e57db4  7720273774f6  REFUSED GeneratorRecipeError: re-materialised design hash ce91720b2918 != recorded 7720273774f6
  0101:204    897e6ca9b932  20b9abecabb9  REFUSED GeneratorRecipeError: re-materialised design hash 0b785b450d06 != recorded 20b9abecabb9
  0101:205    cbb6844e0411  6e4c63b7c23b  REFUSED GeneratorRecipeError: re-materialised design hash cd187ede1b66 != recorded 6e4c63b7c23b
  0101:206    0fb5db52b161  ac2cb662ff1a  REFUSED GeneratorRecipeError: re-materialised design hash 6fa5b7a2b604 != recorded ac2cb662ff1a
  0101:208    837908a902dd  5b46cfe69266  REFUSED GeneratorRecipeError: re-materialised design hash a140e6b54ea9 != recorded 5b46cfe69266
  0101:209    62ad2eb5e640  bb60deba24e2  REFUSED GeneratorRecipeError: re-materialised design hash 5fd103a8ba21 != recorded bb60deba24e2
  0101:210    dc6c47f1490e  301ec1fa87e0  REFUSED GeneratorRecipeError: re-materialised design hash 28558620135e != recorded 301ec1fa87e0
  0101:211    cdb5862d84d9  d0c977e92d4f  REFUSED GeneratorRecipeError: re-materialised design hash c3fa47bbb9bd != recorded d0c977e92d4f
  0101:212    cb110e337539  fb1787206b11  REFUSED GeneratorRecipeError: re-materialised design hash 014e3aa0dc87 != recorded fb1787206b11
```

(x = sha256 of the stored `params.grid.knobs`, first 12 hex.)

## Collapse test (D-03 predicate 1) - NOT a collapse

```text
== collapse test (whole run)
rows 318  distinct x 201  distinct rebuilt hashes 200  materialize errors {'GeneratorError': 18}
rebuilt hashes reached by >1 distinct x: 0
```

Distinct row parameters re-materialise to distinct designs. No rebuilt hash is reached by more than
one distinct `x`. The two rows the 2026-12-09 note flagged (`s0101:r0201` and `s0106:r0317`, both
`x = de3916b8b992`) share their knob vector; they differ only in the recorded parent digest, and
rebuilding both through today's wrapper gives the same `f9dfc149df7c`. That is the wrapper digest,
not dropped row parameters.

## Diff of the hash-input dicts (D-03 predicate 3)

```text
=== 0106:317 recorded=24f2c40a1687 family=FREEFORM
spec == space.gen: True
knob keys == seed_knobs: True (13 vs 13)
rebuilt hash: f9dfc149df7c
param leaf differences: 1
  diff: ('params.grid.rows.parent_rows.implementation_sha256',
         'd6fb8c3a1154be443ddde791e381e3280ae67cecb7675b757cb5c7dfc1355ea1',
         '3c0e0079b926fcf4cebccc890a2bbf6c4fe4780c92a7a1b69b1b68cbd96e03e3')

=== 0101:201 recorded=b0ef6e6d3ba3 family=FREEFORM
spec == space.gen: True
knob keys == seed_knobs: True (13 vs 13)
rebuilt hash: f9dfc149df7c
param leaf differences: 1
  diff: ('params.grid.rows.parent_rows.implementation_sha256',
         '3ce85c423949e196a6abf7b5da29360fe7aac8baffed0c4c3d94b4405fb19607',
         '3c0e0079b926fcf4cebccc890a2bbf6c4fe4780c92a7a1b69b1b68cbd96e03e3')
```

The only recorded-vs-rebuilt difference in both groups is the wrapper field
`params.grid.rows.parent_rows.implementation_sha256`: the historical `d6fb8c…` / `3ce85c…` parent
digest versus today's accepted `3c0e…`. Geometry parameters, knobs and brief are identical.

The 18 rows with no parent digest also fail before hashing (`generator recipe does not materialise a
legal horn`: rim-beak order / envelope), consistent with the 2026-12-09 census qualification.

## Outcome (D-03)

**Typed refusal `beak_v1_identity_drift`.** `beak_v1_identity_drift` is the documentary label for
this outcome; the operative refusals in the tree are the strict-intake `GeneratorRecipeError` and the
closed BO surface (`_load_pool`). The predicates decide it:

1. Collapse test: failed to find a collapse (201 distinct `x` -> 200 distinct rebuilt hashes; 0
   collapsed). There is no dropped-row-parameter reconstruction bug to repair, so predicate 1's
   repair is not triggered.
2. Rows stay distinct but mismatch, and the only hash-input difference is a wrapper identity field
   whose value is the historical parent implementation digest. Reproducing the recorded hash would
   require rewriting that field in the rebuilt params, i.e. redefining stored identity - forbidden
   by D-03 ("Never redefine `design_hash`") and D-02.
3. C admission therefore stays closed on this cohort; the `_load_pool` text is unchanged against
   the D-02 baseline `a0d75877` (its generated-rows surface refusal predates that commit), so this
   investigation neither opened nor closed that path. This cohort is not
   used. Nothing was allow-listed, no threshold was lowered and no design hash was redefined.

Note for the owner (also in `NOTES_FOR_SENIOR.md`): `3ce85c…` is the allow-listed digest, so the
100-row group's *geometry* is expected to rebuild byte-identically; only the digest label in the
stored params differs. A deliberate intake rule that carries the recorded wrapper block through the
recipe rebuild would reproduce the recorded hashes, but it would be a new identity rule and is not
taken here.
