# Senior adjudication: acoustic progress audit 2026-12-14

Independent review, CPU only. No solve, queue launch, config edit, code edit or commit. The audit package
was not modified. Reviewed at HEAD `080be154`, 2026-12-14 11:35-12:05 ET.

## 1. Verdict

1. **Horn: yes. The gain is mostly size, with a real but smaller flatness gain.** (Corrected the same day.) The audit's
   45-55 % compares unlike frequency grids. This review first answered "5 %" from a shared coarse grid, which was too low.
   Dense solves now settle it: the best old horns measure 2.55 deg (`4f9521493af3`) and 2.72 (`9d5f6c424b9a`), against 1.89 for `4086` on the
   same 29-point grid and 1.81 for `e914` on 45 points. That is **about 26-29 % flatter**, in a horn about 100 mm narrower
   and 120 mm shallower. At 500 mm width or less the shared-grid gain is 43 %.
2. **`e914` is not a print candidate today.** It narrows horizontally from 76 deg at 5 kHz to 62 at 9 kHz, 50 at
   11 kHz and 43 at 16 kHz. The campaign's own HF check called it a **material failure on Dec 13**, with 21 of 21
   cohort designs failing. Its rule is that such a horn "is not called ready to build". The audit never mentions this.
3. **System: still unproven, but the audit misread why.** (Updated in section 8.) In stored cases `L_spk` follows how far the throat sits
   behind the cone (in practice, horn depth), not wobble. SYS-18 as wired is close to unpassable for this layout.
4. **Budget: cut 7.7 GPU-h to 0.6 firm.** Hold the 6.5 h of new wobble search. Up to 4.4 h more is gated on owner decisions.

## 2. Claims C1-C18

Commands are in section 7. "PASS*" means the number holds but a label or inference attached to it does not.

| # | Ruling | What I observed |
|---|---|---|
| C1 | **PASS** | 1 518 runs, 41 778 rows, 37 416 ok, 316.41 h; dataset 29 073 rows, 25 875 ok |
| C2 | **PASS*** | 121.21 h; 69.89 / 21.22 / 8.36 / 21.73. Lower bound: resumed `f95f7c` records 4 135 s, but its rows sum to 7 794 s |
| C3 | **FAIL as labelled** | 10.7 / 63.8 % covers Nov 25 to cutoff, **19.6 days**. The real 14 days: 12.5 % idle, 62.9 % no queue. `w1` alone: 0.4 / 87.9 % |
| C4 | **PASS** | All 451 valid audit rows match mine, max difference 0. Extended to 69 853 responses: 1 655 have recorded W1 values, 0 mismatches |
| C5 | **PASS** | `e914`: F 0.5896, H 76.36/1.79, V 50.30/1.70. Still the lowest native-grid wobble in the whole archive |
| C6 | **FAIL** | At least 15 earlier in-window designs are at 3.0 deg or less. Best: `4f9521493af3` 2.240, `560560538705` 2.358. The second is in the **same run** as `570c` |
| C7 | **PASS at cutoff, now stale** | Run `20261214T164111Z-verify-a058b7` finished 11:46 ET: worst **1.808**, F 0.5856. Still no bench measurement |
| C8 | **PASS*** | 4.19-5.02 deg; no recorded-width design at 355.6 mm or less passes 4.0. "1065 Hz" is a screen-grid bin, not a measured corner |
| C9 | **PASS** | All 8 values reproduced to 4 dp; no library `score.json` |
| C10 | **PASS* / FAIL** | Rank 6/8 holds. The +0.02 is **not** from those 8: it is 17 earlier horns. The 8 alone give -0.24; 26 pooled cases give -0.15 (p 0.46) |
| C11 | **PASS*** | `a6b3` 10-inch 2.6378 is the best EPW8 case. The census missed 17 in-loop solves, including `dd78be3866b6` 12-inch at **2.689**, the best 12-inch |
| C12 | **PASS*** | 54 FAIL, 9 SCREEN_ONLY, 0 PASS over 63. See section 3.4: the test uses +/-40 deg; at the contract's +/-20 deg, 3 pass |
| C13 | **FAIL on cause** | Using `best.json` is right. But it is not a live-run lag: `f95f7c` still says 0.6274 against 0.5896, days after its last solve. Some resumed runs were never finalised |
| C14 | **PASS for finalists, FAIL for the contrast** | `e914` drifts -0.47 / -0.87. But old `9d5f6c424b9a` drifts +0.04 / -0.31 and `4f95` -1.39 / -0.80 |
| C15 | **PASS** | No solid for the three finalists. HOME500 STEP is absent |
| C16 | **FAIL** | I get 849 runs, 15.78 h. These are run-seconds, so "13 % of queue GPU" mixes ledgers. 137 are verify runs, and one-solve screens produced `4f95`, the best old horn |
| C17 | **FAIL** | See section 5. 85 % goes to a basin whose last 50 evaluations gained 0.023 F; one job cannot run |
| C18 | **NOT TESTED** | Agreed. The same-grid result makes the claim less likely, not more |

