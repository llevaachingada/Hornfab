# Priced verification proposal (owner approval required)

Status: **PROPOSED_NOT_AUTHORIZED**. No GPU solve, queue entry, lock or production objective
change was made. Machine-readable source: `V2_VERIFICATION_PROPOSAL.json`.

## Proposed batch

- 12 targets, up to 4 per portfolio, **stratified across distinct contexts first** (then
  filled): contexts represented include primary 36 mm/80x50 `500093…`, historical 18-bin
  `addf…` 80x50 and 80x60, verify grid `f790b6…`, and 80x60 `8886144e…`:
  - acoustic_performance: `0e53d881a4a2` (500093), `4f9521493af3` (addf), `b2d354d3d0f6`
    (888614), `179a981dad52` (addf)
  - diverse_mechanisms: `4da087ab5775` (500093), `beb4685b8d6f` (addf), `b9622f9118b9`
    (888614), `d22f9a6d46cd` (f790b6)
  - compact_loading_woofer_ready: `0bd4e9795ca3` (500093), `770578deb98f` (addf),
    `b0d76d1207ff` (888614), `22fec8f5ebfd` (addf)
- **3 repeatability re-solves** from three distinct contexts, explicitly recorded:
  `0e53d881a4a2` (500093), `4f9521493af3` (addf), `b2d354d3d0f6` (888614).
- **22-frequency plan:** dense loading 700–1100 Hz at 700, 750, 800, 850, 900, 950, 1000,
  1050, 1100; HF extension 8000, 10000, 11300, 12700, 14200, 16000; midband checks 1200,
  1600, 2000, 3000, 4000, 6000, 7000 Hz.
- Required preflight per target: native source/mesh identity, exit radius/angle, source cap,
  mesh scale, cache collision isolation, EPW/mesh convergence at highest frequency, no implicit
  scaled-to-native conversion. No 16 kHz claim without stored support and convergence.

## Price estimate (historical measured timings, lower bound)

From stored `status.json` timings and response frequency counts of the 63 unique selected
designs: median mesh 1.546 s; median solve 1.631 s/frequency.
`N_solves × (median_mesh_s + 22 × median_solve_s_per_frequency)`.

- **15 solves**, **~9.36 GPU-minutes** (~0.156 wall-hour) on the historical 8 kHz proxy.
- **~0.02538 GB** disk estimate (response scaled by frequency count + mesh per target).
- **Explicitly a lower bound:** dense 16 kHz EPW/mesh may raise cost; one GPU solve at a time;
  existing lock/queue/watchdog only; per-frequency cost assumed linear; excludes owner
  review/analysis CPU time; refresh with measured t_solve before dispatch.

## Required approvals

1. Owner G4 acceptance of the three 26-row portfolios, tradeoffs, lineage concentration and
   80x60 research view.
2. Explicit approval of this priced batch before any GPU solve.
3. Decision whether to accept the 42% soft-cap structural floor for FAV-010 or authorize new
   solves / relaxed envelope for more lineage breadth.
4. Owner confirmation on the 5° portfolio quality envelope tension with the AGENTS 2026-12-14
   amendment (crossing 5° alone neither rejects nor qualifies).
5. No BO/BOP-Elites launch (BoTorch absent from production `.venv`; separate harness/approval).
