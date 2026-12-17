# Archive-preview pilot — 12 then 24 explicit observations (2026-12-14)

Scope: a **new, reproducible CPU-only pilot** of `hornlab_search.system.portfolio.preview_archive`
on the current freestanding placement profile. It supersedes the obsolete historical counts
(12 → 280/140, 24 → 464/136/17, input SHA `b512f00a…`) and **does not verify them**: those runs
retained no ordered observation list, so they cannot be replayed (see
`docs/handoffs/SYSTEM_OPEN_ITEMS_EXECUTION_REAUDIT_2026-12-14.md` §P1).

Machine/interpreter: `C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe`, Python 3.12.10,
Windows, branch `task/rev55-sci-2026-12-11`. No solver, mesher, GPU, stage or package action was
used (`limits.gpu_or_solves_used: false` in both receipts); thread caps `OMP/OPENBLAS/MKL/NUMEXPR/
VECLIB=1`, `HORNLAB_GPU_LOCK=refuse`, `HORNLAB_BL_REAL_TESTS=0`.

Status: **both invocations exit 0**, `status: "OK"`, `input_binding.status: "OK"` — no input byte
changed between the start and the end of either run (407 files hashed twice per run).

Evidence files in this directory:

| file | sha256 | bytes |
|---|---|---|
| `pilot_12.json.gz` | `a9dcdfb325221de40e246e2a273d39d03c2685acedb0980627db0ed94bc7683f` | 647,595 |
| `pilot_24.json.gz` | `ef9d18e2bdf1362fc935c0446e81509e95834a37f61042db7ef457018fbaed35` | 1,238,050 |
| `reproduced/pilot_12.json.gz` (pinned, final bytes) | `47c239ad1c209c0ad4aafe2f3168fcfa22c98eab2bb329c6beaeba4fe781c231` | 648,313 |
| `reproduced/pilot_24.json.gz` (pinned, final bytes) | `f73f47df60c765962ab17f313d9771a5158f3120af0a1f21921c1c5f67a8b343` | 1,239,081 |
| `run_12.stdout.txt` (UTF-16LE, first run only) | `0746b2e0401dd4f2097be9014d39534780261e103964e4a0f2aaae7713d768cb` | 9,422 |
| `run_24.stdout.txt` (UTF-16LE, first run only) | `0494260ca77806080b4ac78eaec473dce56122ade799d6f6fa1defa9dfcb1a4e` | 12,554 |
| runner `tools/system/archive_pilot_2026_12_14.py` | `c49047d19706e95f9a46cafb825c61f4321adaf6e721d25b9fcd9ff1bc564d1c` | 50,869 |

The uncompressed receipts are retained compressed because they exceed the repository's 10 MB
generated-file guard (`tools/agent/git_gate.py`, restored to its HEAD value of 10 MiB after an
uncommitted 100 MiB loosening was found). The uncompressed files are local-only at
`scratch/archive_pilot_2026-12-14/` (gitignored): `pilot_12.json` 10,363,184 bytes
`b5a4cde4a06bca9f5225216737dde6818dd5e12bab550923092436214aed2653`; `pilot_24.json` 20,482,553
bytes `60aad865bc24518883ab1c14947c69dd32e29706c99bdc520c5b785d0a6e7d0f`; the reproduced raw
receipts are at `scratch/archive_reproduced_2026-12-14/` (10,366,600 bytes
`96bd749dfb91b0696aad3a72867502e30c3f4e0ff673498dfac9bf4a8b8ffed4` and 20,487,394 bytes
`0d882f2d6081a98c6cad4ba5c3e7083799edf47ba9da9e48117abf7a6f49fb69`). Decompress with
`[System.IO.Compression.GZipStream]` before re-parsing. The two stdout captures are from the first
run at `b5bdeea5` and are kept only as provenance; the receipts that count are the `*.json.gz`
files, regenerated at `080be154` (see the addendum).

The stdout captures are UTF-16LE because PowerShell `*>` writes UTF-16; decode before grepping:
`[System.IO.File]::ReadAllText($p,[System.Text.Encoding]::Unicode)`. Every number below is
traceable to `pilot_12.json` / `pilot_24.json` (field paths are named) or to the quoted, decoded
stdout blocks.

## 1. Invocations (verbatim, decoded)

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"
$env:HORNLAB_GPU_LOCK="refuse"; $env:HORNLAB_BL_REAL_TESTS="0"
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 12 `
  --head b5bdeea51888cfb0af2a6b48cc1938920dc33a39 --branch task/rev55-sci-2026-12-11
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 24 `
  --head b5bdeea51888cfb0af2a6b48cc1938920dc33a39 --branch task/rev55-sci-2026-12-11
