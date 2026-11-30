# WP1 — Ledger v2 and evidence completeness (plan ticket T9 remainder). CPU only, no git, no GPU. Round 2.

**Read first:**
- the plan §6 (ledger schema);
- `tools/analysis/directional_ledger.py`;
- the runbook §3H (wave README template) and §12;
- the knowledge card's wave log.

## Tasks
1. **Ledger: production CMA rows.** Scan `runs/*-screen-*/config.yaml` whose `generator.rows.type` is `directional_throat_v1`. One row per `search.ndjson` evaluation:
   - fields: `objective`, `ok`, `error`, `generator.knobs`, `n`, `design_hash`;
   - `x` from the knobs through `directional_throat_family.terms_for`, then the ledger's `encode`;
   - campaign from the config name;
   - `source: "cma"`.
   - Join any lane gate results for the same terms: same `variant_sha256` = same geometry, via `directional_cma_to_wave` export ids.
2. **Ledger: relief scoops and V-neck rows** as `source: "lane"` rows with `x: null` and a note. Refused builds stay as rows.
3. **Ledger: parent rows.** Add parent rows once WP2/WP3 baselines exist. Make the parent part of the row; normalize descriptors by r0 and core depth (the brief §7).
4. **Plots** (`directional_ledger plots`):
   - sensitivity per coordinate split by source (CMA / lane);
   - a CMA convergence trace per run;
   - Pareto: H gain at 5.3–7.5 kHz vs first neck-node Hz vs DI 8–10 kHz, for gated rows;
   - an interaction heatmap for pairs with ≥ 6 gated rows.
5. **Evidence:** write the missing `docs/evidence/directional_sculpt_throat_bank_2026-11-29_wave1/README.md` from the runbook §8 template, using the wave-1 `gate.json` files under `runs/directional_sculpt_throat_bank_2026-11-29_wave1_screen/` and `…_wave1_ladder_hf_sweep/`, plus the mechanism correction.
6. **Tests:** `tests/test_directional_ledger.py`. Cover a deterministic rebuild (byte-identical file twice), a CMA row parsed from a synthetic `search.ndjson`, and `encode` neutral values.

## Deliverables
- The files listed under WP1.
- A regenerated ledger.
- A summary of the row counts per source.
