# 02 — Acoustic progress: did the horns actually get better?

Window: **2026-11-14T00:00Z → 2026-12-14T13:26:02Z** (month primary; 14-day sub-bins w1/w2).
Snapshot HEAD `080be154149b8df7e2dfcd45978aff7a1ed75d7f`; CPU-only replay; no GPU, no queue change.
Tags: **VERIFIED** (reproduced from stored artifacts by this audit), **REPORTED** (stored prose),
**INFERRED** (arithmetic), **REFUSED**, **NOT TESTED**.

## 1. What “better” is measured against

The audit does not invent a metric. It replays the repository’s own Home measurement:

- **W1 / `HOME_POLICY_V1`**, profile `816cb3e56efdf5dd`: first connected −6 dB width per frequency,
  H judged 900–8000 Hz, V judged 1600–8000 Hz, then the log-frequency mean and RMS per plane;
  the worst plane is the larger RMS (`tools/analysis/rev6_w1_replay.py:95-124`;
  `hornlab_search/metrics/home_measurement.py:174-211`; `home_fitness.py:18`).
- **One constant angle is the owner rule** (AGENTS.md, 2026-11-25): the corridor 75–85 H / 45–55 V
  says where the one angle may sit; it does not license wandering inside the corridor. Section 5
  therefore reports the low-half → high-half drift and the largest single-band excursion, not just
  the mean.
- **F** is the sanctioned Home search value `home_w1_v1` (`home_fitness.py:14,37,55`);
  **J_v11** is the v11 objective. They are never ranked against each other. **L_spk v2** is the
  installed speaker score and is handled in `03`.

Replay parity is exact: 455 stored responses replayed, 451 valid, **0 replay mismatches**, 1
`no_response`, 3 `unsupported` (`data/w1_replay_all.json`, `data/unmatched_refusals.csv`). The
finalist’s recorded 1.7914 is reproduced to 4 dp.

## 2. Population: what was actually replayed

`data/cohort_designs.csv` holds **384 unique designs** (455 response rows; duplicate tiers and
repeats collapse). They are the verify-tier designs in the archive plus eight named screen
responses, not a full census of the ~33k screen solves. Coverage is therefore *stratified*, and
Section 10 states the resulting limitation.

| cohort (unique designs) | n valid | best worst° | p10 | median | both corridor | ≤4° |
|---|---:|---:|---:|---:|---:|---:|
| baseline pre-11-14 | 150 | 3.174 | 4.835 | 7.498 | 4 (2.7%) | 4 |
| m1 11-14…11-24 | 188 | 2.835 | 4.091 | 6.287 | 8 (4.3%) | 15 |
| m2 11-25…11-29 | 1 | 3.277 | — | 3.277 | 0 | 1 |
| w1 11-30…12-06 | 2 | 2.997 | — | 3.344 | 0 | 2 |
| **w2 12-07…cutoff** | **39** | **1.791** | **1.881** | **2.700** | **37 (94.9%)** | **34 (87.2%)** |
| month union | 230 | 1.791 | 2.819 | 5.622 | 45 (19.6%) | 52 (22.6%) |

VERIFIED from `data/cohort_metrics.csv`, script `analysis/cohort_metrics.py` (exit 0). Design
assignment is by earliest run; a design repeated later is not a new horn.

Two denominators matter and are often confused:

- **52 of 451 valid responses** have both means inside 75–85 / 45–55; **59** are within 4°.
- **45 of 230 month designs** are both-corridor; **52** are within 4° (`data/response_ledger.csv`).

## 3. Headline: the December transition is real and large

Within the replay pool, the twelve best both-corridor designs are **all created 2026-12-09…12-11**,
and the top **eight** are all from one run, `20261211T144842Z-screen-f95f7c`
(`data/response_ledger.csv`; sort by `worst_rms_deg`). Nothing before Dec 9 comes close.