```

Exits and wall time (measured by the invoking shell):

```
exit=0 wall_s=34.9     # --observations 12
exit=0 wall_s=49.6     # --observations 24
```

`run_12.stdout.txt` lines 1–53 of 206 (the printed summary starts at line 1; the `timings`,
`wall_clock` and `written` tail is elided; nothing inside the quoted lines is elided):

```
{
 "bytes": 10363214,
 "checks": {
  "damaged_checkpoint_refused": "PASS",
  "foreign_checkpoint_refused": "PASS",
  "front_bruteforce_full_group_candidates": "NOT TESTED",
  "front_nondominated_vs_bruteforce": "PASS",
  "front_routine_vs_bruteforce": "PASS",
  "front_subset_of_singleton_fronts": "PASS",
  "incremental_interrupted": "PASS",
  "malformed_checkpoint_refused": "PASS",
  "oneshot_vs_incremental": "PASS",
  "order_permutation": "PASS",
  "pair_count_additivity": "PASS",
  "placement_profile_from_body": "PASS",
  "recipe_and_catalog_frozen": "PASS",
  "singleton_payload_parity": "PASS",
  "stale_checkpoint_ignored": "PASS"
 },
 "counts": {
  "duplicate_observations": 0,
  "evidence": 12,
  "front_assemblies_seen_in_evidence": 234,
  "front_rows": 654,
  "front_rows_attributed_to_strata": 654,
  "groups": 16,
  "groups_empty_front": 0,
  "observations_submitted": 12,
  "pairs": 4410,
  "pairs_le_front": 0,
  "refused": 0,
  "unique_assembly_ids_in_evidence": 1260,
  "unique_assembly_ids_on_fronts": 234
 },
 "evaluator_core": {
  "end": {
   "hornlab_search/system/portfolio.py": "4049c598e11fb49efc4e06ff039e809a0af895203d76e217d2e9b21432dbf6ae",
   "hornlab_search/system/preview_identity.py": "c763dff0280b85c4eaa56e2530a7b2391995f261525df92349f73e9838caa03d"
  },
  "note": "portfolio.py owns the pilot and preview_identity.py owns the observation digest; both changed after the pilot brief was written, so their exact bytes are recorded here",
  "start": {
   "hornlab_search/system/portfolio.py": "4049c598e11fb49efc4e06ff039e809a0af895203d76e217d2e9b21432dbf6ae",
   "hornlab_search/system/preview_identity.py": "c763dff0280b85c4eaa56e2530a7b2391995f261525df92349f73e9838caa03d"
  }
 },
 "input_binding": {
  "changed": [],
  "files_hashed": 407,
  "status": "OK"
 },
 "output_sha256": "b5cb6dca28b3d668535d322284e7ddabfdfecd0b3701ea41f96ed8b8368cc266",
 "sha256": "0d895b89ad7adb41a299e43762b5c4e793b1f7a8675af739cf1af0d81d778ba4",
 "status": "OK",
```

`run_24.stdout.txt` lines 20–53 of 306 (lines 1–19, the `bytes`/`checks` head of the same printed
summary, are elided; the `timings` tail after line 53 is elided too):

```
 "counts": {
  "duplicate_observations": 0,
  "evidence": 24,
  "front_assemblies_seen_in_evidence": 377,
  "front_rows": 968,
  "front_rows_attributed_to_strata": 968,
  "groups": 20,
  "groups_empty_front": 0,
  "observations_submitted": 24,
  "pairs": 8946,
  "pairs_le_front": 0,
  "refused": 0,
  "unique_assembly_ids_in_evidence": 2772,
  "unique_assembly_ids_on_fronts": 377
 },
 "evaluator_core": {
  "end": {
   "hornlab_search/system/portfolio.py": "4049c598e11fb49efc4e06ff039e809a0af895203d76e217d2e9b21432dbf6ae",
   "hornlab_search/system/preview_identity.py": "c763dff0280b85c4eaa56e2530a7b2391995f261525df92349f73e9838caa03d"
  },
  "note": "portfolio.py owns the pilot and preview_identity.py owns the observation digest; both changed after the pilot brief was written, so their exact bytes are recorded here",
  "start": {
   "hornlab_search/system/portfolio.py": "4049c598e11fb49efc4e06ff039e809a0af895203d76e217d2e9b21432dbf6ae",
   "hornlab_search/system/preview_identity.py": "c763dff0280b85c4eaa56e2530a7b2391995f261525df92349f73e9838caa03d"
  }
 },
 "input_binding": {
  "changed": [],
  "files_hashed": 407,
  "status": "OK"
 },
 "output_sha256": "2490e87bce4458da4fc77663f062ab51a1cf1aab19e29277d55ae5d0b5643b1d",
 "sha256": "21bed825886ce6a95f5b4a4c437eedbf3937712f6b453401fb8f81e0817ed567",
 "status": "OK",
```

`run_24.stdout.txt` lines 297–304 (last block of the file; line 305 is the closing `}`):

```
 "wall_clock": {
  "elapsed_s": 48.291,
  "end_epoch_s": 1797251823.472,
  "end_local": "2026-12-14T07:37:03-0500",
  "start_epoch_s": 1797251775.181,
  "start_local": "2026-12-14T07:36:15-0500"
 },
 "written": "C:\\Users\\hunte\\Hrns\\hornlab-search\\docs\\evidence\\archive_pilot_2026-12-14\\pilot_24.json"
