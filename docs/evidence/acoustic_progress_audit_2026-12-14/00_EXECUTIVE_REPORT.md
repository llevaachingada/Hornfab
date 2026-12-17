# 00 — Executive report: one month of HornFab, audited

Cutoff **2026-12-14T13:26:02Z** · HEAD `080be154149b8df7e2dfcd45978aff7a1ed75d7f` · CPU-only,
stored artifacts, no solve or queue change. Full evidence: `01`–`06` plus
**`07_SENIOR_HANDOFF_CONTEXT.md`** (combined horn+woofer solves, BoTorch/BO history, queued-vs-failed
ledger, winner picks and budget re-evaluation for queue design), `data/`, `analysis/`.
Tags: **VERIFIED** (reproduced here), **REPORTED** (stored prose), **INFERRED**, **PROPOSED**,
**REFUSED**, **NOT TESTED**.

## The three questions

**1. Did the optimization produce materially better horns? Yes — for the Home 80×50, and by a
large, non-artifactual margin.**

Under one fixed measurement policy (`HOME_POLICY_V1`, replay parity 0/451) the December campaign
produced a family at **1.79–1.84° worst-plane wobble**, 76.4–77.4° H / 50.2–51.0° V, at 462–466 mm
width and ~0.88 throat loading. The best earlier verify design in the replay pool is **4.02°** at
~561 mm and 0.52 in the F load band; the best earlier screen-only design found is 3.29° at 567 mm.
The gain is 45–55 % in wobble with a 101 mm narrower horn and better loading. The winner
`e914a2d42736` (F **0.5896**, H 76.36/1.79, V 50.30/1.70) also holds **one** angle: low-to-high-half
drift −0.47° H / −0.87° V, where the old and compact horns drift 1.6–6.5°, with 11–16° single-band
excursions. The improvement is a different horn, not a score wobble.

**2. Did it produce better horn + woofer combinations? No — and the installed evidence contradicts
the acoustic ranking.**

Eight 12-inch cases were solved and scored on 12-14 (L_spk 2.8090–3.0783, all xo 800 Hz LR2). The
acoustic winner ranks **6/8** (3.0317); the worst-F case (0.7525) ranks 1/8. Stored EPW8 Spearman
F vs L_spk is **+0.02**. Worse, the five late **10-inch** cases were never scored in a stored artifact:
replayed here, every one beats its 12-inch sibling by 0.07–0.11, and the best EPW8 installed case
is **`a6b3` 10-inch 2.6378**, not the CHECKIN’s “best so far” `6fb` 2.8090. And nothing installed
passes **SYS-18**: all 8 recent cases fail the vertical/oblique null at 22.5–26.3 dB; the late
10-inch add 3 FAIL + 2 SCREEN_ONLY (never a pass). **No case in the 64-case census passes SYS-18.**
The system question is open, and the current evidence says the horn ranking is not the system
ranking.

**3. Is there real progress toward a buildable, measurable prototype? No — it is blocked on CAD,
not acoustics.**

No STL or STEP exists for any of the three finalists (`e914`, `0bd4`, `11f1`). The export route is
drafted and has run on 11 other favourites (29.7–301 s/horn), never on a finalist. There is no
product cabinet drawing, no BOM, no compression driver or bolt pattern (the flange is 118 mm OD with
**no holes** when no driver is named), and the Home horn (465.8×311.3×286.2 mm) overhangs the
420 mm research box by 45.8 mm. The only printable package, HOME500, is a **different design** and
its claimed STEP does not exist on disk despite the README. The first blocker is the missing
printable solid plus a driver-specific cabinet; neither needs GPU time.

## What the month cost, and where it went

| metric | value | source |
|---|---:|---|
| run dirs in the month | 1 518 | `01` |
| dataset-index solves (month) / unique hashes / ok | 29 073 / 28 501 / 25 875 | `01` |
| solve-hours by run ledger | **316.4 h** | `01` |
| queue GPU-hours (deduped) | **121.2 h** | `data/queue_ledger.csv` |
| calendar busy by solve-hours | 43.1 % | `01` |
| queue utilisation | 16.5 % | `queue_findings.md` |
| runs with 1–2 evaluations | **827 runs = 15.75 GPU-h** | `01` |
| abandoned-run waste | ≈3.6 GPU-h (3.0 %), REPORTED | `queue_findings.md` |
| exit-0 jobs that wrote no valid row | 357 / 1 301 | `queue_findings.md` |