| design | created | F | J_v11 | H mean/rms | V mean/rms | worst° | W×H×D mm | Re z 900–5600 min |
|---|---|---|---:|---:|---|---:|---:|---:|
| **`e914a2d42736` Home finalist** | 12-11 | **0.5896** | 2.210 | 76.36 / 1.79 | 50.30 / 1.70 | **1.791** | 465.8×311.3×286.2 | **0.876** |
| `0e53d881a4a2` | 12-11 | 0.5997 | 2.258 | 76.46 / 1.82 | 51.03 / 1.72 | 1.824 | 466.2×310.6×280.2 | 0.849 |
| `ad0f100fd1c8` | 12-11 | 0.6079 | 2.185 | 77.37 / 1.83 | 50.37 / 1.80 | 1.832 | 465.8×310.2×280.1 | 0.857 |
| `2ce83d8cfd0d` | 12-11 | 0.6078 | 2.168 | 76.80 / 1.84 | 50.24 / 1.77 | 1.842 | 462.6×311.7×283.5 | 0.868 |
| `4086770a3c43` (verify tier) | 12-11 | 0.6289 | **1.959** | 76.83 / 1.87 | 50.78 / 1.89 | 1.891 | 456.8×313.8×278.6 | 0.837 |
| `31fa70323106` | 12-11 | 0.8079 | 2.691 | 77.26 / 2.17 | 52.48 / 2.50 | 2.462 | **419.4×337.2×275.9** | 0.752 |
| `d18619ed243c` | 12-11 | 0.7774 | 2.078 | 76.67 / 2.20 | 52.70 / 2.38 | 2.376 | **419.9×322.7×266.7** | 0.737 |
| `570c5fce85a0` (best pool design before 12-09) | 11-16 | — | — | 79.25 / 4.02 | 54.12 / 2.61 | 4.022 | ~561 (generator) | 0.521 |
| `34c1edbce8ec` (best earlier screen-only design) | 12-01 | — | 3.907 | 78.31 / 3.29 | 49.90 / 2.05 | 3.288 | 566.9×436.4×416.4 | 0.544 |

Note: `570c`'s recorded objective was **J_v7 5.0107**, not an F or J_v11 value; it is shown only
because its W1 replay is policy-identical. Sources: `data/physical_comparison.csv`,
`data/cohort_designs.csv`, `data/candidate_ledger.csv`; `FINALIST_REVIEW.md:15-17`;
`historical_candidates.md` (RX `mrnp01`, 570c).

The honest comparison, same policy, same bands:

- **Worst-plane wobble:** 1.791 vs 4.022 (best earlier verify design in the pool) = **2.25× flatter**,
  −55.5%. Against the best earlier design found anywhere (34c1, 3.288, Dec 1 screen-only): **1.84× flatter**, −45.5%.
- **Size:** 465.8 mm vs 566.9 mm = **101 mm narrower** while flatter.
- **Loading:** 900–5600 Hz Re z min **0.876** vs 0.544 (34c1) and 0.521 (570c) — all three clear
  0.5 in the F band. In the **700–900 Hz crossover band** only the finalist (0.638) and 34c1
  (0.544) clear it; 570c is 0.329. VERIFIED from stored `z_throat`, definitions in Section 8.

**The gain is not a single lucky point.** The eight best pool designs are one run; the four
verify-tier siblings of the finalist are 1.891–1.982; the 12-10/12-11 chain moved
`04d356` (worst 2.143; its run used J terms, so it has no home_w1_v1 F) → `cd7f1f` seed
(F 0.7638, worst 2.363) → `e914` (0.5896, 1.791): **F −22.8% and worst −24.2% from seed to best
in about 28 hours** (`data/lineage_probe.csv`).

## 4. The month in one line per week

- **Nov 14–24:** the most GPU-productive block (69.9 GPU-h, 26.5% utilisation) but acoustically the
  weakest: median 6.29°, only 8/188 both-corridor, best 2.835 (wrong corridor: H 63°/V 57°).
- **Nov 25–Dec 6:** almost no search (m2 1 design, w1 2 verify designs; 8.4 + 8.4 GPU-h). The w1
  verify pool is only FAV008 v2/v3 (2.997/3.690, V 57.5 out of corridor); the best eligible design
  found in this block is 34c1 (Dec 1, 3.288, screen-only).
- **Dec 7–cutoff:** 39 designs, best 1.791, median 2.700, **37/39 both-corridor**. The last week did
  more for the acoustic goal than the preceding three weeks combined.
- The **14-day framing** is therefore only half the story: of the 14-day window (Nov 30–Dec 14), the
  first week (Nov 30–Dec 6) produced essentially nothing; the progress is concentrated in **Dec 9–12**.

## 5. One constant angle: the finalist’s real advantage

The official RMS is 1.79 H / 1.70 V. The RMS alone cannot distinguish random ripple from a slow
drift, so `analysis/constancy_profile.py` split each judged band at its geometric centre and
compared the mean −6 dB width of the two halves (`data/constancy_profile.csv`):