```

Run 12 wall clock (`pilot_12.json:wall_clock`): `2026-12-14T07:35:27-0500` → `07:36:00-0500`,
33.515 s.

## 2. HEAD / branch

The runner never invokes git; it reads `.git/HEAD` and the referenced ref file, and cross-checks the
declared values:

| | value |
|---|---|
| declared (CLI) | `080be154149b8d…`, branch `task/rev55-sci-2026-12-11` |
| ref read at run 12 start (`pilot_12.json:head`) | `080be154149b8d…`, same branch |
| ref read at run 24 start (`pilot_24.json:head`) | `080be154149b8d…`, same branch |
| wall clock (`wall_clock`) | `2026-12-14T08:19:13-0500` – `2026-12-14T08:21:16-0500` |

This table describes the **regenerated** receipts. The original run was made at `b5bdeea5`; between
the two, other lanes committed (the branch ref advanced to `080be154`). The decisive check is that
the 407-file digest set of run 12 equals that of run 24 — comparing
`pilot_12.json:input_binding.start` with `pilot_24.json:input_binding.start` gives **0 differing
files**, and both runs give the same `recipe_sha256` and `driver_catalog_digest`. The two runs
therefore used byte-identical evaluator inputs, even though the commit pointer moved.

Modules the evaluator imports whose working-tree bytes are hashed in every receipt (full set =
407 files in `source_files` + `input_binding.start`):

| module | sha256 |
|---|---|
| `hornlab_search/system/portfolio.py` | `4049c598e11fb49efc4e06ff039e809a0af895203d76e217d2e9b21432dbf6ae` |
| `hornlab_search/system/preview_identity.py` | `c763dff0280b85c4eaa56e2530a7b2391995f261525df92349f73e9838caa03d` |
| `hornlab_search/system/fixed_preview.py` | `908a6627c52c80a99cd62af34056c50278840cffe7cb8937ea1f5b3abaf8570e` |
| `hornlab_search/system/placement/contract.py` | `7bd9226003d6769a748378e378ed3203115bb8ecca0782f8d6ce97b67fe8f38b` |
| `hornlab_search/system/placement/preview.py` | `3a966e7a1ddb7319b1bca8451cb1481920379e3e575ca242f7e6841ab3328b58` |
| `hornlab_search/system/bass_reference.py` | `1a27ce40595d7367d615c67e6b0e1a81d56983e6a88eab5d69e956cdaefedb40` |
| `hornlab_search/system/horn_assets.py` | `550c97eeb690be04cb8e5486e72d03030ca432b5b198b8493b3315375ed6e4e3` |
| `hornlab_search/search/nsga.py` | `f0b23b73f905a11bbf9c6c5e30dc626c66199d0e414573809521f473f197200b` |

`hornlab_search/bo/pareto.py` is **not** imported: its `nondominated()` accepts exactly two
columns, so the 4-axis brute-force oracle in the runner is a check oracle written for this evidence
(it is not a reducer; the front itself comes from `portfolio._preview_front`).

Dirty-vs-HEAD status is **not** queried (lane rule: no git). Recording full working-tree bytes is a
superset of "sha256 of every dirty imported module": `placement/contract.py`,
`placement/{preview,feasibility,frontier}.py`, `fixed_preview.py` and `bass_reference.py` are the
files the 2026-12-14 re-audit declares new/modified in this live tree; their hashes are in the table
and in `source_files`.

## 3. Matched inputs (identical in both receipts)

| input | value | field |
|---|---|---|
| spec bytes | `examples/systems/two_way_80x50_700_research.yaml`, sha256 `afd1c19921a890976ea47221721eab873c3078bb03a05e894f05ab98e8c830e4` | `spec.sha256` |
| parsed spec digest | `ids.digest(asdict(parse_system_spec_dict(spec)))` — `b0ee53e63941a556…` | `spec.parsed_digest` |
| recipe digest (evaluator code, incl. uncommitted bytes) | `7489d5758ef48c481c7b8b70efe7ae41713ebee86adc0229eddb707e52a53020` | `request.recipe_sha256` |
| driver catalogue digest | `fdc3639d370defbec8bb0a5bff46fcf3f25fc50f520a450edb1e0dcbaf43cd46` | `request.driver_catalog_digest` |
| driver ids (19) | `bc_10ndl64, bc_10nw76, bc_12mh32, bc_12ndl88, bc_12pe32, eighteensound_10nmb420, eighteensound_10nmba520, eighteensound_10nw650, eighteensound_10nw750, faitalpro_10pr300, faitalpro_10pr320, faitalpro_10pr330, faitalpro_10rs430, faitalpro_12pr300, faitalpro_12pr310, faitalpro_12pr320, purifi_ptt10_0x04_nab_01, purifi_ptt10_0x08_nab_01, sbacoustics_satori_wo24p_8` | `request.driver_ids` |
| `limit` (quick samples per driver) | `8` | `request.limit` |
| `batch_size` | `3` | `request.batch_size` |
| placement profile passed explicitly | `freestanding` | `request.placement_profile_declared` |
| profile echoed by every preview body | `["freestanding"]` | `request.placement_profile_from_body` |
| placement policy id used | `geometry_first_placement_freestanding_v1` | `request.placement_policy_id` |
| selection policy | `select_diverse_assets(k=24)` round-robin over `(family, brief[:40])`, `design_hash` deduplicated; eligible = loadable quality (`MAGNITUDE_ONLY`/`EXACT_COMPLEX`) with `p_balloon` and a non-degenerate axis; `N-4` stratified designs + 1 `duplicate_occurrence` pair + 1 `distinct_response` pair | `request.selection_policy` |
| seeding | `deterministic-no-rng` | `request.seed` |

The profile is passed as an explicit argument on **every** call and then verified against the
preview body: `placement_profile_from_body == ["freestanding"]` and
`placement_policy_id == ["geometry_first_placement_freestanding_v1"]`
(`checks.placement_profile_from_body: PASS`). The policy id is read from
`hornlab_search.system.placement.contract.FREESTANDING_POLICY_ID`, not from a literal.

Inventory window: `scan_limit = 200` newest run directories (bounded; *no full archive sweep*).
`runs_scanned 200`, `design_dirs_scanned 2151`, `assets_total 2107`, loadable `2102`, ineligible `5`
(`GEOMETRY_ONLY`), `duplicates_collapsed 29`, `skipped_dirs 15`. Eligible buckets:
`FREEFORM|compact355_80x50_xo900_c12_v1 402`, `FREEFORM|home_80x50_xo900_w400_steady_study_2026- 12`,
`FREEFORM|home_two_way_80x50_xo900_w500_steady 1603`,
`FREEFORM|home_two_way_80x60_xo900_w500_hf16k_diag 5`,
`FREEFORM|home_two_way_80x60_xo900_w500_steady_202 73`,
`FREEFORM|room_landscape_80x50_900_hf1440_v11cd 6`, `OSSE|compact355_80x50_xo900_c12_v1 1`
(`inventory.buckets`).

## 4. Explicit observation lists with resolved `observation_digest`

Run ids are relative to `runs/` (the separator is `/`, as `preview_identity.exact_asset` requires).
All 12 / 24 resolved, **0 refusals** (`refused: []`, `refused: []`).

### N = 12 (`pilot_12.json:observations`)

| # | role | run | design | asset_id | observation_digest |
|---|---|---|---|---|---|
| 1 | stratified | `20261212T033943Z-screen-e1d1be` | `11f1bdb1a69f` | `00ff9046742e3ead` | `7271745cef0549392c827b6e4c9c63b5766eaefd7b4dc1286af180b872b05790` |
| 2 | stratified | `20261211T014352Z-screen-2709d2` | `17c48dc2e794` | `18faeb552bac87f9` | `554bc37c3b019ee45f6ddc42e1816eb70b559846c1ab173285a300540cf89bb7` |
| 3 | stratified | `20261211T144842Z-screen-f95f7c` | `4f15e8770079` | `00379746a459dc2f` | `6a31bce60c9e32af252d9aa5b20e2112b8f3269859327b74318ec8d39dd9baeb` |
| 4 | stratified | `20261212T172843Z-screen-825a8b` | `50bf62d4083f` | `0198ea574be73100` | `c7e070a82a1eb6f785bd4fb549174510e61ab3a809e95bd74a6a8551b924b9c1` |
| 5 | stratified | `20261211T170618Z-screen-464c09` | `a9bf0b9c6dce` | `01df41295f536b1d` | `11995631ea1b57ac5c72bfe55d83218b06e244ccb0e0437f2dee2359802c036d` |
| 6 | stratified | `20261214T063854Z-screen-9a2a34` | `608eef092639` | `c8ec501755e0640d` | `88e13e6b1ef5f48def0f8f593588ec634d037d78d91ac3d0648503d340b5064f` |
| 7 | stratified | `20261212T033943Z-screen-e1d1be` | `7c13a5ba8f33` | `01b57b09a4dbdca4` | `4b088d3135821fde36274b0ad987f8639d1615a5a10ad44dfc9cca9888c52b37` |
| 8 | stratified | `20261211T014902Z-screen-5e0490` | `b1a2c5d0e204` | `1ef42e11556d2961` | `c679667bedcf08ce487cecc580da619dfaf66a7eca1f661ccae5e796a8fc918d` |
| 9 | duplicate_occurrence | `20261211T003653Z-screen-b5551e` | `d6dc50ebc53d` | `006b2b0bed286171` | `4dbd8fcb557e1448994261d12c0861ea542b55d6565fb447c28a128592c0bb0f` |
| 10 | duplicate_occurrence | `20261211T011003Z-screen-24eb2d` | `d6dc50ebc53d` | `006b2b0bed286171` | `1e4fbb5bfcd7c9a0c6d79c743cce781d5d09b3fa53f02d6ba3fae897ece91ed1` |
| 11 | distinct_response | `20261214T043434Z-screen-1a726e` | `cc2df68522be` | `2e5c710755f1675a` | `f7098127eb48f7b32c8a9a9c60487ccd75cb26aae044f9e977b49a3e7dd83f26` |
| 12 | distinct_response | `20261212T180241Z-screen-be6e11` | `cc2df68522be` | `70596d3c97ddad4d` | `d6ff40905657dd90fdd3a4f2d43b8ced9bce01a06070efae9671bd7de6499c21` |

Stratification: the seven `(family, brief_id)` buckets are all represented — rows 1–8 cover six
buckets at round-robin depth 1–2 and row 11 supplies
`home_two_way_80x60_xo900_w500_hf16k_diag_2026-12-12` (the bucket that the `distinct_response` pick
sits in). Row 5 (`room_landscape…v11cd`) produced **no** group rows at `limit=8` and contributes 0
pairs; it is kept in the list rather than silently replaced.

### N = 24 (`pilot_24.json:observations`)

Rows 1–8 are identical to N = 12 rows 1–8; rows 9–20 are twelve further stratified designs; rows
21–24 are the same two pairs. The N = 12 observation set is a **subset** of the N = 24 set
(checked on `(run, design, asset_id, observation_digest)`: intersection 12, `A ⊆ B` true). Rows
9–20 (`run` / `design` / `asset_id` / digest prefix): `20261211T160728Z-screen-b0a825` /
`a9ecc7dd6b35` / `004c1f3362ca780d` / `ae9863fb…`, `20261214T044707Z-screen-d84303` /
`5f095340e0c5` / `6a21e90eab512f44` / `3a52b69c…`, `20261214T052102Z-screen-72a1d7` /
`ba8f82c51b23` / `05b5689b2b7f243f` / `121a60b8…`, `20261211T184649Z-verify-b052f9` /
`bb85eff1ba43` / `31c49eefed29ca5d` / `c3602371…`, `20261212T060645Z-screen-54599b` /
`4c5e064281a7` / `02288f6df6aadd9e` / `f60742fc…`, `20261211T013703Z-screen-65dd69` /
`95bcb68425e2` / `6872fc095bb37099` / `786af4d6…`, `20261214T044327Z-screen-f05c6d` /
`f65c06722ea2` / `72e1d89d9c6149e7` / `2a77423e…`, `20261212T172942Z-screen-317e28` /
`0be01b350509` / `06d8cee70ab01725` / `67f286d8…`, `20261211T170651Z-screen-19a994` /
`d1a31feec35f` / `6e0427a77c68ebf7` / `cbc6827e…`, `20261212T033943Z-screen-e1d1be` /
`4f69ce227938` / `0239ea14aa07f367` / `72418616…`, `20261211T014717Z-screen-23be51` /
`2870baf962da` / `707c9a7291fc1e12` / `6a9108ef…`, `20261210T161503Z-screen-30b1b7` /
`ef8c39787205` / `0075fe06721d6c67` / `3cb9c3da…`. Full 64-hex digests are in the JSON; the elided
suffixes are the only elision in this table.

### The two required duplicate cases (byte-level)

`duplicate_occurrence` — same `design_hash`, same `asset_id`, **two run paths**; identical
`response.npz`, distinct `status.json` (so the two observation digests differ):

```
20261211T003653Z-screen-b5551e  designs/d6dc50ebc53d
  response.npz 9e771f0dd90ade51d0683d8cb068ab84…  830386
  status.json  bd561d0f2d873390be58d6aeb56a443f…    2911
  mesh.msh     68cee2b33ffdfbd80851520aacab4584…  567263
  design.json  534fe2acea05991afe69223556910921…    3645
