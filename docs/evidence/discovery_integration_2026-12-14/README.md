# Discovery integration - clean-checkout verification (2026-12-14)

Parent integration evidence for the discovery slice and the operator-workflow follow-up. Two clean
`git archive` checks on the production `.venv` (not the working tree):

- discovery chain at **`cf12ede2`**: `clean_*.txt` below;
- after the operator-workflow commit (`7d54d3c3`): `workflow_*.txt` below. The later docs commit
  changes no code.

## Commits in the chain (oldest first)

| commit | subject |
|---|---|
| `2209ee71` | feat(system): port-end models, coupled-terminal gate, crossover alignment and work audit - **contains the prerequisites** `horn_assets.py` (`run_aliases`), `bass_reference.py` (`rectangular_boxes`), `placement/preview.py`, `tests/system/test_rectangular_enclosure.py`, `tests/system/test_horn_assets.py` (alias test), `tests/system/placement/test_preview.py` |
| `afc6e975` | feat(system): deterministic archive cohort and read-only discovery API |
| `349c74f2` | feat(gui): fixed-horn preview routes and read-only archive discovery page |
| `934d4b70` | test(system): full-group Pareto oracle and row accounting for the archive pilot |
| `cf12ede2` | docs(evidence): fixed-preview and archive-discovery isolated UI receipts |

`2209ee71` is another integrator's mixed batch (it also carries installed-science code); it closed
the two HEAD inconsistencies the discovery handback missed: committed `gui/data_hw_new.py` calls
`InventoryResult.run_aliases` and committed `fixed_preview._enclosures` calls
`bass.rectangular_boxes`. The three discovery commits above contain no scoring, driver-cache or
installed-solver change.

## How the clean tree was built

```powershell
git archive --format=tar HEAD -o $env:TEMP\discovery_final_head.tar
mkdir $env:TEMP\discovery_final; tar -xf $env:TEMP\discovery_final_head.tar -C $env:TEMP\discovery_final
# populated real-run fixture (3.2 MB, a pinned pilot observation):
mkdir $env:TEMP\discovery_final\runs
Copy-Item -Recurse runs\20261211T014352Z-screen-2709d2 $env:TEMP\discovery_final\runs\
cd $env:TEMP\discovery_final
```

The committed root `conftest.py` installs the hash-locked `tests/fixtures/runs_minimal/` bundle on
pytest collection (26 small fixture run dirs); a fresh server without pytest sees only `2709d2`.

## Measured results

Focused set (13 modules; rules out machine-local `system_runs` cases): **188 passed, 3 skipped**
(`clean_focused_pytest.txt`). The 3 skips are the documented machine-local recorded cases.
`node tests/gui_hw_lifecycle.mjs` exit 0 (`clean_node_lifecycle.txt`).

The wider 23-module integrated gate on the clean tree fails only on machine-local data
(`system_runs/` absent: 9 `test_rev6_speaker_fitness` setup errors, 1 `test_rev6_speaker_score`,
1 `test_calibration`, 1 `placement/test_exact_clearance_v2`); no discovery failure. It is not a
clean-checkout gate without those data.

Isolated server (`--port 8798 --no-browser --root .`, production `.venv`), real HTTP:

```text
GET  /api/hw/assets           -> 200 assets 17 sample_runs ['runs/20261211T014352Z-screen-2709d2']
GET  /api/hw/spec-defaults    -> 200 examples/systems/two_way_80x50_700_research.yaml
GET  /api/hw/specs            -> 200 0
POST /api/hw/fixed-asset      -> 200 18faeb552bac87f9
POST /api/hw/fixed-preview    -> 200 drivers=19
POST /api/hw/archive-discovery (cohort, fixture bundle + real run)
                              -> 200 observations=1 groups=0 refused=1
                                 reason: asset '409fe484d262412b': no full-domain provenance and no stored mesh
```

Then the 26 fixture run dirs were removed (leaving only the real run) and the same cohort route was
called again on the same server:

```text
POST /api/hw/archive-discovery (cohort, only real run)
  -> 200 observations=1 groups=3 pairs=378 front_rows=93 unique_assemblies_global=31 refused=0
     cohort [('20261211T014352Z-screen-2709d2', '17c48dc2e794', 'f891387ee202')] sources 1
```

The second call also exercises the refusal-vs-drift fix in `portfolio.archive_discovery`: the first
call's selected fixture observation (`verify-1f727a`, no mesh) is an honest preview refusal, while
a changed digest still raises `cohort observation changed between selection and evaluation`
(unit test `test_discovery_rejects_an_occurrence_that_changed_after_selection`).

## Dependency closure statement

Required on a clean checkout: the commits above. Not required and left to their owners:
`hornlab_search/system/fixed_preview.py` (surface-predicate/predicate_run addition not used by the
verify routes; HEAD version passes), `search/speaker_fitness.py`, `config.py`, `types.py`,
`search/home_fitness.py`, `search/evaluate.py`, `system/speaker_solve.py` and their tests/untracked
YAMLs. With the prerequisite commit in place, no discovery test or route failed on the clean tree.

## Limitation to disclose

`preview_identity.observation_digest` hashes the **resolved absolute run path**
(`"run": str(run)` in `hornlab_search/system/preview_identity.py`). Observation digests in the
archive receipts are therefore canonical-checkout bound: a clean temp checkout computes different
digests for the same run bytes (`f891387e...` vs the canonical `a5d270b2...`/`a2b5be7b...`). The
N=12 exact replay (`96fa5cbf...`) and N=24 equivalent fronts were reproduced in the canonical
checkout; a replay from another path requires the population pinned by run/design/asset ids and
will report every digest as drifted. Changing the digest would orphan the existing receipts.
## Re-verification after the operator-workflow commit (`7d54d3c3`)

`git archive 7d54d3c3` into a fresh temp tree, real-run fixture
`runs/20261211T014352Z-screen-2709d2`, plus a saved user spec
`examples/systems/user/demo_saved.yaml` (copy of the committed spec) for the new read endpoint.

- Focused 13-module gate: **196 passed, 3 skipped** (`workflow_clean_pytest.txt`); node lifecycle
  exit 0 (`workflow_clean_node.txt`).
- Isolated server routes (`workflow_routes_part1.txt`, `workflow_routes_part2.txt`):

```text
GET  /api/hw/assets                     -> 200 assets 17
GET  /api/hw/specs                      -> 200 ['examples/systems/user/demo_saved.yaml']
GET  /api/hw/spec?path=examples/systems/user/demo_saved.yaml -> 200 source/path + parsed spec
GET  /api/hw/spec?path=..               -> 400 spec must be a saved user spec under examples/systems/user/
POST /api/hw/fixed-asset                -> 200 18faeb552bac87f9
POST /api/hw/fixed-preview              -> 200 drivers 19
POST /api/hw/archive-discovery (explicit -> 200 observations=1 groups=3 pairs=378 front_rows=93
                                    unique_assemblies_global=31 refused=0
POST /api/hw/archive-discovery cohort (only real run) -> 200 observations=1 groups=3 pairs=378
                                    front_rows=93 unique_assemblies_global=31, sources=1
```

The `7d54d3c3` UI additions (saved-spec selector in Discover, Discover rows linking to the guided
set-up, Load-into-form for saved specs, the step-4 Preview/Screen boundary note) are pinned by the
node lifecycle harness. They have **not** yet been browser-checked on the live port 8765; that is
the post-restart release gate (owner authorization required).