| design | H drift low→high | H max single-band residual | V drift low→high | V max residual |
|---|---:|---:|---:|---:|
| **e914 (Home)** | **−0.47°** | 5.88° | **−0.87°** | 6.81° |
| 0e53 | −0.61° | 6.31° | −0.58° | 6.23° |
| 4086 (verify) | −0.71° | 5.46° | −0.91° | 7.02° |
| 5f97 (verify) | −1.20° | 6.19° | −0.56° | 6.60° |
| 570c (verify, old best) | +0.94° | **11.45°** | **−3.59°** | 5.47° |
| 34c1 (RX, old) | **−3.90°** | 5.29° | −1.64° | 3.46° |
| 0998 (FAV008 v2) | −3.45° | 7.65° | **+3.57°** | 7.47° |
| 9dbd (compact) | −1.94° | **15.43°** | **−6.28°** | 13.86° |
| 11f1 (named compact) | −1.96° | **15.44°** | **−6.48°** | 13.40° |
| 0bd4 (compact) | −0.93° | 14.66° | −6.37° | 13.73° |
| b867 (compact verify) | −2.90° | **15.69°** | −5.99° | 12.90° |

VERIFIED by direct `measure_home(..., HOME_POLICY_V1)` on each stored `response.npz`.

Interpretation: the Home finalists hold one angle to **under 1.3° of low-high drift**; the old
corridor designs drift 1.6–3.9° and the compact designs **systematically narrow V by ~6° toward
the top of the band**, with 13–16° single-band excursions. The compact failure is not noise; it is
the exact “wandering between 45 and 55” the owner rule forbids. This is the strongest physical
evidence in the audit that the December search produced a qualitatively different horn, not just a
better score.

## 6. Optimizer efficacy: the climber works; the seed and gate decide the outcome

`data/parent_child_pairs.csv` compares each run’s seed value to **`best.json`** (authoritative;
`run.json.best` lagged it on five live runs at the snapshot — see `01_CENSUS.md` §2 and
`data/best_objective_check.json`: max gap 1.266, e.g. `b0a825` showed 3.2374 in `run.json` vs
1.9711 in `best.json`, then caught up to 1.9711 by delivery).

| basis | pairs, all | improved | pairs with ≥10 evals | improved |
|---|---:|---:|---:|---:|
| F (`home_w1_v1`) | 22 | 9 | **9** | **9 (100%)** |
| J_v11 | 788 | 112 | 119 | 110 (92%) |
| J_v7 | 189 | 93 | 106 | 93 (88%) |
| J_v10 | 37 | 10 | 10 | 10 (100%) |
| speaker_v1 | 4 | 2 | 3 | 2 (67%) |

VERIFIED from `data/parent_child_pairs.csv`; pair = child run vs its own seed, same run fitness.
“Improved 100% of F searches” is seed-relative, not evidence of a new incumbent: 13 of the 22 F
pairs are 1–2 evaluation seed probes (delta 0 by construction) and are excluded above.

What the F searches actually delivered:

| child run | seed F | best F | ΔF | n ok | note |
|---|---:|---:|---:|---:|---|
| `20261211T162622Z` | 8.182 | 2.865 | −5.316 | 119 | poor seed, large climb |
| `20261211T142129Z` | 7.502 | 2.712 | −4.790 | 120 | poor seed, large climb |
| `20261211T160728Z` (finished 13:56Z) | 4.661 | 1.971 | −2.690 | 52 | still 3.3× the finalist |
| `20261212T060645Z` (CL3) | 1.936 | 1.649 | −0.287 | 200 | compact, gate fail |
| `20261212T033943Z` (CL1) | 1.698 | 1.451 | −0.247 | 200 | compact, gate fail |
| **`20261211T144842Z` (finalist)** | **0.764** | **0.590** | **−0.174** | 250 | **the new incumbent** |

The optimizer reliably climbs its seed, but the **near-converged** runs gain 0.06–0.17 F, and the
then-live `b0a825` (F 1.971 after 52 evals; finished 13:56Z) is not on a path to the finalist’s
basin. The differentiator is the 12-10/12-11 seed chain (`home_w1_v1` introduced 12-10), not a
change in CMA efficacy.

## 7. Compact: 200 evaluations × 2, no product candidate

