# Historical installed-identity exposure — bounded read-only inventory (2026-12-14)

Answers the five questions of the independent-audit follow-up (P0-C) on the canonical checkout at
HEAD `f0e4ab1c` plus the reviewed working tree. CPU only: no solve, no GPU, no cache write, no
mutation. Reproduce with

```powershell
$env:HORNLAB_GPU_LOCK='refuse'
.venv\Scripts\python.exe -B docs/evidence/identity_exposure_2026-12-14/scripts/inventory.py
```

Raw output: [`data/identity_exposure.txt`](data/identity_exposure.txt) and
[`data/identity_exposure.json`](data/identity_exposure.json).

## Verdict

**No stored installed field in this checkout is AFFECTED by the two audited defects, and no
installed run is exposed to the reverse legacy-v2 collision.** The installed v2 cache is
*ambiguous by record* — a v2 entry cannot prove its driver exit — but every run that is known to
have produced or consumed it is configured on the legacy 18 mm / 2 deg exit, so no alternate-exit
result can have shared that identity here. The two collision rows in the senior audit's
`cache_collision_rows.csv` are **standalone horn caches from October** (12.7/5 vs 17/9), a different
subsystem that was adjudicated separately; they are not installed speaker cases.

## 1. Stored installed fields and their own grids — VERIFIED

| Root | Cases with fields | Field vector agrees with its record (count, `grid_id`, pressure axis) |
|---|---|---|
| `system_runs/**/cases` | 66 (all `g51_*`) | 66 / 66 |
| `cache/speaker_cases/**` (v2) | 72 | 72 / 72 |
| `runs/**/speaker_cases/**` | none exist | — |

No persisted field was written on a different frequency vector than its record declares. The
51-under-28 defect found by the audit was reproducible at the *writer* boundary (`_solve_and_store`
had no vector check) but did **not** contaminate any stored installed field: the guard was removed,
not the data written wrong, because every installed solve in the record was requested on the grid it
returned.

## 2. Score records — 72 v2, 0 v3, all AMBIGUOUS by record

`cache/speaker_cases/bdf59a55d7cc45ef/*/score.json` — 72 records, schema
`hornlab-speaker-fitness-cache-v2`, no `physical_identity`, no producer manifest, no driver-exit
record. Classification **AMBIGUOUS** means exactly what it says: the bytes cannot prove which exit
produced them. It is not a finding of contamination.

## 3. Were any of them produced at a non-legacy exit? — no evidence of any

Every search run in `runs/**` that recorded `speaker_cache` rows is `search.fitness: speaker_v1`
with a resolved brief driver exit of **18.0 mm / 2.0 deg** (the legacy exit). That includes the two
live Queue 2 runs and every smoke and campaign run that touched the installed cache:

```text
20261215T003310Z-screen-101fcc        exits=[('18.0','2.0')]  hits=1  rows=31
20261215T014956Z-screen-076ee0        exits=[('18.0','2.0')]  hits=0  rows=14
20261214T183530Z-screen-1e4445        exits=[('18.0','2.0')]  hits=17 rows=28
20261214T190024Z-screen-906dba        exits=[('18.0','2.0')]  hits=28 rows=28
20261212T054310Z-screen-75010c        exits=[('18.0','2.0')]  hits=0  rows=8
20261212T123200Z-screen-a734ae        exits=[('18.0','2.0')]  hits=0  rows=18
20261212T161357Z-screen-a5a42b        exits=[('18.0','2.0')]  hits=0  rows=15
smoke_speaker_v1d_failed_..._123520Z  exits=[('18.0','2.0')]  hits=0  rows=17
```

No installed run in the record used an alternate exit. The audit's reverse-collision reproducer was
constructed from a fixture.

## 4. Did recent selections depend on an incompatible cache hit? — no

The 46 `speaker_cache: "hit"` rows belong to those runs; their designs' requested exit is the legacy
exit that the v2 producers used. The 17- and 28-hit replays are the S3 replay proofs the campaign
relies on. No selection, comparison or promotion in the record consumed an alternate-exit field.
The live Queue 2 rows are legacy-exit requests served from a legacy-exit cache.

## 5. Is the frozen campaign runtime exposed? — structurally yes, practically not

`hornlab-runtime-rev6d` contains neither `physical_identity` in `speaker_fitness.py` nor
`driver_exit` in `MeshSpec`: it is the pre-fix cache. Its two queued configs (`spk12h_7b8c`,
`spk12l_0523`) resolve to the legacy exit. It therefore cannot be hit by an alternate-exit request
*as configured*, and it cannot write a v3 identity. The risk is a future non-legacy exit run on that
runtime; new non-legacy work must use a runtime built from this commit (rev6e).

## Consequences for the repair

- The automatic refusal of v2 reuse (`speaker_terms_for`, 2026-12-14) costs re-solves only for
  genuinely new requests; it does not invalidate the 72 stored fields, which stay readable and are
  imported explicitly through `installed_session.historical_field_record`.
- No cohort is invalidated, no historical solve is repeated, and no recomputation list is needed
  for decision-relevant cases. The minimal recomputation set is **empty** on this evidence.
- If a future audit finds a run whose brief used a non-legacy exit before the fix, that run's
  `speaker_cache: "hit"` rows must be reclassified; the scanner above reproduces the check in one
  command.