20261211T011003Z-screen-24eb2d  designs/d6dc50ebc53d
  response.npz 9e771f0dd90ade51d0683d8cb068ab84…  830386
  status.json  db2c50c6282270bbf70af636f340b304…    2233
  mesh.msh     68cee2b33ffdfbd80851520aacab4584…  567263
  design.json  534fe2acea05991afe69223556910921…    3645
identical response.npz True   identical mesh.msh True
```

`distinct_response` — same `design_hash` and same `mesh.msh` bytes, **different response bytes**:

```
20261214T043434Z-screen-1a726e  designs/cc2df68522be
  response.npz badb784dd4e2453e7e2c4bb61694892c…  660646
  mesh.msh     05878860131d9b29887ba34c0c1a195e… 1629873
20261212T180241Z-screen-be6e11  designs/cc2df68522be
  response.npz cd448fc9cd8ed50727adf04fe8d7595e…  557882
  mesh.msh     05878860131d9b29887ba34c0c1a195e… 1629873
identical response.npz False  identical mesh.msh True
```

Consequence for counts: `duplicate_observations = 0` in both runs. `preview_archive` keys evidence by
`observation_digest` (which binds the run path *and* the bytes), so the two run paths of one design
stay two observations; only an exact repeat of the same run/design would be collapsed.

## 5. Counts: 12 → 24, pairs vs unique assemblies

| quantity | N = 12 | N = 24 | field |
|---|---|---|---|
| observations submitted / resolved / refused | 12 / 12 / 0 | 24 / 24 / 0 | `counts` |
| `duplicate_observations` | 0 | 0 | `counts` |
| group keys | 16 | 20 | `counts.groups` |
| pairs (driver × crossover × box rows) | 4410 | 8946 | `counts.pairs` |
| front rows (sum over groups) | 654 | 968 | `counts.front_rows` |
| groups with an empty front | 0 | 0 | `counts.groups_empty_front` |
| groups with `front > pairs` | 0 | 0 | `counts.pairs_le_front` |
| unique `assembly_sha256` in evidence | 1260 | 2772 | `counts.unique_assembly_ids_in_evidence` |
| unique `assembly_sha256` on fronts | 234 | 377 | `counts.unique_assembly_ids_on_fronts` |
| front assemblies also present in evidence | 234 | 377 | `counts.front_assemblies_seen_in_evidence` |
| pairs per unique evidence assembly | 3.50 | 3.23 | derived |
| front rows per unique front assembly | 2.79 | 2.57 | derived |
| checkpoint entries (in memory) | 12 | 24 | `checkpoint.count` |

Pair rows are not independent assemblies: 4410 pair rows at N = 12 point at 1260 distinct
assemblies (3.5 rows per assembly) because one (driver, box) cell repeats across the crossover
groups. The front keeps 2.8 of those rows per distinct assembly, i.e. exact duplicates of an
assembly can appear on two fronts through different group keys.

Per-group detail (`front_per_group`; full 64-hex keys are in the JSON, 16-char prefixes here).
N = 12:

| group key prefix | pairs | front rows | unique front assemblies |
|---|---|---|---|
| `20fcb22568facd08` | 126 | 29 | 29 |
| `4450cb1fe9af87d6` | 126 | 29 | 29 |
| `4908528d0ada7c3a` | 126 | 29 | 29 |
| `0ccdd66ef30c082a` | 252 | 8 | 8 |
| `5b87979cf718d7ae` | 252 | 52 | 52 |
| `74eed5c7e7979955` | 252 | 29 | 29 |
| `9591e18fa21bc108` | 252 | 52 | 52 |
| `b424a1bf37e46579` | 252 | 12 | 12 |
| `dd4c1e2980c65663` | 252 | 26 | 26 |
| `fe3327135e2a55a0` | 252 | 60 | 60 |
| `0cb2df2cba22498e` | 378 | 59 | 59 |
| `9eb3de6d4a6a97b8` | 378 | 31 | 31 |
| `cadf014476ecf736` | 378 | 57 | 57 |
| `d7e27c3f89dc0ad5` | 378 | 59 | 59 |
| `d9be65612a38e3f4` | 378 | 39 | 35 |
| `e93d88380af0c7e9` | 378 | 83 | 57 |

N = 24 (the same sixteen keys plus four new ones; a group's `pairs` grows only when another listed
observation shares its key):

| group key prefix | pairs | front rows | unique front assemblies |
|---|---|---|---|
| `7eafb2a96a1d0331` | 126 | 31 | 31 |
| `922f16572a012316` | 126 | 31 | 31 |
| `9dec9f60e8c20863` | 126 | 31 | 31 |
| `d6e94eeedd2c1d27` | 126 | 31 | 31 |
| `20fcb22568facd08` | 378 | 29 | 29 |
| `4450cb1fe9af87d6` | 378 | 19 | 19 |
| `4908528d0ada7c3a` | 378 | 27 | 27 |
| `0ccdd66ef30c082a` | 504 | 21 | 21 |
| `5b87979cf718d7ae` | 504 | 68 | 68 |
| `74eed5c7e7979955` | 504 | 59 | 59 |
| `9591e18fa21bc108` | 504 | 52 | 52 |
| `b424a1bf37e46579` | 504 | 24 | 24 |
| `dd4c1e2980c65663` | 504 | 74 | 74 |
| `fe3327135e2a55a0` | 504 | 73 | 73 |
| `0cb2df2cba22498e` | 630 | 55 | 55 |
| `9eb3de6d4a6a97b8` | 630 | 58 | 58 |
| `cadf014476ecf736` | 630 | 55 | 55 |
| `d7e27c3f89dc0ad5` | 630 | 55 | 55 |
| `d9be65612a38e3f4` | 630 | 66 | 62 |
| `e93d88380af0c7e9` | 630 | 109 | 83 |

Two groups show front rows > unique assemblies at both sizes (`d9be65612a38e3f4` 39/35 → 66/62,
`e93d88380af0c7e9` 83/57 → 109/83): the same assembly reaches the front through two
`(run, design)` observations — the duplicate pair — at identical axes. That is a property of the
front, not a duplication error: `front` rows are per (observation, driver, crossover, box).

## 6. Fronts vs support strata

All 24 (and all 12) observations report the same support sources and windows, so the pilot has
**one** support stratum — no cross-stratum front comparison is possible with these assets:

| stratum | H source | V source | H window | V window | observations | groups | pairs | front rows |
|---|---|---|---|---|---|---|---|---|
| `3e1b5c5b04ec48eb` | `stored_spl_h_db` | `stored_spl_v_db` | ±30° | ±15° | 12 (N=12) / 24 (N=24) | 16 / 20 | 4410 / 8946 | 654 / 968 |

Fronts vs **selection** buckets (`strata.selection_buckets`), which is where the counts actually
differ:

| bucket (family \| brief[:40]) | obs 12→24 | groups 12→24 | pairs 12→24 | front rows 12→24 |
|---|---|---|---|---|
| `FREEFORM\|compact355_80x50_xo900_c12_v1` | 2 → 4 | 3 → 3 | 756 → 1512 | 90 → 165 |
| `FREEFORM\|home_80x50_xo900_w400_steady_study_2026-` | 2 → 4 | 3 → 3 | 756 → 1512 | 164 → 193 |
| `FREEFORM\|home_two_way_80x50_xo900_w500_steady` | 3 → 5 | 3 → 3 | 1134 → 1890 | 153 → 233 |
| `FREEFORM\|home_two_way_80x60_xo900_w500_hf16k_diag` | 1 → 3 | 3 → 3 | 378 → 1134 | 87 → 75 |
| `FREEFORM\|home_two_way_80x60_xo900_w500_steady_202` | 2 → 4 | 4 → 4 | 1008 → 2016 | 75 → 178 |
| `FREEFORM\|room_landscape_80x50_900_hf1440_v11cd` | 1 → 3 | 0 → 4 | 0 → 504 | 0 → 124 |
| `OSSE\|compact355_80x50_xo900_c12_v1` | 1 → 1 | 3 → 3 | 378 → 378 | 85 → 0 |

Two count facts that must not be read acoustically:

* the `OSSE` observation's rows **leave** the front when the FREEFORM rows join the same groups
  (85 → 0 front rows, pairs unchanged at 378). Strict dominance within a group is enough to remove
  a whole earlier stratum's front; this is a count, not a verdict about the horn.
* `home_two_way_80x60_xo900_w500_hf16k_diag` grows pairs 378 → 1134 while front rows fall 87 → 75.

Per-bucket rows are attributed through the `observation` field carried by every front row
(`front_rows_attributed_to_strata` equals `front_rows`, 654 and 968); bucket `pairs` are the exact
sum of the per-observation singleton runs, so the bucket table adds up to `counts.pairs`.

## 7. Checks

| check | N = 12 | N = 24 | evidence |
|---|---|---|---|
| `oneshot_vs_incremental` | PASS | PASS | output digest identical: `b5cb6dca…c266` / `2490e87b…3b1d` |
| `incremental_interrupted` (resume) | PASS | PASS | interrupted after batch 1 (`InterruptedError`), resumed with the same in-memory dict, 12/24 checkpoint entries |
| `order_permutation` (reversed list, canonicalised by observation digest) | PASS | PASS | permuted digest equals one-shot digest |
| `stale_checkpoint_ignored` (`limit` 8 → 9) | PASS | PASS | 12→24 / 24→48 entries, recomputed output equals a fresh run at `limit=9`: `9720605d…22a5` / `35a7a6ca…dfca` |
| `damaged_checkpoint_refused` | PASS | PASS | `ValueError: damaged archive checkpoint` |
| `malformed_checkpoint_refused` | PASS | PASS | `ValueError: malformed archive checkpoint` |
| `foreign_checkpoint_refused` (payload of another observation under this key) | PASS | PASS | `ValueError: damaged archive checkpoint` |
| `singleton_payload_parity` | PASS | PASS | each single-observation run reproduces its combined-run payload byte-identically |
| `pair_count_additivity` | PASS | PASS | Σ singleton pairs = combined pairs (4410 / 8946), no mismatched group |
| `front_subset_of_singleton_fronts` | PASS | PASS | every combined front row appears in a singleton front |
| `front_nondominated_vs_bruteforce` | PASS | PASS | 16/20 groups, 0 failures; each returned front has no dominated member |
| `front_routine_vs_bruteforce` | PASS | PASS | `_preview_front` == brute force per group (front + dominated copies + exact tie), and on a 522-row case that takes its divide-and-conquer path (expected front 2, got 2) |
| `recipe_and_catalog_frozen` | PASS | PASS | one recipe digest, one catalogue digest across all payloads |
| `placement_profile_from_body` | PASS | PASS | body profile `freestanding`, policy `geometry_first_placement_freestanding_v1` |
| `front_bruteforce_full_group_candidates` | **PASS** | **PASS** | 16/16 and 20/20 groups: every returned front is row-identical to `portfolio.bruteset_front` over that group's **own** candidate rows (`include_candidates=True`); 0 stray rows; fronts identical to the one-shot |
| `front_row_accounting` | PASS | PASS | rows vs distinct rows vs assemblies reconciled below |

`front_bruteforce_full_group_candidates` is now measured, not inferred: the oracle re-runs
`preview_archive(..., include_candidates=True)` on the same pinned observation list and compares each
group's front with `portfolio.bruteset_front` over the producer's own candidate rows
(4,410 and 8,946 rows respectively). The earlier "NOT TESTED" text was correct when it was written —
`include_candidates` did not exist yet — and is superseded by this measurement.

### Row accounting: rows, distinct rows and assemblies are three different numbers

| quantity | N = 12 | N = 24 | key |
|---|---|---|---|
| front rows (sum over groups) | 654 | 968 | one row per surviving candidate per group |
| distinct rows | 624 | 938 | `(driver, placement, hz, axes)` exactly; the reporting observation is **not** part of a candidate's identity |
| duplicate rows retained | 30 | 30 | same candidate reported by two observations; exact ties are mutually non-dominated and are kept, not silently pruned |
| distinct assemblies, global | 234 | 377 | `placement` = the box's `assembly_sha256` |
| distinct assemblies, sum over groups | 624 | 938 | the same assembly may appear in several groups |
| rows per distinct assembly | 2.795 | 2.568 | 654/234 and 968/377 |

So "654 / 968 front rows" and "234 / 377 unique assemblies" are both correct and describe different
things. A per-group front is *not* a set of unique assemblies: the same assembly can carry several
crossover rows, and two observations can report the same candidate. Every counted duplicate here is
an exact content duplicate, and all 30 arise from distinct observations.

## 8. Checkpoint identities

`checkpoint.entries` lists every in-memory chunk with `key`, `checksum`, `observation_sha256` and
the run it belongs to. Keys are stable across the two invocations because they bind
`["archive-preview-v1", recipe, observation_digest, fixed_spec, catalog, limit, placement_profile]`;
e.g. the same entry in both receipts:

```
key        066d493151bec994bfb5224b6aff9bffda97c9090db58e0853db9c4f672610c1
checksum   f45db3afaf9a47130de6e919054a2c649040f062c91b442cb816f4651913b95e
observation 20261212T180241Z-screen-be6e11
digest     d6ff40905657dd90fdd3a4f2d43b8ced9bce01a06070efae9671bd7de6499c21
```

12 / 24 entries respectively; the checkpoint is caller-owned and in memory only (no durable format
exists, and none was invented).

## 9. Budget

| | N = 12 | N = 24 |
|---|---|---|
| total wall (runner) | 33.4 s | 48.2 s |
| inventory (200 runs) | 11.8 s | 6.9 s |
| one-shot pilot | 4.19 s | 5.05 s |
| incremental resume | 2.36 s | 4.91 s |
| permutation | 2.63 s | 5.18 s |
| stale `limit+1` (+ fresh control) | 2.19 s (+2.19 s) | 5.41 s (+5.33 s) |
| per-observation singleton runs | 4.48 s | 8.59 s |
| peak working set | 201.8 MiB | 308.6 MiB |

Both runs stayed inside 15 CPU min and 4 GiB. One concurrent-writer retry path exists in the runner
(`concurrent_writer_retries: []` in both runs — no retry was needed); `preview_archive` raises
`archive inputs changed` if any recipe/catalog/observation byte moves mid-call, and the runner
re-runs the call once, recording the failed attempt in `timings`.

## 10. What this establishes, and what it does not

Established [measured]:

* `preview_archive` on the **freestanding** profile (`geometry_first_placement_freestanding_v1`,
  `limit=8`, `batch_size=3`, 19 drivers) reproduces its complete output byte-identically across a
  one-shot call, an interrupted + resumed call with caller-owned checkpoints, and the observations
  supplied in reversed order — at 12 and at 24 observations.
* A stale checkpoint keyed for `limit=8` is not reused at `limit=9`; damaged, malformed and
  foreign-keyed checkpoints are refused with the module's own messages.
* Per-group pair counts are exactly additive over single-observation runs, each observation's
  payload is identical in a 1-observation and a 24-observation call, and every front row also
  appears on a single-observation front.
* The 12-observation list is a subset of the 24-observation list, both contain the required
  duplicate occurrence and the required distinct-response case, and all seven `(family, brief_id)`
  buckets of the eligible inventory window are represented.
* The pilot's inputs (spec bytes, evaluator code via `recipe_sha256`, driver catalogue, placement
  policy, `limit`, `batch_size`, observation digests) are recorded and did not change during either
  run.
* **The reported front is the complete Pareto set of its group.** `include_candidates=True` exposes
  the exact candidate rows each front was computed from, and every group's front equals
  `portfolio.bruteset_front` over those rows (16/16 at N=12, 20/20 at N=24), with zero front rows
  outside the group's candidates and fronts identical to the one-shot call.
* **The population is reproducible from the retained receipts.** `--from-receipt` re-loads the exact
  run/design/asset list and its observation digests. At N=12 the regenerated receipt has the same
  `output_sha256` (`96fa5cbf…c14e`) as the source receipt; at N=24 all 20 groups, 8,946 pairs, 968
  front rows and 377 assemblies are identical, but one observation's identity digest changed because
  another lane rewrote `runs/20261211T160728Z-screen-b0a825/run.json` (08:56:46) and `config.yaml`
  (08:22:58) after the receipt; its design/mesh/response bytes were untouched and **no design-level
  file of any pinned observation changed**. The drift is recorded in `pinned_drift`, never hidden,
  and `--accept-observation-drift` is required to proceed.

Not established — do not claim any of these:

* **No acoustic result.** Nothing here is a win, ranking, coverage result or preference. The axes
  (`max(H,V) dB²`, vertical spacing mm, F3 Hz, footprint mm²) are screening numbers from stored
  magnitude data at `screen_only` fidelity; the fronts are within a group key only, and rows from
  different group keys or from `OSSE`/`FREEFORM` families are not comparable.
* **No installed-use authorization**, no phase/crossover/coverage claim, no claim that any pose is
  buildable. Support, clearance, excursion and port status stay UNPROVEN; the freestanding profile
  removes 2-D overlap refusal, it does not prove 3-D clearance or mechanical support.
* **One support stratum only** (`stored_spl_h_db`/`stored_spl_v_db`, ±30°/±15°). Fronts vs support
  strata is therefore a single row; nothing is established about fronts across different support
  bases.
* **No claim about the synthetic fixture pilot.** `docs/evidence/freestanding_archive_pilot_2026-12-14/`
  is a two-asset synthetic fixture that checks identity and reproducibility of the freestanding
  profile; it is not this population and none of its counts belong here.
* The historical counts (`12 → 280/140`, `24 → 464/136/17`, input SHA `b512f00a…`) are **not**
  reproduced or verified here.

## 11. Why the historical counts are not reproducible on the current profile

Three independent reasons, recorded so nobody hunts for them again:

1. **No retained ordered input.** The historical runs did not persist the observation list, and
   `preview_archive` keys nothing by input order; two different input lists can produce identical
   summaries. This receipt fixes the list explicitly (with digests) — that is the whole point of a
   new pilot.
2. **Different placement policy.** The pilot passes `geometry_first_placement_freestanding_v1`
   explicitly. The profile string is part of the checkpoint key (`[…, limit, placement_profile]`)
   and of every payload (`placement_profile`, `placement_policy_id`), so a checkpoint or body
   produced under the legacy flush policy (`geometry_first_placement_v1`) is a *different* identity.
   The freestanding profile also admits poses the flush policy refuses (forward mouth without a
   forced flush, no forced rear extent inside the cabinet), so box/pose counts — and therefore
   pairs, unique assemblies and front rows — change by construction, not by tuning.
3. **Different spec bytes.** This pilot hashes the spec it used
   (`afd1c199…c830e4`) and passes exactly those parsed bytes; the historical runs did not record
   which spec text (or which driver list, `limit` or inventory window) produced their counts, and
   the current spec is uncommitted work in progress (comments were edited for the freestanding
   profile).

Consequently the numbers in §5–§6 are a **new** baseline for this profile and this spec, not a
repair of the old ones.

## 12. Reproduce

```powershell
# same shell, same env block as §1
# a fresh selection from the current inventory window (new population, new counts)
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 12
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 24