Required spot checks: refused row `bc883f25e3f6__12in` refuses as stated (2.0 m against 10.0 m). Duplicate row
`570c` is identical in both runs (3.542 screen, 4.022 verify). Compact `11f1`: 4.275 screen, 4.244 verify.

### Errors in the handoff itself

- **"Correction 1" (n = 8) is wrong.** `S2_readout_v2.md` was written Dec 12, before those 8 cases existed. n is 17.
- **"BO moved `b0a825` 4.66 -> 1.97" is wrong.** CMA had reached 3.237 by row 24. BO moved it **3.237 -> 1.971**.
  The evidence for BO is still better than the audit says: all three proposals (2.124, 2.267, 1.971) beat every one
  of the 89 CMA rows (best 2.380), including 49 run afterwards. One lineage only, and an unmatched comparison.
- **"Every 10-inch beats its 12-inch sibling" is wrong.** FAV-007 goes the other way (19 of 20 pairs hold).
- **"800 Hz on every case" is wrong.** 52 of 63. And 800 is the **lowest fc the score may pick**: the report-only
  700 Hz point scores better in 56 of 63 cases, so the chosen crossover is a grid edge, not an optimum.
- **The `34c1` loading of 0.544 is the 700-900 Hz value printed in the 900-5600 column.** The right value is 0.907
  on its own grid. The loading advantage over that horn is much smaller than claimed.
- **Installed solves in the loop cost 122 s** (17 cases, half model), not 7.5 min. Option C is 2.6 h, not 8 h.

## 3. Counterexamples and alternative explanations

### 3.1 Is the December gain a grid artifact? Partly

Old screens used 18 frequencies, December used 24. The 24 contain the 18, so this comparison is exact:

| Width limit | Best before Dec 7 | Best after | Same-grid change |
|---|---:|---:|---:|
| 355.6 mm | 5.91 | 4.63 | -22 % |
| 420 mm | 3.94 | 2.63 | -33 % |
| 500 mm | 3.70 | 2.12 | -43 % |
| 600 mm | 2.24 | 2.12 | **-5 %** (dense grid: 2.55 -> 1.81-1.89, **-26 to -29 %**) |

Designs are each era's best on its own grid. The best December horn picked on the shared grid is 2.00, which is 11 % better.
Limits: 21 310 stored responses cannot support this measurement, so they are untested, not cleared. Widths for some
November horns come from mesh bounds.

**Selection luck and mesh error are ruled out for `e914`.** Today's solve used a different mesh (10 046 unknowns
against 4 601) and a different 45-point grid, and moved the result by 0.017 deg. The older "verify tier" is
**not** a mesh check: its mesh file is byte-identical to the screen mesh.

### 3.2 HF collapse is the largest omission

The score stops at 8 kHz, just where the beam starts to narrow. Values above about 11.6 kHz assume an ideal driver.