The compute was **front-loaded**: Nov 14–24 produced 58 % of all queue GPU (69.9 h) but the
acoustically weakest cohort (median 6.29°, 8/188 both-corridor). Dec 7–cutoff spent 21.7 queue
GPU-h and produced 37/39 both-corridor designs, the best 1.791. **The last week did more for the
goal than the preceding three weeks combined**, and it did it with less GPU. The month’s dominant
waste is not bad solves; it is 827 nearly empty runs and a **10-inch cohort whose already-solved
cases were left unscored** while the 12-inch table was reported as the best speaker.

## Traps found while reconciling

- **`run.json.best` lagged `best.json` on then-live runs** (5 runs at the snapshot, max gap 1.266;
  `b0a825` showed 3.2374 vs 1.9711 and finished at 08:56:46 ET with 1.9711). A ledger sampled
  mid-run from `run.json` understates progress; `best.json` is authoritative.
- **Score identity moves designs, not horns**: `6552` is J 1.388 under the old brief and 6.3633
  under v11; `a28ca5` moves 5.6737 → 5.0181 on a brief change alone; and on the compacts the raw
  acoustic term `fit_A1` (9dbd 1.395) and the size-penalized objective (9dbd 1.463, 2d33 2.574)
  rank differently. Never rank across versions or across the term and its penalty.
- **F and J order the finalists differently** (`e914` F 0.590/J 2.210; `4086` F 0.629/J 1.959).
  **Three loading bands** (700–900 XO, 900–5600 F, 800–1100 goal) are not interchangeable.
- **The compact lane is at its family limit, not its budget limit**: two 200-evaluation runs, every
  candidate at **4.19–5.02°** against a 4.0° gate (best 4.19, worst 5.02), with a systematic
  **−6° V drift** and a 1065 Hz loading floor. The *named* finalist `11f1` is the best on the
  optimized objective (1.4512), but `9dbd` has the lower raw acoustic term (fit_A1 1.3950) and the
  lower screen wobble (4.190), while `2d33`'s seemingly good fit_A1 1.410 hides a size-penalty
  objective of 2.5736. Another 200 evaluations is not the answer; a different V-plane law is.
- **The named “best installed speaker” is not the best installed case** (10-inch replay above).

## Top five actions, in order

1. **Verify-tier solve of `e914` (≈1 min GPU).** It is screen-only. If verify worst > 2.6°, stop
   Tier 1 and re-plan; if ≤2.3°, the headline survives. This is the cheapest uncertainty reduction
   available.
2. **A 10-inch installed case for `e914`, and persist the score artifact** (≈8 min GPU + minutes
   CPU). It has only a 12-inch proxy, and 10-inch is strictly better in all five stored pairs.
3. **Do not resume `b0a825`.** It finished at 08:56:46 ET (13:56Z), after the cutoff, at F 1.9711;
   seeded at 4.66, it is 3.3× the finalist and not in the winning basin. Leave it stopped.
4. **Export the `e914` solid and draw a driver-specific cabinet** (CPU/CAD, ≤1 day per the
   measured export times). This, not another search, is the critical path to a prototype.
5. **Do not start another compact CMA run.** If compact matters, commission the geometry research
   for a different V law first; the current family cannot cross its gate by optimization.

`04_NEXT_7_DAY_GPU_PROPOSAL.md` costs these as a **7.7 GPU-h firm plan** (≈10 h with contingency,
4.6–5.7 % of the week), plus a ≤30 h stretch that is conditional on the gates above. It is
**PROPOSED and not runnable**; `data/queue_proposal.csv` is a planning table, not a queue.

## What this audit does not claim

- It does not claim `e914` is verified (screen only), measured (no bench), or a product (no solid,
  no cabinet). It does not claim the compact family can never pass — only that this family, at
  this budget, does not.
- It does not claim the old horns are intrinsically worse; they are worse under today’s policy.
  A pre-Dec-9 screen-only design below 2° could exist among the ~33k screens not replayed; the
  52/451 corridor rate makes it unlikely, not impossible.
- It does not claim `L_spk` is system merit; it is a proxy that excludes port, motor, distortion,
  headroom, bass alignment and buildability, and its own header forbids promotion on it alone.
- It does not claim the month’s GPU was wasted. It claims the **marginal** hour was better spent
  on verification, the 10-inch cohort and CAD than on more evaluations.

**One sentence:** the best horn of the month is genuinely better, the best *speaker* was never
scored in a stored artifact, and the prototype is one CAD export and one cabinet drawing away from
being testable — not one more search away.