# exact reproduction of the retained population (the form used for the receipts)
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 12 `
  --from-receipt docs/evidence/archive_pilot_2026-12-14/pilot_12.json.gz --out scratch/repro
.venv\Scripts\python.exe tools/system/archive_pilot_2026_12_14.py --observations 24 `
  --from-receipt docs/evidence/archive_pilot_2026-12-14/pilot_24.json.gz `
  --accept-observation-drift --out scratch/repro
```

`--from-receipt` pins the exact `run`/`design`/`asset_id` list, rejects any observation whose stored
bytes no longer hash to the recorded `observation_digest`, and records the pinned receipt’s SHA-256
in the new receipt. It never silently accepts a different byte set: `--accept-observation-drift` is
required and writes every drifted observation (with the files written after the source receipt) into
`pinned_drift`. Without it, a drifting observation stops the run. A *fresh* selection is a different
population: after the 08:19–08:21 receipts the inventory grew from 2,107 to 2,148 assets, and the
same deterministic selection then chose four different observations (25 groups, 808 front rows).

Defaults: `--scan-limit 200`, `--limit 8`, `--batch-size 3`, `--placement-profile freestanding`,
out dir `docs/evidence/archive_pilot_2026-12-14`. The runner refuses to start unless all five thread
caps are `1`, `HORNLAB_GPU_LOCK=refuse` and `HORNLAB_BL_REAL_TESTS=0`, and it writes
`status: "INVALID: inputs changed during the run"` with both digest sets (exit 1, partial output
kept) if any of the 407 hashed files moves between start and end.