| Design | H at 8 / 10 / 12.7 kHz | V at 8 / 10 / 12.7 kHz |
|---|---|---|
| `e914a2d42736` | 70 / 53 / 48 | 46 / 37 / 44 |
| `7432736f593c` (Crowe-X) | 73 / 69 / 63 | 57 / 53 / 59 |

Of 195 stored designs with usable data from 8 to 12.7 kHz, only 2 keep H at 70 deg or more with V averaging 40-60.
Both were solved only from 4 kHz up. This is an archive-wide gap, not just a December one.

### 3.3 What L_spk follows

Spearman against `L_spk`, lower is better. "Axial" is the throat-to-cone distance, which is essentially horn depth.

| Cohort | n | Axial | F |
|---|---:|---:|---:|
| Recent 8 | 8 | **0.98** | -0.24 |
| EPW8 12-inch, F < 1 | 21 | **0.83** (p 3e-6) | -0.35 |
| EPW8 12-inch, all | 26 | 0.47 | -0.15 |
| EPW6 12-inch (separate cohort) | 11 | **0.78** | 0.01 |

This is correlation found after looking, and low depth is not sufficient: `9398657f75fe` is shallow and scores 3.56.
Job F4 tests it on a new horn. Separately, a matched pose test shows 50 mm more vertical spacing costs 0.105. The
10-inch box moves the cone 39 mm closer, which predicts 0.08 of its typical 0.11 advantage. **Most of the "10-inch
advantage" is probably spacing, not cone size.**

### 3.4 SYS-18 cannot separate good horns from bad ones here

- The score checks +/-40 deg for a drop over 6 dB. A horn that meets the 50 deg vertical target is already 6 dB down at 25.
- Simple two-source arithmetic puts the first null for 346 mm spacing at 38 deg at 800 Hz and 26 deg at the top of the band.
  Clearing +/-40 deg across the band needs about 236 mm, which a 311 mm tall horn stacked over a 10- or 12-inch cone cannot reach.
- The detector's own contract says +/-20 deg. There, `a6b3` 12-inch and FAV-009 12-inch are among 3 that pass. `e914` still fails (7.8 dB).
- All 9 SCREEN_ONLY cases, including the best `L_spk` cases, are there because on-axis ripple exceeds 3 dB. That is a warning, not a near-pass.

I am not proposing to loosen the gate. The owner should decide what it is meant to test (D3).

## 4. Winners and stops

| Design | Decision | Why |
|---|---|---|
| `dd78be3866b6` | **Installed check, 10-inch** | Missed by the audit. H 80.4/2.45, V 52.0/2.13, 452 mm, best 12-inch `L_spk` (2.689). HF unknown |
| `7432736f593c` | **HF check, then installed check** | Missed by the audit. Wobble 2.41, 214 mm deep, holds HF far better than `e914`. Weak points: H 74.3 and V 55.2 sit just outside the windows, 511 mm wide, loading 0.36 (below 0.5) |
| `84318028b75d` | HF check only | Wobble 1.88 and `L_spk` 2.855: better than `e914` as a system, nearly as steady |
| `e914a2d42736` | **Neither, for now** | Keep as the 900 Hz-8 kHz reference. Already verified. Print only if the owner wants a measurement-rig test piece |
| `4086`, `0e53`, `6fb3` | Neither | A 10-inch solve would predictably gain about 0.11 and change no decision |
| `31fa`, `d186` | Hold | `d186` gets an HF check as the 420 mm representative |
| `a6b3` 10-inch | Reference only | 6.1 deg wobble breaks the one-constant-angle rule |

**Stop:** `f95f7c`-basin wobble searches, `b0a825`, compact CL1/CL3 including BO arm 4, and BO arms 2 and 3. Arm 2's
CMA half has already run (120 rows, best 2.865), so its plan is stale. I also dry-ran BO on `f95f7c`: it admits 250
rows, but its first proposal predicts 0.945 [0.26, 1.64] against an incumbent of 0.590. It has no useful signal there.

## 5. Budget challenge

