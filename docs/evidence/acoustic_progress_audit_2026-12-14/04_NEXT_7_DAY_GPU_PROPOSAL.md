# 04 — Costed 7-day GPU proposal (NOT RUNNABLE)

**Status: PROPOSED. Nothing in this document has been queued or launched.** No queue file, config,
brief or run was created by this audit. A search held the GPU at the snapshot (`runs/.gpu.lock`,
pid 2980, resuming `20261211T160728Z-screen-b0a825`); it **finished at 08:56:46 ET (13:56Z)**, after
the cutoff, and released the lock. This proposal still starts only after `hornlab-search gpu-clean`
confirms a clean idle baseline. One machine-wide solve at a time, `HORNLAB_GPU_LOCK=refuse` for
every job below.

Campaign window: **2026-12-14T13:26Z → 2026-12-21T13:26Z** (168 calendar hours).

## 1. What the month says about where GPU time pays

VERIFIED from this audit:

- The month spent **121.2 queue GPU-hours** (`data/queue_ledger.csv`, deduped resume chains) and
  **316.4 solve-hours** by run ledger, at only 43.1 % calendar busy; 52 % of the month had no queue.
- **827 runs of 1–2 evaluations cost 15.75 h** — 803 of them one evaluation. That is seed-probe
  traffic, not search. It is ~13 % of queue GPU for essentially zero design progress.
- The single best acoustic result came from **one 250-evaluation run** seeded by a 12-10 seed chain,
  measured at **2.165 GPU-h** (`runs/20261211T144842Z-screen-f95f7c`, 250 status records).
- A **verify solve costs ~37 s** and a **10-inch installed probe costs ~7.5 min** (408–460 s).
  These are 1–2 orders of magnitude cheaper than a campaign and are the two cheapest ways to
  reduce uncertainty in the whole audit.
- Near-converged CMA runs gain **0.06–0.17 F**; poor seeds gain 2.7–5.3. The differentiator is the
  seed, not more evaluations.

Therefore the proposal spends **most of its GPU on truth and system evidence**, and only one
disciplined continuation of the winning basin.

## 2. Tiering (queue proposal rows in `data/queue_proposal.csv`)

### Tier 0 — truth and hygiene, ~0.75 GPU-h (firm)

| # | job | n solves | est. GPU |
|---|---|---:|---:|
| T0-1 | verify-tier solve of `e914a2d42736`, `0e53d881a4a2`, `ad0f100fd1c8`, `2ce83d8cfd0d` | 4 | 3 min |
| T0-2 | **10-inch** installed case for `e914a2d42736` (the acoustic winner has only a 12-inch proxy) | 1 | 8 min |
| T0-3 | 10-inch installed case for `4086770a3c43` (lowest J_v11 Home design) | 1 | 8 min |
| T0-4 | 10-inch installed case for `6fb3054c3a3f` (best 12-inch L_spk, to test whether its system rank survives the smaller cone) | 1 | 8 min |
| T0-5 | persist the 8 + 5 + new `score.json` artifacts and extend `installed_cases.csv` (CPU) | 0 | 0 |

Entry gate: GPU lock free, `gpu-clean`, VRAM baseline recorded.
Abort gate: verify `e914` worst > 2.6° (falsifier in `02` §10) → stop Tier 1 and re-plan.
Deliverable: a score artifact on disk, not a markdown table; a 10-inch/12-inch paired comparison
for the same horn.

### Tier 1 — Home consolidation, ~7.5 GPU-h (firm, gated)

Three CMA runs seeded from `e914` at a **pre-registered sigma0 chosen by the CPU sweep**
(`tools/search_preflight.py`; sigma0 and bound width one decision — never σ0 ≥ 0.25 with >8 free
keys). 250 evaluations each; measured cost proxy 2.165 h/run at 24 screen frequencies.

| # | job | n evals | est. GPU |
|---|---|---:|---:|
| T1-1 | seed sweep (CPU) + 3 × `home_w1_v1` runs from `e914`, distinct σ0 seeds | 750 | 6.5 h |
| T1-2 | verify top-4 of each run (auto) | 12 | 0.13 h |
| T1-3 | 10-inch installed case for the new best of each run | 3 | 0.4 h |
| T1-4 | archive-only A/B attribution: hold the brief fixed, vary only σ0 | 0 | 0 |

Entry gate: T0 complete and `e914` verify ≤ 2.6°.
Abort gate: any run whose best after 100 evals is worse than its seed → cancel and keep the budget;
no run is extended to "500 because it is warm." No third compact continuation.
Deliverable: either a measurable F gain below 0.5896 with verify support, or evidence that the
basin is converged (worth knowing, and it costs 6.5 h, not 30).

### Tier 2 — system wedge, ~1.5 GPU-h + CPU diagnostics (firm)

