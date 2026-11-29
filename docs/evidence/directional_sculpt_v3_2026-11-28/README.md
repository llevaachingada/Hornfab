# RX directional sculpt CPU checkpoint

The two native-return adaptations now apply the requested 9 mm entry transition. The original E6 mesh replayed byte-for-byte and its short-return control shares the complete emitted inner core through station 140. This checkpoint supports a visual comparison and a numerical readiness review. Acoustic testing is held for owner approval.

- [Design decision and geometry comparisons](DESIGN_DECISION.md)
- [Geometry atlas and photo comparison](GEOMETRY_ATLAS.md)
- [Independent mesh, source and BLD verification](VERIFICATION.md)
- [Archived field observation parity](field_validation.md)
- [Acoustic pilot proposal](ACOUSTIC_PILOT_PROPOSAL.md)

The original bank remains the record of 26 meshed cases, including two historical v1-route controls. All 26 archived mesh hash prefixes matched on reread. The original R4 entry stayed native and R5 duplicated R3. The revised R4_entry and R5_entry use new trial identities. The project’s original RX dossier grounds the shape work and the vendor CWS hypothesis. [Research package](../../research/typologies/rx_freestanding_2026-11-28/START_HERE.md)

## Local replay

```powershell
$env:HORNLAB_GPU_LOCK='refuse'
$env:OMP_NUM_THREADS='1'
$env:OPENBLAS_NUM_THREADS='1'
$env:MKL_NUM_THREADS='1'
$env:NUMEXPR_NUM_THREADS='1'
$env:VECLIB_MAXIMUM_THREADS='1'
.venv/Scripts/python.exe -B tools/geometry/directional_sculpt_v3.py examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml --out runs/directional_sculpt_v3_2026-11-28_r2
.venv/Scripts/python.exe -B tools/geometry/directional_sculpt_v3_compare.py runs/directional_sculpt_v2_2026-11-28 runs/directional_sculpt_v3_2026-11-28_r2 --out runs/directional_sculpt_v3_comparisons_replay
.venv/Scripts/python.exe -B tools/geometry/directional_sculpt_continuous_return.py examples/typologies/directional_sculpt_v3_2026-11-28/bank.yaml --out runs/directional_sculpt_continuous_return_2026-11-28_r1
```

Use fresh output names when repeating these commands. The r2 manifest records exact code, bank, grid and mesh identities, achieved mesh resolutions, cap configuration and refusal history. All nine r2 meshes have the same full SHA-256 as r1, which the independent audit used. The scratch sequence preserves the original r0, stabilized entry r1 and r2 provenance replay. The mesh checkpoint is 8 kHz / EPW 6 nominal.

## Scoped regression

```powershell
.venv/Scripts/python.exe -B -m pytest -o addopts='' -p no:cacheprovider -q tests/test_directional_sculpt_v2.py tests/test_directional_sculpt_v3.py tests/test_directional_sculpt_v3_fidelity.py tests/test_field_observation_validation.py tests/test_directional_report.py tests/test_metrics_acoustic_v2.py tests/test_metrics_spinorama.py tests/test_metrics_reflection.py tests/test_metrics_loading.py
```

```text
........................................................................ [ 80%]
.................                                                        [100%]
89 passed in 5.24s
```

The checkpoint used the attached corrected brief and the preserved repo research package. A separate Claude handoff was unavailable in the supplied attachment and repo paths.

## Integrator scope

- Geometry recipe and kernel under `examples/typologies/directional_sculpt_v3_2026-11-28/` and `hornlab_search/design/generators/_directional_sculpt_v3.py`.
- Preview, seam trial, comparison, CAD, fidelity and render tools under `tools/geometry/` with the `directional_sculpt_v3`, `directional_sculpt_continuous_return` and `directional_sculpt_projected_source` names, plus their two scoped geometry test files.
- Archived field replay under `tools/analysis/field_observation_validation.py` and its test. Report-only metrics and CLI under `hornlab_search/metrics/directional_report.py` and `tools/analysis/directional_report.py` with their synthetic tests.
- This evidence folder and references to the existing RX research package. Keep local run arrays, owner photo composites and third-party CAD in the local evidence paths. Verify asset rights for any publication.
- Add knowledge, INDEX and CODE_MAP pointers and update CONTINUITY, ISSUES and the current state pointer as appropriate in the integrator’s commit. Production registration depends on the existing `rows_bb_v1` recipe replay decision and transitive digest coverage. [Integration dependency](../../research/typologies/sculpted_throat_2026-11-25/04_SENIOR_INTEGRATION_REVIEW_2026-11-28.md)
