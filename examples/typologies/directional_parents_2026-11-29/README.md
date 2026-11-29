# Directional-sculpt parent baselines (2026-11-29) — WP2 T2/T5/T6

CPU-built parent set for the multi-parent mechanism study (`docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md`
section 2). This directory holds ONE file, `parents.yaml`, consumed by
`tools/geometry/directional_sculpt_throat_bank.py`: each entry is a parent of a v2 or v3 bank and is built as an
**all-null** baseline, so the case IS the parent (no sculpt) and its mesh SHA256 must equal the archived parent mesh.

## What is here

| Case (= parent id) | P | Bank (archived parent) | Mesh SHA256 (full) | EPW / throat scale |
|---|---|---|---|---|
| `E6_replay` | P1 | `directional_sculpt_v3_2026-11-28_r2/E6_replay` | `483d32688c2f9f55d4e28b9ef9074a593be4b1fda23aff0b61c0029faad0be4a` | 6 / 0.5 |
| `RX10c` (P5) | P5 | `directional_sculpt_v2_2026-11-28/RX10c` | `301af4820ec4af758519180a7a7fc60c57aecbf75a1733fb78d8422fd6e68e05` | 6 / 0.5 |
| `RX28_E6` (P6) | P6 | `directional_sculpt_v2_2026-11-28/RX28_E6` | `1b890c5b7d64e0e791628bcaf61734244f74b6d67b1e630418db2f0ed118f528` | 6 / **0.75** |

Build (CPU, ~2 s per case):

```
.venv\Scripts\python.exe -B -m tools.geometry.directional_sculpt_throat_bank ^
    examples\typologies\directional_parents_2026-11-29\parents.yaml --out runs\directional_parents_2026-11-29
```

Built 2026-11-29: `E6_replay`, `RX10c`, `RX28_E6` all `meshed`, each reproducing the archived parent mesh SHA256 from
`runs/` (E6 `483d3268…`, RX10c `301af482…`, RX28_E6 `1b890c5b…`). `runs/directional_parents_2026-11-29/manifest.json`
holds the records; the parent block, rows hash and route are in each `case.json`.

## Nights handed to the orchestrator (NOT launched)

1. `runs/nights/ds_parent_baselines_2026-11-29.yaml` — screen solve of the P5 baseline (1 job, `RX10c`,
   `--baseline`, output `runs/directional_parents_2026-11-29_baseline/`). `E6_replay` is deliberately absent: its
   mesh is already solved as the lane control (`runs/directional_sculpt_relief_screen_2026-11-28/E6_replay`, J 8.1201),
   and the queue skips a duplicate solve.
2. `runs/nights/ds_parent_baselines_sweep_2026-11-29.yaml` — 4–12 kHz sweep of the P5 L3 rung
   `RX10c__epw10_ts0.75` (built CPU-side in `runs/directional_parents_2026-11-29_ladder/`, EPW 6 rebuild byte-identical
   to the screen mesh, mouth edge 4.29 mm → 12 kHz capable; output `runs/directional_parents_2026-11-29_ladder_hf_sweep/`).

## Gates for a wave on this parent set

```
.venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate screen --dir runs/<bank>_screen ^
    --parent-screen runs/directional_parents_2026-11-29_baseline/RX10c/result.json
.venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate sweep --dir runs/<ladder>_hf_sweep ^
    --parent-sweep runs/directional_parents_2026-11-29_ladder_hf_sweep/RX10c__epw10_ts0.75
```

The thresholds (`TH`) are absolute and unchanged; every comparison is relative to the parent named by those two flags.
E6 waves keep the defaults (`runs/directional_sculpt_relief_screen_2026-11-28/E6_replay/result.json` and
`runs/directional_sculpt_hf_sweep_2026-11-28/E6_replay__epw10_ts0.75`).

## P6 blocker (owner decision)

`RX28_E6` has `r0` 12.7 mm while the Home-700 v11 brief's driver exit radius is 18 mm, so the shared admission refuses
it: *"RX28_E6: parent RX28_E6 has r0 12.7 mm but the brief's driver exit radius is 18 mm; this parent needs a matching
driver brief (owner decision)"*. Its mesh is built here only as the T2 proof. **P6 needs an RX28 / 1-inch brief:
owner decision.** Its mesh also needs throat res scale 0.75 (0.5 trips the pinned mesher's symmetry-plane guard), which
the builder now reads from the archived parent instead of assuming 0.5.
