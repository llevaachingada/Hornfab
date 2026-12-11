# Lane A — A6 cohort resolution (HF18K §5.0)

2026-12-11 · read-only over `C:/Users/hunte/Hrns/hornlab-search/runs` (179 run dirs started
2026-12-09..2026-12-11 scanned). Output (gitignored):
`research_runs/hf_speed_2026-12-11/laneA/WP0/{cohort.json,cohort_table.md}` plus the builder
`build_cohort.py`. No GPU, no solve, no mesh, no writes inside `runs/`.

## Rule actually applied

**W1-eligible** (recorded in `cohort.json.rules`): row `ok`, `terms.fitness_id == "home_w1_v1"`,
`w1_status == "valid"`, both plane statuses `"valid"`, finite per-plane mean/RMS and `fit_raw`,
`fit_saturated == false`. 866 unique eligible design hashes were found.

- **C-B top 20:** unique designs sorted by stored `fit_raw` (ascending), tie-break design hash.
- **C-B extras:** `d22f9a6d46cd`, `cd7f1fa3199c`, `8cebebf89fe7` (resolved from their best stored row).
- **C-B random:** sorted unique eligible pool (866), `numpy.random.default_rng(20261211)`,
  `choice(3, replace=False)` → indices 101, 264, 833 (`16818c572d7f`, `446032a49734`, `f68a0695f0fb`).
- **C-M:** M1 `04d3561b8b20`; M2 `099892745abd`; M3 = lowest retrospective `home_w1_v1`
  W1-eligible Crowe-X development row (`rep1`+`rep2`, `rep3` sealed): **`7432736f593c`,
  `fitness_no_size_penalty = 0.9702837240490245`, run `crowe_x/rep2_turbo`**; M4 = 12 kHz study
  n60 morph `beba2d371510` from reference arm F3 (archived run; config supplied explicitly via
  `config_path = _archive/screen_12k_2026-11-23_experiment/configs/morph__F3.yaml`, because
  archived run dirs have no `config.yaml`).

Dedupe by design hash leaves **30 designs: 4 C-M + 26 C-B** (20 top + 3 extras + 3 random, no
overlap).

## Cohort table

