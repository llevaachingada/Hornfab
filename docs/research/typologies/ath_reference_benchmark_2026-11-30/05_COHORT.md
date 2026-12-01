# WP2a — frozen comparison cohort

CPU only. Built from stored artefacts with `tools/ath_benchmark/cohort.py`; nothing was solved,
overwritten or rescored in place. Artefacts: `cohort/cohort.csv`, `cohort/cohort.json`,
`cohort/cohort_audit.json`.

## Selection rule (stated before looking at J)

Include a stored design only if **all** hold:

1. `objective_version = 11` (no J ranking across objective versions);
2. brief identity `room_landscape_80x50_700_hf1440_v11cd` — the 36 mm / HF1440 / 600×480×480 /
   350–8000 Hz home brief;
3. the stored row is on the **screen** grid (18 frequencies, 8 kHz identity);
4. the design is one of the ATH-family native comparators (`ath_core_petal`, `ath_tritonia_v9`,
   `ext_throat_hvlaw`, `osse_morph`) or the two references `crowe_x_osse_cd` (FAV-001) and
   `dt_parent_E6`;
5. both the `cd11` and `cd11c` generations are kept where they exist, because they are different
   designs, not duplicates.

Excluded and why: `favL__2in_*`, `favP1__split_2in` (hf2in brief, different driver/throat);
`compact400_*` (compact400 brief and envelope); `photo_*` (900 Hz brief); `cd11v__*` verify rows
(29-frequency verify grid — different solve identity, see `06_J_COMPARISON.md`); all v4/v7/v9/v10
runs; every rolled/TwinRay/Tritonia design whose stored response sits under a different brief.

## The cohort (10 designs)

| # | design | run | mesh / solve | dofs | J |
|---|---|---|---|---|---|
| 1 | `cd11c__crowe_x_osse_cd` (FAV-001) | `20261120T084006Z-screen-fc4e18` | `8e78…` / `ca3243f60c10` | 4487 | 4.9965 |
| 2 | `cd11c__ath_tritonia_v9` | `20261120T081227Z-screen-05f20b` | `8e78…` | 6310 | 7.3278 |
| 3 | `cd11__ath_tritonia_v9` | `20261120T061413Z-screen-5ad3a1` | `8e78…` | 4850 | 7.4140 |
| 4 | `cd11__ath_core_petal` | `20261120T063822Z-screen-a5a822` | `8e78…` | 3598 | 7.6525 |
| 5 | `cd11c__ath_core_petal` | `20261120T090536Z-screen-6e83a9` | `8e78…` | 3367 | 7.6847 |
| 6 | `cd11__osse_morph` | `20261120T055336Z-screen-e23136` | `8e78…` | 3337 | 7.9246 |
| 7 | `dt_parent_E6` | `20261130T204547Z-screen-8dd0dc` | `3391…` / `93bc48bb05ff` | 4583 | 7.9750 |
| 8 | `cd11c__ext_throat_hvlaw` | `20261120T075520Z-screen-a342b2` | `8e78…` | 2902 | 9.0522 |
| 9 | `cd11__ext_throat_hvlaw` | `20261120T060710Z-screen-6d6b36` | `8e78…` | 3237 | 9.6178 |
| 10 | `cd11c__osse_morph` | `20261120T074140Z-screen-a65a29` | `8e78…` | 3020 | 11.9653 |

Every row: 18 frequencies, v11, same brief string.

## Reuse verdicts (from the corpus scan)

- **Exact response+cache reuse exists** for FAV-001 (`4140768780f0`, cache key
  `4140768780f0-8e78…-ca3243f60c10`, `cached=true` in `20261120T2221Z`-style follow-up runs and
  in the `037ca6` run) and for `ath_core_petal 2683984c802c` (6 runs on the same key, three
  `cached=true`) and `ext_throat_hvlaw e85cdd7c61f6`/`abcf98283c52`.
- **No exact reuse** for the other cohort rows: the E6 replay parent, both `ath_tritonia_v9`
  designs, the two `ath_core_petal` rows in this cohort, and every TwinRay landscape design are
  single-run keys.
- A new P1 solve is therefore only avoidable where an exact key exists; the rest need a solve.

## Data quality notes (do not overclaim)

- The corpus is large (1,403 run dirs, 1,147 with `designs/`, 55,076 design dirs with
  `response.npz`; zero metrics-only designs).
- 1,698 design-mesh-solve keys are shared across runs with one brief identity; 408 are shared
  across different briefs. A shared key under a different brief is **not** reuse for this cohort.
- `design.json` for older OSSE runs carries no `rows.type`/generator block; the family label is
  `OSSE` and the resolved config in `run.json` is authoritative. This does not affect the cohort,
  which uses only stored J and terms.
- Mesh hashes were taken as identities; the `.msh` bytes were not re-hashed in this pass.