| design | objective s | objective v | fit_A1 s | H mean/rms (s) | V mean/rms (s) | worst s | worst v | Re z 900–5600 | f_load Hz | gate 4.0 |
|---|---:|---:|---:|---|---:|---:|---:|---:|---:|---|
| `9dbd798a252a` | 1.4632 | n/m | **1.3950** | 78.78 / 4.19 | 53.88 / 4.17 | **4.190** | n/m | 0.649 | 1065 | FAIL |
| `2d33ed650a6b` (CL3) | 2.5736 | n/m | 1.4102 | n/m | n/m | 4.241 | n/m | n/m | 1065 | FAIL |
| `b8675f98dee6` | 1.4577 | **1.4274** | 1.4181 | 79.58 / 4.33 | 54.70 / 4.02 | 4.331 | **4.214** | n/m | n/m | FAIL |
| `11f1bdb1a69f` (named) | **1.4512** | 1.4358 | 1.4229 | 78.99 / 4.27 | **55.07** / 4.25 | 4.275 | 4.244 | 0.609 | 1065 | FAIL |
| `0bd4e9795ca3` (eligible) | 1.4569 | 1.4278 | 1.4361 | 79.66 / 4.35 | 54.54 / 4.17 | 4.352 | 4.237 | 0.621 | 1065 | FAIL |
| `284dd1a741e9` (CL3) | 1.6486 | n/m | 1.6427 | 77.81 / 5.02 | 54.44 / 4.64 | 5.022 | n/m | 0.523 | 1065 | FAIL |

VERIFIED: `FINALIST_REVIEW.md:36-39`; this audit replayed both tiers of the `e1d1be` designs and
read `status.json` for every row (`data/cohort_designs.csv`, `data/physical_comparison.csv`,
`data/constancy_profile.csv`). **`objective` is the optimized search value (size penalty
included); `fit_A1` is the raw acoustic term.** They are equal for the four `f95f7c` finalists and
differ for every compact.

Three things the campaign summary hides:

1. **The named finalist is best on the objective, not on raw acoustics or wobble.** By the search
   objective `11f1` 1.4512 leads the six; by raw `fit_A1`, `9dbd` 1.3950 leads (its objective is
   1.4632), and `2d33`'s fit_A1 1.4102 hides an objective of **2.5736** — a size-penalty artifact,
   not a good design. On wobble, `9dbd` (4.190 screen) and `b867` (4.214 verify) beat `11f1`
   (4.275 screen / 4.244 verify). The three verify values (`b867`/`0bd4`/`11f1`) span 0.03°,
   inside the 0.05 tie margin (`PROTOCOL.md:82`); `9dbd` has no verify-tier solve. Naming `11f1`
   is defensible on the objective, but it is not a clean win on any physical axis.
2. **All of them fail the 4.0° gate**, by 0.19–0.35° at the better tier for the five named
   candidates (verify 4.214–4.244; screen 4.190–4.352), and `284d` by 1.02°. All show the same +6°
   V drift. A small seed continuation is unlikely to cross the gate; the geometry family is at its
   limit.
3. **Product fit is not the same as acoustic pass.** `0bd4` is 347.5 mm wide against the brief’s
   345 mm inner-mouth soft envelope (2.5 mm over, still inside the 355.6 mm owner shell limit);
   `9dbd` is outside the `product_fit` box by ≤0.7% height/depth. Neither is a product candidate
   until the gate is passed.

## 8. Loading: one number, three definitions, one blind spot

| design | Re z 900–5600 min (F term) | Re z 700–900 min (XO band) | f_load Hz |
|---|---:|---:|---:|
| e914 Home | **0.876** | **0.638** | 900 |
| 11f1 compact | 0.609 | **0.372** | 1065 |
| 9dbd compact | 0.649 | n/m (not replayed in 700–900) | 1065 |
| 570c old | 0.521 | 0.329 | 1178 |
| 34c1 RX | 0.544 | 0.544 | n/m |

Definitions: F’s load term is `max(0, 0.5 − Re z)` over **900–5600 Hz**
(`home_fitness.py:14,37,55`); the planned two-way crossover is judged at the chosen point,
comparing **800–1100 Hz** (`home_goal/README.md:24,31,61`); the B2 seed shortlist used the
**700–900 Hz** band. They are not interchangeable and this audit never equates them
(VERIFIED from stored `z_throat`; the 900–5600 and 800–1100 definitions in
`home_fitness.py:14,37,55` and `home_goal/README.md:24,31,61`; the 700–900 values replayed in
`data/historical_candidates.md:298-304`).