| label | membership | hash | source run | family | quadrants | n_dof | EPW | F | J_v11 | 8 kHz present |
|---|---|---|---|---|---|---|---|---|---|---|
| M1 | C-M | 04d3561b8b20 | 20261210T081511Z-screen-cb8e6f | FREEFORM | 1 | 4462 | 8.0 |  | 2.0026 | True |
| M2 | C-M | 099892745abd | 20261209T031550Z-screen-fd61c9 | FREEFORM | 1 | 5503 | 7.0 |  | 4.8088 | True |
| M3 | C-M | 7432736f593c | crowe_x/rep2_turbo | FREEFORM | 1 | 3415 | 6.0 |  | 4.1428 | True |
| M4 | C-M | beba2d371510 | _archive/.../morph/F3 | OSSE | 1 | 9207 | 6.0 |  | 7.2062 | True |
| CB-top | C-B | 0318e857e0bf | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4511 | 8.0 | 0.6433 | 2.2065 | True |
| CB-top | C-B | 16713c03c75b | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4446 | 8.0 | 0.6528 | 2.3585 | True |
| CB-random | C-B | 16818c572d7f | 20261211T142129Z-screen-fcaaa2 | FREEFORM | 1 | 1863 | 6.0 | 9.2062 | 23.5695 | True |
| CB-top | C-B | 2f0f3d1ca6bc | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4415 | 8.0 | 0.6598 | 2.2264 | True |
| CB-top | C-B | 2f48845912e2 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4257 | 8.0 | 0.6657 | 2.3138 | True |
| CB-top | C-B | 37e55b94dd80 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4268 | 8.0 | 0.6404 | 2.2622 | True |
| CB-top | C-B | 384510a3ac42 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4394 | 8.0 | 0.6638 | 2.3116 | True |
| CB-top | C-B | 4086770a3c43 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4481 | 8.0 | 0.6324 | 2.2020 | True |
| CB-random | C-B | 446032a49734 | 20261211T142129Z-screen-fcaaa2 | FREEFORM | 1 | 1651 | 6.0 | 3.2071 | 13.8113 | True |
| CB-top | C-B | 45946a4705b2 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4438 | 8.0 | 0.6648 | 2.2337 | True |
| CB-top | C-B | 4c5a95f9d130 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4448 | 8.0 | 0.6413 | 2.2094 | True |
| CB-top | C-B | 5a59db67dd3f | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4476 | 8.0 | 0.6721 | 2.3230 | True |
| CB-top | C-B | 5f97d52b0b2d | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4437 | 8.0 | 0.6274 | 2.2521 | True |
| CB-top | C-B | 71aebb0fc884 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4530 | 8.0 | 0.6513 | 2.2687 | True |
| CB-top | C-B | 78c1786f2261 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4458 | 8.0 | 0.6725 | 2.3229 | True |
| CB-top | C-B | 7b8c0a55d1f3 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4468 | 8.0 | 0.6486 | 2.1894 | True |
| CB-top | C-B | 8520ef4aaba5 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4419 | 8.0 | 0.6516 | 2.3367 | True |
| CB-extra | C-B | 8cebebf89fe7 | 20261210T110453Z-screen-4b1fea | FREEFORM | 1 | 4448 | 8.0 |  | 2.2695 | True |
| CB-top | C-B | 91be0d00905d | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4488 | 8.0 | 0.6639 | 2.2591 | True |
| CB-top | C-B | 960bc58a812b | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4455 | 8.0 | 0.6343 | 2.2178 | True |
| CB-top | C-B | a72b39a5f325 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4414 | 8.0 | 0.6646 | 2.2030 | True |
| CB-top | C-B | cc2d8dfabc59 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4385 | 8.0 | 0.6429 | 2.2415 | True |
| CB-extra | C-B | cd7f1fa3199c | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4549 | 8.0 | 0.7638 | 2.3340 | True |
| CB-extra | C-B | d22f9a6d46cd | 20261209T200205Z-screen-43e8c1 | FREEFORM | 1 | 4308 | 8.0 |  | 2.2356 | True |
| CB-top | C-B | f14c5ba02b50 | 20261211T144842Z-screen-f95f7c | FREEFORM | 1 | 4484 | 8.0 | 0.6695 | 2.2642 | True |
| CB-random | C-B | f68a0695f0fb | 20261211T160728Z-screen-b0a825 | FREEFORM | 1 | 4706 | 8.0 | 7.5136 | 10.3824 | True |

Every selected design is a quarter model (`quadrants: "1"`) and every legacy grid contains exactly
8000.0 Hz, so the band-A seam check is assessable for all 30.

## Notes / open items

- **C-B top 20 come from one run** (`20261211T144842Z-screen-f95f7c`, the live `hyb_ba_fit` home
  arm): its stored `home_w1_v1` values (0.627–0.673) dominate every other Dec 9–11 run. The rule is
  "top 20 by stored `home_w1_v1`", so this is the deterministic outcome; the 3 extras and 3 random
  rows widen the lineage. Recorded for the Gate G-B interpretation.
- `fit_w1_v1` is empty for M1–M4, `d22f9a6d46cd` and `8cebebf89fe7` because those runs optimised
  v11 J, not `home_w1_v1`; their HF audit compares J_v11-era designs, not F.
- **M4 archive exception:** its run dir has no `config.yaml`, and the archived config's internal
  `brief_file` is a stale absolute path; the cohort entry carries `config_path` plus
  `brief_path = _archive/screen_12k_2026-11-23_experiment/briefs/morph__12kprobe.yaml` (both
  resolved under the runs root). The audit tool honours both keys (A-2 implemented and tested).
  M4's quarter mesh is accepted at EPW 6 (`hf_ok`; band A 10,318 DOF, band B 20,282 DOF), so the
  `osse_axi` substitution is not needed; M4 band B is geometry-refused at EPW 7 (see
  [A6_E0.md](A6_E0.md)).
- **E0 pending:** the mesh-only sizing table (EPW 6/8/10 A × 6/7/8 B, plus rough-low 4) needs the
  A3 CLI and is written to `A6_E0.md` after A3 lands. Rule E0 (>25 % of C-B over 23,000 DOF in
  band B at EPW 7 → rear-2.0 arm) and the M4 quarter-refusal check are applied there.