| Audit job | My ruling |
|---|---|
| T0-1 verify 4 finalists | **Cut.** `e914` is done. 44 comparable pairs moved between -0.17 and +0.06, so the 2.6 deg gate could not realistically fail |
| T0-2/3/4 10-inch `e914`, `4086`, `6fb` | **Replace** with `dd78` 10-inch and `7432` 12-inch |
| T1 three CMA runs, 6.5 h | **Cut.** It optimises a band that hides the HF failure, for gains below the 0.11 deg meaningful step |
| T2-3 narrow box | **Defer** until a horn passes the HF check |
| T2-4 `aperture_blend_mm` | **Cut. Not runnable:** the key is sanctioned but no code implements it (ISSUES 4.6/G4 open) |
| Option B, 7-12 h | Measured rates give about **3-5 h**. Still not worth running, for the reasons above |
| Option C, 8 h | **2.6 h** at measured cost. Best use of search time once its gates clear |

## 6. Revised schedule

Planning table: [`data/revised_queue.csv`](data/revised_queue.csv). **Not a runnable queue.**

**Now, CPU, parallel.** C1 persist scores (Lane S). C2 let the installed runner find nested run folders: today it refuses
`dd78`, and `7432` is nested too (Lane A, needs approval as a code edit). C3 preview lower poses (placement lane).

**Firm GPU, serial, 37 min (46 with 25 % margin).**

| Job | What | Min | Gate or stop |
|---|---|---:|---|
| F1 | HF pass, 8 designs outside the Dec 13 cohort | 12 | Stop at 20 min or 2 refusals |
| F2 | Verify 3 old horns: `4f95`, `5605`, `9d5f` | 3 | Settles section 3.1 on a dense grid |
| F3 | `dd78` 10-inch installed | 8 | After C2. Expect about 2.58 |
| F4 | `7432` 12-inch installed | 8 | After C2. Prediction below, fixed in advance |
| F5 | S3 cached replay | 6 | Any new installed solve or row mismatch: S3 stays unsigned |

**F4 prediction.** The depth fit extrapolates to about 2.35, plus about 0.05 for a taller horn. At or below 2.73 supports the depth
hypothesis. At or above 2.92 refutes it. In between is inconclusive.

**Conditional GPU, up to 4.4 h. None may start without its owner decision.**

| Job | What | Hours | Needs |
|---|---|---:|---|
| K1 | Best of F3/F4 at 2-3 lower poses | 0.4 | D3, dispatch grant, Lane S evaluator wiring |
| K2 | HF-aware search from `7432`, 60 evaluations | 1.4 | F1 and a reviewed 12.7 kHz fitness (D1 decided). Stop if no gain after 30 |
| K3 | `speaker_v1`, one 60-candidate segment | 2.6 | S3 signed, D2, D4, and a parent that passes 12.7 kHz. Count solved rows, not exit codes |

Do not run K2 and K3 together. If F1 shows no family holding up above 8 kHz, go to geometry research, not search.

### Owner decisions

- **D1. DECIDED by the owner, 2026-12-14: the angle must hold to 12.7 kHz.** 16 kHz is reported, not gated. The whole
  `e914` family fails this (H 48 deg at 12.7 kHz). Historical F and W1 keep their 8 kHz band and identity; a search to
  12.7 kHz needs its own fitness id. Not yet set: the allowed wobble from 8 to 12.7 kHz. The Dec 13 check used 6 deg RMS.
- **D2. (Owner adopted 900 Hz as reference, 800-1200 Hz for system work, 700 Hz conditional.)** Original question: Allow 700 Hz, or fix 900 Hz per the Home goal? Today's 800 Hz is the edge of the allowed range. Finalist-family
  loading is already below 0.5 near 780 Hz (0.45 for `4086`), so I recommend 900 Hz.
- **D3. What SYS-18 should test.** Keep +/-40 deg, use the contract's +/-20, or set a listening window. The new freestanding placement rule is the real lever.
- **D4. CORRECTED the same day. Keep the fixed rule as control; the free-delay "gain" is not real.** This review first
  said the fixed rule costs 0.44-0.62 `L_spk`. Over 35 cases, the free optimum buys that score by cancelling the sound in
  the listening window: median 9.1 dB inside the seated window and 23.5 dB within +/-20 deg. `L_spk` cannot see this, so a free
  delay must never be selected on it. A constrained search is the useful mode: see section 8.