Re-running on a *different* inventory window, spec or policy will change `pairs`, `groups` and the
fronts; the receipt records every input needed to tell whether that happened.

## Addendum: re-run at HEAD 080be154 (2026-12-14 08:19-08:21)

After the Lead B surface-predicate and Pareto changes, the pilot was re-run at HEAD `080be154` with
the same explicit observation lists. Both receipts reproduce exactly: 12 -> 16 groups / 4,410 pairs /
654 front rows; 24 -> 20 groups / 8,946 pairs / 968 front rows; refused 0; order permutation PASS.
The evaluator digest set is byte-identical to the original run, so these are the same numbers, not a
second population. The `portfolio.py` digest quoted earlier in this document is the pilot-time value;
the current file digest is the one recorded in `pilot_12.json` and `pilot_24.json` (Lead B's change
added `include_candidates`/`bruteset_front` and does not alter the default receipt shape).

## Addendum 2: pinned reproduction and the candidate oracle (re-taken 2026-12-14 14:27-14:28)

The §7 oracle is now measured and the population is reproducibly pinned. Two things changed since
the 08:19–08:21 receipts:

1. **The oracle exists.** `preview_archive(include_candidates=True)` exposes the exact rows each front
   was built from, so the harness no longer needs its own reducer. On the pinned inputs every group
   matches `portfolio.bruteset_front`: **16/16 (N=12, 4,410 candidate rows) and 20/20 (N=24, 8,946
   candidate rows), 0 mismatched groups, 0 stray front rows, fronts identical to the one-shot.**