The blind spot: the F load band starts at **900 Hz**, but the campaign installed and scored every
recent case at an **800 Hz LR2 crossover**. A horn can therefore carry a visible F load deficit
(compact 0.609–0.649 vs Home 0.876 in 900–5600 Hz) *and* be far worse at the actual crossover
(700–900 Hz: 0.372 vs 0.638). The compact’s `f_load` is **1065 Hz** — at the selected 800 Hz LR2 it
is below the loading threshold by construction. Any compact product needs XO ≥ ~1065 Hz or an
accepted loading penalty; the F score sees neither choice.

## 9. Score identity: gains that are not horns

These are traps found while reconciling the archive; none is a new acoustic result.

- **F vs J:** the finalist F 0.5896 / J_v11 2.210; `4086` has the lower J (1.959) but the higher F
  (0.629). F and J order differently; never mix them.
- **`6552f5c8c536`:** J **1.388** under the old brief but **6.3633** under v11 constancy
  (`SCORING_REFERENCE.md:240-268`). The same design moves 4.6× on score identity; it is a 2-inch,
  H 67°, V 62° horn, not a contender.
- **`a28ca5519000`:** 5.6737 vs 5.0181 for the same geometry under 80×50 vs 80×60 briefs — a brief
  change, not a design improvement.
- **FAV008 v2 `0998`:** J 3.9683 verify vs 3.7520 screen on 29 vs 18 frequencies — explicitly not
  comparable (`sixh_night_2026-12-02/README.md:131-137`); its H is in corridor but V is 57.5.
- **“Best installed speaker” claim:** `6fb` 2.8090 is not the best installed case; `a6b3` 10-inch is
  **2.6378** and `ffef` 10-inch 2.6594 (`03`; `system_findings.md(a)`).
- **`run.json.best`:** lagged `best.json` on five live runs at the snapshot; five month runs were
  understated at read, max 1.266 (`data/best_objective_check.json`). A ledger sampled mid-run from
  `run.json` alone will understate progress; the finalist run itself showed 0.6274 vs 0.5896.

## 10. Confidence, counter-evidence and what would falsify this

- **Strong (VERIFIED):** the replay parity, the cohort ordering, the finalist’s numbers, the compact
  gate failures, the drift diagnostic, the optimizer seed-relative gains.
- **Moderate:** old-vs-new as a *design* comparison. Old designs were optimized under different
  bands/objectives; the replay proves they are worse *under today’s policy*, not that their shape
  family is intrinsically worse. The lane replayed all 186 pre-12-02 verify designs plus named
  screens; a pre-Nov-30 **screen-only** design below 3.3° could in principle exist among the ~33k
  screens that were not exhaustively replayed. The 52/451 corridor rate makes that unlikely but not
  impossible.
- **NOT TESTED:** e914 has no verify-tier solve and no independent measurement. The screen/verify
  tier moved the old 570c by +0.48° H RMS (3.54 screen → 4.02 verify), so a similar penalty on
  e914 would put it at ~2.27° — still far ahead of 3.29/4.02, and still inside the 3.0 Home gate.
  The four verify siblings (1.891–1.982) bound the expected movement.
- **Falsifiers:** a verify-tier e914 above ~2.6° worst; a pre-2026 screen design replayed below
  2.0° with both means in corridor; an installed case that shows the finalist’s system null is
  materially worse than the archive’s. The first is cheap to test (`04`).

## 11. Bottom line

**Yes, the horn materially improved.** Under one fixed measurement policy the December campaign
produced a 1.79° / 1.82° / 1.83° family at 466 mm with ~0.88 loading, versus 3.29–4.02° at
561–567 mm with 0.52–0.54 loading for the best prior designs. The improvement is not a score
artifact: the top eight designs are one run, the verify siblings are <2.0°, and the low-high drift
is under 1.3° where the old and compact horns drift 2–6.5°.

**No, the compact lane did not produce a product candidate**: every candidate is 4.21–4.35° against
a 4.0° gate, with a systematic −6° V drift and a 1065 Hz loading floor. **No, the system is not
proven**: the acoustic winner ranks 6/8 by installed L_spk (3.0317), no installed case passes
SYS-18, and F vs L_spk rank correlation in EPW8 is +0.02. The next action is a cheap verify-tier
solve and a 10-inch installed case, not another 200-evaluation compact search.
