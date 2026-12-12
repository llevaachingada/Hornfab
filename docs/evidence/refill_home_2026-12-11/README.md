# Home refill night (2026-12-11) - staged proposal, NOT launched

Plan and reasoning: [`docs/plan/closeout_2026-12-10/07_GPU_QUEUE_REFILL.md`](../../plan/closeout_2026-12-10/07_GPU_QUEUE_REFILL.md).
Held for review against a parallel next-round plan (owner, 2026-12-10).

| File | What |
|---|---|
| `stage.py` | Writes `examples/typologies/home_refill_2026-12-11/hyb_{ab,ba}.yaml` and `runs/nights/refill_home_2026-12-11.yaml` (+ `night.yaml` copy here) |
| `promote_latest.py` | Night job: verify-tier re-solve of an arm's top designs (`hornlab-search verify`) |
| `w1_readout.py` | CPU W1 readout of every verify response -> `W1_READOUT.md` |
| `W1_READOUT.md` | Baseline W1 table at staging time (leaders from `home_extension_2026-12-09`) |
| `shape_screen.log` | Mesh check of the two hybrid configs (screen tier) |
| `preflight.log` | `search_preflight --geometry-only --samples 64` for both |
| `dry_run.log` | `run_campaign_night --dry-run`, exit 0, 5 jobs |

**Recorded refusals (not in the logs above because the configs were removed):**

- Home-goal brief for search: `campaign_size_policy` -> "objective v11 tolerances/weights let an
  all-unmeasurable valid design score J = 1225, above half the refusal penalty (1000)".
- v2f `g_roundover_mm` on `d029476d576b`: `shape_check` -> "GeneratorError: invalid v2 meridian:
  expected one forward apex and no secondary turn" for 2, 4, 6, 8, 10, 12, 15, 30 and 45 mm.

**J vs W1 alignment** (all rows, screen responses, `HOME_POLICY_V1`): Spearman 0.468 (cma_a,
164 rows) and 0.584 (cma_b, 139) for stored J; 0.570 and 0.704 after an offline re-score under
the home-goal brief (`tools/analysis/rescore_identity.py rescore`, output kept in the session
scratchpad, not committed).