2. **The inventory moved.** Between 08:21 and 12:43 the window grew from 2,107 to 2,148 assets
   (new campaign runs), so a fresh `--observations 12` selection is a **different population** (25
   groups / 808 front rows). Reproduction therefore uses `--from-receipt`, not re-selection.

Reproduced receipts (`reproduced/pilot_*.json.gz`, pinned, re-taken at the final bytes - HEAD `080be154`, `portfolio.py` `c1b3b564…`, runner `c49047d1…`):

| | N = 12 | N = 24 |
|---|---|---|
| pinned source receipt sha256 | `b5a4cde4…` | `60aad865…` |
| groups / pairs | 16 / 4,410 | 20 / 8,946 |
| front rows / distinct rows / duplicates | 654 / 624 / 30 | 968 / 938 / 30 |
| distinct assemblies (global) | 234 | 377 |
| `output_sha256` vs source receipt | **identical** (`96fa5cbf…c14e`) | differs (`b5412c06…` vs `38f01742…`) |
| pinned observation drift | 0 | 1, recorded |
| oracle / accounting / all other checks | PASS | PASS |

These were re-taken after the discovery-wrapper changes (bounded scan/input validation, shared
deadline, selection-vs-evaluation digest check) at `portfolio.py c1b3b564…`. The N=12
`output_sha256` is **still** `96fa5cbf…c14e`, so those changes did not touch the evaluator; N=24
keeps the same accepted one-observation drift and the same 20 fronts. The receipts therefore carry
the final evaluator bytes, not a stale `portfolio.py` digest.

The N=24 `output_sha256` difference is explained, not concealed: another lane rewrote
`runs/20261211T160728Z-screen-b0a825/run.json` (08:56:46) and `config.yaml` (08:22:58) after the
receipt. The observation digest covers run metadata, so it moved; the **20 group fronts are
row-identical** to the source receipt (same placements, drivers, crossovers, axes and observations),
and no design/mesh/response file of any pinned observation changed (all 12/11 mtimes). The new
receipt carries the old and new digests and the two rewritten files in `pinned_drift`.

**Two different claims, kept separate.** N=12 is an **exact replay**: the regenerated receipt has
the same `output_sha256` as the source. N=24 is **front agreement under one accepted input
change**: counts, group keys and every front row agree, but the receipt hash differs because one
observation digest moved and was explicitly accepted with `--accept-observation-drift`. N=24 is not
a byte-identical replay and must not be cited as one; neither result is an acoustic ranking.