- **D5. Compact.** Stop, or fund geometry research. I recommend stopping GPU work.
- Still open from the audit: driver and woofer choice, 466 mm cabinet or 420 mm box.

## 7. Reproduction

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:HORNLAB_GPU_LOCK="refuse"
$D="docs\evidence\acoustic_audit_senior_review_2026-12-14\scripts"; $B="runs\analysis\senior_review_2026-12-14"
.venv\Scripts\python.exe $D\replay_all_responses.py $B\list.txt $B\full.csv   # 69 853 responses, 66 s: C4-C8
.venv\Scripts\python.exe $D\corridor_tables.py            # C6, era tables
.venv\Scripts\python.exe $D\grid_parity.py                # same-grid, drift (C14), screen/verify shift
.venv\Scripts\python.exe $D\common_grid_by_size.py        # section 3.1 table
.venv\Scripts\python.exe $D\score_installed.py $B\scores.json   # C9-C12, 63 scored and 1 refused
.venv\Scripts\python.exe $D\installed_pairs.py            # 10/12-inch pairs, 700 Hz, delay
.venv\Scripts\python.exe $D\system_drivers_and_census.py  # C1-C3, C13, C16, SYS-18 angles, section 3.3
.venv\Scripts\python.exe $D\hf_band_scan.py               # section 3.2 counts
```

Key inputs: `lanes/HF_CHECK.md`, `S2_readout_v2.md`, `runs/20261211T160728Z-screen-b0a825/search.ndjson` (rows 24, 40-42, 43-91),
`cache/speaker_cases/*/*/score.json`. The raw replay is in `runs/analysis/` (git-ignored); designs at 3 deg or less are in
[`data/corridor_worst_le3.csv`](data/corridor_worst_le3.csv).

**Live state at 11:55 ET:** no GPU lock, no solver process. Another lane ran `home_hf16k_2026-12-14` this morning. Its
second run, `20261214T164853Z-verify-cc4c41`, says "running" but stopped after meshing. Check with that lane before F1.

## 8. Added 2026-12-14 afternoon: alignment modes

Report-only study, `hornlab_search/system/alignment_study.py`. Historical scores are unchanged. 35 stored EPW8 cases; medians:

| Mode | L_spk | Worst cancellation, seated | Worst, +/-20 deg | Pass SYS-18 at +/-20 |
|---|---:|---:|---:|---:|
| Fixed v2 rule | 2.89 | -3.8 dB | -7.0 dB | 2 |
| Fixed, 900 Hz only | 3.05 | -4.3 dB | -10.5 dB | 1 |
| **Constrained** (seated -3 dB or better, on-axis ripple 3 dB or less) | **2.69** | **-2.4 dB** | **-5.6 dB** | **17** |
| Free (diagnostic only) | 2.20 | -9.1 dB | -23.5 dB | 0 |

- So +/-20 deg SYS-18 **can** be passed by the existing layouts with realisable settings. +/-40 deg still cannot.
- The passes are narrow: 5.3-5.9 dB against a 6 dB limit. 34 of 35 chose the +2 dB horn-gain edge of the grid, so the optimum is not bracketed.
- Horn ranking changes: fixed against constrained rho is 0.64. Do not pick horns by `L_spk` under the fixed rule alone.
- 900 Hz is worse than 800 Hz for nulls at today's spacing. Its case rests on driver loading and protection, not on directivity.
- **Phase sign.** Vertical propagation fits `exp(-iwt)` with at most 11 deg error; the other sign misses by at least 121. Stored positive "horn delays" are
  physically woofer delays. Magnitudes and `L_spk` are unaffected. These are relative values for an ideal drive, not hardware settings.

## 9. Added 2026-12-14 afternoon: the driver exit

Every December Home horn assumes a 36 mm exit at 2 deg, and that family's generator **refuses any other**. The owner asked whether other exits change
the high band. Same Crowe-X body (`7432736f593c` knobs), nothing retuned, matched spherical source, one solve each:

| Exit | Half-angle | H at 8 / 10 / 12.7 kHz | V at 8 / 10 / 12.7 kHz | H wobble, 0.9-12.7 kHz | Re z at 900 / 1200 Hz |
|---|---:|---|---|---:|---|
| **25.4 mm (1 in)** | 2 | **75 / 76 / 75** | 59 / 59 / 56 | **1.92** | 0.16 / 0.30 |
| **25.4 mm (1 in)** | 7 | **75 / 76 / 74** | 59 / 59 / 56 | **1.90** | 0.16 / 0.28 |
| 36 mm (1.4 in) | 2 | 73 / 69 / 63 | 57 / 53 / 59 | 3.11 | 0.36 / 0.62 |
| 36 mm | 7 | 73 / 69 / 59 | 56 / 55 / 56 | 3.40 | 0.33 / 0.54 |
| 36 mm | 14.5 | 72 / 69 / 58 | 57 / 59 / 54 | 3.55 | 0.30 / 0.46 |

- **Exit size is the lever. Exit angle is minor**, and wider was slightly worse. This agrees with Track D (Dec 1), which tested angle at 36 mm only.
- The physics agrees: a flat 36 mm source narrows below 80 deg at about 10.4 kHz by itself, a 25.4 mm source at about 14.8 kHz.
- **The cost is loading.** At 900 Hz the 1-inch throat sees less than half the resistance, and both miss the 0.5 target. V is also 56-57 deg, outside 45-55.
- **1 inch at 900 Hz is a real product class.** BMS 4550 datasheet: 25.4 mm throat, 800 Hz recommended crossover, 80 W AES. No exit angle was found for it.
- Limits: one body, an ideal source, screen fidelity, no measured driver. Above the first radial mode (about 11.6 kHz at 36 mm, 16.5 kHz at
  25.4 mm) the ideal source is less trustworthy, which favours the smaller exit again.

**Research recommendation.** Make the driver exit an explicit design choice before any further Home search. First question: can a 1-inch Crowe-X body recover
loading to 0.5 by 1-1.2 kHz while keeping 75-76 deg?

## 10. Added 2026-12-14 afternoon: jobs F1-F4

| Job | Result |
|---|---|
| F1, HF pass, 8 horns | Only Crowe-X holds. Deviation above 8 kHz from each horn's own steady angle, H / V: `7432` 5.6 / 1.9 deg, `9d499c` 6.0 / 2.0, best old horn `4f95` 15.1 / 11.9, the five December horns 20-23 / 9-14 |
| F2, dense check of old horns | `4f95` 2.55 deg, `9d5f` 2.72. `5605` did not run: its family needs a different command. Not needed for the conclusion |
| F3, `dd78` 10-inch | `L_spk` **2.546** (expected about 2.58). On-axis ripple 3.14 dB, so SYS-18 is SCREEN_ONLY |
| F4, `7432` 12-inch | `L_spk` **2.414**, inside the pre-registered "supports" range (2.73 or less; point estimate about 2.40). SYS-18 fails |
| F5 | Removed before it started. It belongs to Campaign S |

`7432` is now the best EPW8 installed score, ahead of `dd78` 10-inch and `a6b3` 10-inch (2.638), using the larger woofer. The shallow-horn prediction held on a new
horn family. That is one confirmation, not proof of cause. **`L_spk` normalises each driver at the crossover, so it cannot see this horn's weak loading** (0.36 at
900 Hz). Treat `7432` as a lead with a known loading and angle defect, not a winner.

`7432` at 900 Hz under the fixed rule scores 2.650. Constrained alignment gives 2.176 at 800 Hz but still misses +/-20 deg by 2.6 dB, because its 368 mm
vertical spacing is the largest here: spacing, not depth, is what it needs next.