| # | job | n solves | est. GPU |
|---|---|---:|---:|
| T2-1 | SYS-18 vertical/oblique diagnostic replay on the new 10-inch fields (CPU, stored fields) | 0 | 0 |
| T2-2 | re-run the full 5 fc × 3 slope XO grid off the stored `a6b3` 10-inch fields to confirm 2.6378 is not one XO choice (CPU) | 0 | 0 |
| T2-3 | same horn, product-intent cabinet: `e914` 10-inch in the 345 mm `10in_narrow` box vs the 420 mm library box | 1 | 8 min |
| T2-4 | optional 3-point `mounting.aperture_blend_mm` probe on `e914` (sanctioned D-07 key; geometry-only, 3 solves) | 3 | 2 min |

Deliverable: a verdict on whether SYS-18 is a horn property or a horn+box property, and whether a
0.5 mm vertical margin is a real assembly risk or a paper one.

### Tier 3 — stretch, only if T0–T2 pass, ≤ 20 GPU-h

- **Second seed chain:** two independent `home_w1_v1` runs from distinct 12-10/12-11 non-finalist
  seeds (seed variance, A/B attribution; 2 × 2.6 h = 5.2 h). Only if T1-1 shows the basin is not
  converged.
- **Deep single run:** 500 evals from the best T1 design (4.3 h). Only if T1 produced a new
  incumbent; the month’s evidence says a converged run buys ~0.1 F, so this is last.
- **Compact family change:** **0 GPU until a geometry-research decision** (`hornlab-typology-research`)
  proposes a different V-plane law. Another 200-eval CL1/CL3 search is REFUSED by this audit:
  three runs at 4.19–4.35° against a 4.0° gate with a systematic −6° V drift is a family limit,
  not an optimization shortfall.

**Firm total: 460 min ≈ 7.7 GPU-h = 4.6 % of the 168-h week** (≈9.6 h with 25 % contingency;
the headline planning figure is **10 GPU-h**). Stretch ceiling ~30 h. This is deliberately lean:
the month already demonstrated that the binding constraints are verification, system evidence and
CAD, not evaluation count. The queue rows are in `data/queue_proposal.csv` for inspection; it is
**not** a queue file and must not be executed as one.

## 3. Explicit do-not-do list

1. **Do not rank F, J_v11 and L_spk together.** F and J order the finalists differently
   (`e914` F 0.590 vs `4086` F 0.629; J 2.210 vs 1.959) and F vs L_spk is +0.02 in EPW8.
2. **Do not use `run.json.best`.** It lagged `best.json` on five live runs at the snapshot (max gap
   1.266). Every proposal comparison uses `best.json`.
3. **Do not install 12-inch cases for new horns.** The 10-inch sibling beat its 12-inch pair by
   0.07–0.11 L_spk in all five late pairs; 12-inch cases are for the existing cohort only.
4. **Do not equate the three loading bands** (700–900 XO, 900–5600 F, 800–1100 home goal).
5. **Do not launch BO on a metric composite**; size5 metric-composite/Pareto BO is blocked by the
   size policy until objective parity exists.
6. **Do not resume the finished `b0a825`**: F 1.971 at 52 evals, 3.3× the finalist, seeded at
   4.66; its seed chain is not the winning one. It stopped at 13:56Z; leave it stopped.
7. **Do not run compact until a 4.0°-passing family exists**; the field is 0.19–0.35° short with a
   geometry-correlated drift.

## 4. Dependencies and sequencing

```
GPU lock free + gpu-clean
   └─ T0-1 verify ──► gate (≤2.6°) ──► T1-1 ──► T1-2 ──► T1-3
   └─ T0-2..4 installed ──► T0-5 persist scores
   └─ T2 diagnostics (CPU) ──► T2-3 / T2-4
CPU-only, can start immediately (no GPU):
   export solid for e914 (CAD, ≤1 day)          — prototype blocker
   persist score artifacts; extend installed_cases.csv
   sigma sweep preflight; queue dry-run check
```

CAD/bench work is **not** in this GPU budget and is the actual critical path to a prototype;
`03` §5 is the gate table.

## 5. Cost basis and confidence

| item | value | basis |
|---|---:|---|
| Home screen solve | 31.2 s median, 28.9 s solve | 250 `status.json` records, f95f7c |
| Verify solve | 36.8 s median | 4 records, f95f7c/verify |
| Installed case | 408–460 s | 8 recent solves, `SUMMARY.md:13-20` |
| 250-eval run | 2.165 h measured | Σ `status.seconds.total` |
| 200-eval compact run | ~1.7 h | INFERRED at the 31 s median (not measured from compact status) |
| Month queue GPU | 121.21 h | `data/queue_ledger.csv` |

All per-solve costs are INFERRED to be stable at the same mesh tier and frequency grid; a different
EPW, balloon or band changes them. The proposal deliberately over-states Tier 0 (rounded up to
minutes) so the firm budget is not optimistic.
