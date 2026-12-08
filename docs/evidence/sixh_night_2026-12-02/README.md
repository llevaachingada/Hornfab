# Six-hour horn discovery night — campaign record | 2026-12-02

Status: **executed**. GPU wall-clock campaign launched 2026-12-02 20:45 local, detached, keep-awake held
by `tools/night_queue/queue.ps1`. Parent orchestrator owned all queue writes and git; geometry code
extension was written by `horn-geometry` under parent-specified scope. Nothing here is an
installed-system or real-driver claim: all numbers are screen-tier ideal-source BEM (36 mm round
source, 10 m, balloon DI) unless explicitly marked `verify`.

## Identity

| item | value |
|---|---|
| night file (live) | `runs/nights/horn6h_2026-12-02.yaml` |
| queue log | `runs/nights/queue_horn6h_2026-12-02.log` |
| summary rows | `runs/nights/horn6h_2026-12-02/summary.jsonl` |
| job logs | `runs/nights/horn6h_2026-12-02/<job id>.log` |
| launch | `tools/night_queue/launch_detached.ps1` → `queue.ps1 -Nights horn6h_2026-12-02` (WMI detached, keep-awake) |
| HEAD at launch | `0834d152` + parent's uncommitted GUI/docs work (no generator file modified except the new v2 module) |

Queue wrapper cutoff was rejected at launch: `queue.ps1 -Cutoff` is same-day-only, and `02:45` read as
already-passed ("cutoff 02:45 reached; NOT starting horn6h_2026-12-02"). The night therefore ran with an
explicit bounded job list and per-job `timeout_s`, no wall-clock cutoff in the wrapper.

## Admission and preflight evidence

Size policy (mandatory size5, `enforce: false`, `max_utilization: 1.30`, `sanity_max_mm: 1200`,
`soft_penalty {weight 1.0, tolerance 0.05}`) was validated on every resolved config through
`-m hornlab_search.search.campaign_size_policy --config` at prepare time and again by the night
`--dry-run` (which also runs the size check per job). Final dry-run exit 0, 31 jobs.

Three documented **owner-approved 1.10x exemptions** were used, each carrying the recorded reason
verbatim, and only for the pre-existing compact `room_400box_80x50_hconst_hf1440_v11cd_2026-12-01`
brief family and the 2026-11-30 `home400B` brief B:
`owner-approved 2026-11-30 compact box 400x340x250, size5 soft cost kept, hard ceiling 1.10x instead
of 1.30x; applied 2026-12-01 to the owner-directed 80x50 H-priority brief (same box)` and
`room_landscape_80x60_700_hf1440_v11cd_home400B carries its own owner-approved 1.10x ceiling
(2026-11-30) ...`. No new geometry was admitted above 1.10x in those arms; the widest realized design
there is 400x330x265 (u 1.06).

CPU preflight actually run (all exit 0, pasted in the job logs / this session):

- `tools/shape_check.py` on every new or edited config (seed meshes, DOF under cap, envelope,
  round driver coupling): FAV008 v1 size5 seed `5639/8900, 500x390, 281 mm`; FAV008 v2 seed
  `5582/8900, 500x390, 282`; FAV008 v2 continuation-seed `5503/8900, 500x390, 284`;
  R-OSSE `371→3590 dof/371x330x247`, `385→3681/385x330x248`, `400→3781/400x330x250`,
  `w400_as084→3879/400x330x265`, `w400_ar040→3739/400x330x244`; R-OSSE focused-CMA seed
  `3760/400x330x253`; V5 doses `--geometry-only` all `411x292x206` (internal relief only).
- Seed reconstruction: FAV008 v1 size5 seed reproduced the historical seed J exactly
  (**6.242077**), and the v1 interior arm reproduced the historical best to 4 decimals
  (**4.5535695** vs 4.5535703) — the historical design and score identity are reproducible today.
  R-OSSE control reproduced the historical finalist design hash **fe4c45e1dbcc** and J 6.2486.
  V5 control reproduced the replay forecast 10.1775 exactly.
- Night dry-run: `tools/run_campaign_night.py --night runs/nights/horn6h_2026-12-02.yaml --dry-run`
  exit 0 at every splice; all path-valued flags validated; per-job size-policy lines printed.
- New generator extension (`fav008_roll_v2_family`) offline tests:
  `pytest tests/test_family_registry_and_directional_throat.py -o addopts="" -q` → **11 passed**;
  v1↔v2 parity at v1-shared knobs: record digest `512e7153e61576d3…` identical, inner and outer
  point arrays bit-identical; v1 refuses `h_entry_frac 0.45`, v2 refuses `0.63`; v1 implementation
  digest pin `9094e3db…` unchanged; v2 implementation digest `3afbe434…`. Registry lists updated,
  `bo_surface_families()` untouched.

## Arm results (screen tier, J comparable only within an arm's own brief)

| arm | seed J | best J | valid evals | wall s | stop |
|---|---|---|---|---|---|
| FAV008 v1 interior (size5 copy of the 2026-11-30 study) | 6.2421 | 4.5536 | 36 | 1536 | watchdog `bound-pinned: 3/6 of the top 6 sit at the high limit of g_h_entry_frac [0.15,0.4]` |
| FAV008 v2 widened box (H/V entry caps .62/.62/.55) | 4.5536 | **3.7520** | 55 | 2188 | ok |
| FAV008 v2 second seed (same box/seed knobs, CMA seed 55501) | 4.5536 | 4.1344 | 51 | 2331 | ok (robustness arm) |
| FAV008 v2 resume (cumulative 115) | — | **3.7520** | 64 | 2576 | ok |
| FAV008 v2 resume (cumulative 175) | — | 3.7520 | 108 of 175 counted | 180 (cap) | `strict_draw_cap` (120-attempt ceiling reached; 12 draws not admitted) |
| FAV008 v2 continuation from the widened best (fresh CMA, seed 91354) | 3.7520 | **3.6176** | 81 | 3925 | ok |
| FAV008 v2 second continuation (fresh CMA, seed 91355, sigma 0.09) | 3.6176 | 3.6176 | 37 | 1627 | watchdog `bound-pinned: 3/6 of the top 6 sit at the low limit of g_rho_v_mm [12, 28]` |
| R-OSSE width 371 → 385 → 400 (brief B, `home400B`) | 5.3567 | 5.0181 | 1 each | 25/45/47 | ok |
| R-OSSE width 371 → 385 → 400 (strict hconst brief) | 6.2486 | 5.6737 | 1 each | 22/23/22 | ok |
| R-OSSE H-termination doses at w400 (hconst): apex_shift .80 / .84, apex_radius .40 | 5.6737 | 6.2930 | 1 each | 40/41/41 | ok (all worse) |
| V5 true waist control (hconst brief) | — | 10.1775 | 1 | 29 | ok |
| V5 single doses: depth .16 / recovery .70 / crest 8 / shoulder 42 / waist .18 | 10.1775 | 9.5053 | 1 each | 51/51/50/51/50 | ok |
| V5 shoulder 44 and recovery .70+shoulder 42 / recovery .80+shoulder 42 | 10.1775 | **9.3523** | 1 each | 51 | ok |
| V5 CMA from control, 3 knobs, sigma 0.10 | 10.1775 | 9.5988 | 31 | 1043 | ok (budget) |
| V5 local CMA from the best dose, sigma 0.08 | 9.3523 | **9.3037** | 21 | 485 | ok (budget) |
| R-OSSE focused CMA (plain v2p, width/H-angle/apex_shift) | 5.8254 | 5.8254 | 26 | 527 | ok (budget) — see negative finding N4 |
| Home12 12-inch QD seed control | — | 7.7645 | 1 | 39 | ok (held pilot: seed only) |
| Home10 10-inch QD seed control | — | 11.5144 | 1 | 39 | ok (held pilot: seed only) |

## FAV008 independent rollover — the main discovery

The v1 declared box was the limit, not the physics. `fav008_roll_family.py:12,60` refuses any search
hi above the declared `KNOBS`, so the 2026-11-30 run's 36/180 stop was a **search-domain** wall; the
frame math stays monotone-feasible to ~0.95–1.0 per axis. Tonight's v1 interior re-run reproduced the
same optimum and the same wall (watchdog pin at `g_h_entry_frac` hi 0.40 after 36 valid), which is the
control that justifies the versioned extension.

`fav008_roll_v2_family` (new module, kernel untouched, own digest, registered, not BO-admitted) widens
only the three entry/exit fraction caps to .62/.62/.55. Seeded at the v1 best, it improved
**4.5536 → 3.7520** (−17.6 % J within the same brief `a674ef42…`, same 500x390 mouth, 5503–5768 DOF).
J decomposes as constancy 1.198, rip 0.310, distd 0.478, flat 0.443, di_roughness 0.391, diag 0.251,
flat_cv 0.230, dislope 0.135, cov 0.043, load 0.000; `size_penalty` 0.0, `size_utilization` 1.0.

Best design `099892745abd` (n=117), measured size record `mesh-size-v1-d76c3933…`: bbox
**494.1 x 390.0 x 283.9 mm** (`mouth_aperture` 494.06 x 388.34, `product_fit: inside`,
`max_utilization` 0.99999, 5503 DOF). Depth uses 94.6 % of the 300 mm product box and the mouth height
is pinned at the kernel's 390 mm cap — this design consumes the product box; it is not a small horn.


| band | H width (deg) | V width (deg) | DI (dB) |
|---|---|---|---|
| 700 Hz | 99 | 112 | — |
| 1.0 kHz | 81 | 71 | 10.6 |
| 1.26 / 1.4 / 1.59 kHz | 83 / 83 / 85 | 58 / 58 / 56 | — |
| 2.0 kHz | 85 | 56 | 11.6 |
| 2.5 / 3.15 / 4.0 kHz | 77 / 83 / 80 | 61 / 54 / 52 | 12.0 @4k |
| 5 / 6.3 / 8 kHz | 77 / 77 / 74 | 59 / 60 / 61 | 11.4 @8k |

Scalars: bw_h_mean 85.9, bw_v_mean 75.7, DI mean 10.66, SPDI mean 9.66, SPDI range 6.01 dB,
flatness 5.18 dB, ripple 1.54 dB, f_load 828 Hz, lfp50 720 Hz, min ReZ 0.953, 0 H/V multilobes,
`di_source: balloon`. For comparison the historical v1 best had H ≈ 79/78/79 at 1.065/1.37/1.76 kHz and
72 at 2.27 kHz, min ReZ 0.958, lfp50 815 Hz: the v2 design is wider and flatter through the crossover
band, not merely a lower score.

Parameter saturation (top-6 fraction of the widened box): H entry 0.76–0.86, H exit 0.64–0.74,
V entry 0.64–0.77, join_d 0.64–0.76, join_v 0.43–0.63, v_angle 0.35–0.50, join_h 0.20–0.36,
rho_v 0.11–0.35. **The optimum is a plateau above the old wall, not at the new wall** — the extension
revealed a real interior optimum, and remaining headroom exists on the low side of `g_join_h_mm` and
`g_rho_v_mm`, not on the entry/exit caps.

Robustness: a second CMA seed from the identical start (4.1344 after 51 valid) also beats the v1 wall
optimum (4.5536) but does not reach the first seed's 3.7520. The *direction* of the gain is
reproduced, the *magnitude* is seed-dependent (~9 % vs ~18 %), so 3.7520/3.6176 are single-seed bests
and must not be quoted as an expectation.

## Verification of the leading FAV008 design

`verify_fav008_v2_best` re-solved the best design of the first widened arm (`099892745abd`) at verify
fidelity: screen J 3.75203 → verify J 3.96831, `DI source: balloon`, 0 failed. **The two J values are
not comparable**: the verify grid has 29 frequencies instead of 18 (the verify band is still
350–8000 Hz), and the night log notes that with the current band/caps the verify *mesh equals the
screen mesh*, so verify adds frequency/balloon resolution only. Verified coverage (H/V deg, DI dB):

| Hz | 1.0k | 1.26k | 1.59k | 2.0k | 2.5k | 3.15k | 4.0k | 5.0k | 6.3k | 8.0k |
|---|---|---|---|---|---|---|---|---|---|---|
| H | 83 | 78 | 87 | 76 | 77 | 82 | 81 | 76 | 77 | 74 |
| V | 73 | 66 | 55 | 50 | 61 | 55 | 61 | 58 | 60 | 61 |
| DI | 10.4 | 11.1 | 11.4 | 12.3 | 11.8 | 11.7 | 12.1 | 12.5 | 11.8 | 11.4 |

Verify scalars: bw_h_mean 85.1, DI mean 10.71, SPDI range 6.09 dB, flatness 5.80, ripple 1.51,
f_load 896 Hz, no multilobes. **No claim is made above 8 kHz** — the verify grid still stops at 8 kHz,
so the 10.7–16 kHz source-dependent behaviour of this family is untested tonight.

## Compact R-OSSE (gentle waist v04 z22/e50/r17.5)

Width-only is realisable in the existing registered v2p law (`g_width_mm`), changes the design hash,
and keeps the throat/source and normalized termination invariants; it is a complete geometry variant,
not an isolated roll.

Under the strict H-priority brief (`room_400box_80x50_hconst…`, H corridor 75-85 from 900 Hz,
V 45-55 from 1.5 kHz, constancy strict, cov weight 2) width 371→385→400 mm gives
**6.2486 → 5.9167 → 5.6737**, monotone, with size utilization 1.011 (depth 250 mm) and size penalty
0.049 J. The control reproduces the historical finalist hash `fe4c45e1dbcc`.

Coverage at 400 mm (`a28ca5519000`): H 74 at 1.0 kHz, **68/68/73 at 1.26/1.4/1.59 kHz**, 73 at 2 kHz,
78 at 2.5/3.15 kHz, 76 at 4/5 kHz, 80/80 at 6.3/8 kHz; V 68/68/58/58, 55-57 mid, 51/47 at 6.3/8 kHz.
DI 10.3/11.9/12.4/12.5 at 1/2/4/8 kHz; flatness 4.85, ripple 1.60, f_load 1065 Hz, min ReZ 0.572.

**The 1.26–1.6 kHz narrowing does not resolve with mouth width.** 371→400 moves it by only +2 deg
(66/66/66 → 68/68/68) while J gains ≈ 9 % through f_break (857→794 Hz), flatness, and the DI/spread
terms. H termination doses all made it worse: apex_shift .7804→.80 → 6.179, →.84 → 8.752;
apex_radius .318→.40 → 6.293. The mouth-termination hypothesis is therefore not supported at this dose
range; the seed already sits near a sharp local optimum in that direction.

## RX V5 true waist

Control under the strict hconst brief is 10.1775 (acoustic 9.860 + size 0.317; realized
411 x 292 x 206 mm, u 1.028 against the 400x340x250 box; replay-forecast 10.1775 confirmed by the real
solve). J is dominated by `diag` 6.70, `dislope` 3.98, `distd` 1.74, `constancy` 1.57 — the V5 seed is
diagnostic-poor, not loading-poor.

Single-knob doses (one change each, all V-plane-neutral by construction at φ=90):
shoulder 42 → 9.5053, shoulder 44 → **9.3528**, recovery .70 → 9.8297, recovery .70+shoulder 42 →
9.3523, recovery .80+shoulder 42 → 9.4298, depth .16 → 10.3844, crest 8 → 10.4175, waist .18 →
10.4097. The useful lever is `g_dt5_shoulder_deg` (V-relief shoulder), which widens H at 5–8 kHz
(6.3k 70→73, 8k 65→70 at 42 deg; 71/74 at 44 deg) with V unchanged (43/41/42 mid-high band). Total
**10.1775 → 9.3037** (−8.6 %) for the local CMA arm `4363ae40f67f`; H 74 at 4 kHz, 73/71 at 6.3/8 kHz.

V5 verify (`verify_v5_local_best2`, `4363ae40f67f`): re-solves at verify fidelity, 0 failed,
verify J 10.63094 — and the tool explicitly reports **"J is NOT comparable with the source run's J
(different band and grid)"** (29-frequency verify grid). The V5 candidate is therefore
*reproducible*, and its verify-tier score is recorded, but no screen→verify J gain is claimed.
An earlier attempt at the same verify (`verify_v5_local_best`) failed with exit 2 in 1.7 s because
`verify` does not accept `--size-policy-exception`; no GPU work was lost and the job was re-queued
without the flag under a new id.

## Negative and inconclusive findings (Design Intelligence ledger candidates)

- **N1** FAV008 v1's 0.40/0.43/0.40 caps are a *search-domain* wall, not a physical one; a run that
  stops there says nothing about acoustic infeasibility. The same best J is reproduced exactly one
  year-quarter later under a size5 brief, so the historical 4.5536 is an artefact of the box.
- **N2** Mouth width 371→400 mm does **not** lift the compact R-OSSE 1.26–1.6 kHz H narrowing
  (66→68 deg); the J gain is real but comes from f_break, flatness and DI terms. Keele mouth-size
  waistbanding is not the controlling mechanism here at this dose.
- **N3** H mouth termination sharpening (apex_shift up) and larger lip radius both *degrade* J
  monotonically at 400 mm (−9 % and +11 % respectively at the tested doses). The seed termination is
  at a sharp local optimum; do not re-run midbody/termination CAMAs expecting the dip to close.
- **N4** The R-OSSE focused CMA (`v04_hthroat__w400__cma_width_ah_ashift.yaml`) was built from
  `rd2c_B_v04.yaml`, i.e. the plain `sculpted_rosse_dir_v2p` row **without** the `h_waist` term. Its
  seed J 5.8254 and best 5.8254 are therefore a different construction from the v04 hthroat arms and
  must not be compared with 5.6737. Internally the CMA found no improvement over its own seed in 26
  evals. Recorded as a provenance error caught at review, not as a mechanism result.
- **N5** V5 CMA from the control (sigma 0.10 over shoulder/recovery/crest) needed 31 evals to reach
  9.5988 — worse than a single pre-identified dose at 9.3528. Cold CMA from a mediocre seed is a poor
  way to exploit a discrete mechanism; dose-scan first, then refine locally.
- **N6** V5 depth, crest radius and waist position doses all degrade J (+0.21 to +0.24). Only the
  shoulder relief helps. This is consistent with KH-024/KH-025 applying above 8 kHz, which this screen
  grid does not cover; no 10.7–16 kHz claim is made.
- **N7** Home12/Home10 QD pilot stayed HELD: gate G1 (24–40 digest-verified occurrences with
  FAV003/FAV008/RX/measured references) and G2 (v11 adversarial replay harness, which exists for
  v7/v9 only) cannot be closed tonight, and G3 requires authorized seed solves under the pilot's own
  release. Only the two seed controls were run (7.7645, 11.5144) as held-pilot cost evidence; **no
  CMA vs CMA-ME comparison was started**, and no one-arm superiority claim is possible.
- **N8** BoTorch/TuRBO stayed closed: no size5 total-J cohort reaches the ≥100 usable rows parity
  floor for the new identities, and no approved interpreter has BoTorch *and* `ribs`. The paused BO
  night was not released.
- **N9** (superseded by N10) The widened box appeared to have a second wall on the low side: the
  second continuation was stopped with 3/6 of its top 6 at `g_rho_v_mm` [12, 28]. That appearance did
  not survive the follow-up arm.
- **N10** Opening `g_rho_v_mm` to [6, 28] (`fav008_roll_v3`, 60 valid, sigma 0.10, seeded at the
  plateau) produced **no design below 13.2 mm** and no J gain (best = seed 3.61756). The earlier
  low-wall pin was a 6-sample artefact, and the v2/cont plateau is a genuine local optimum rather than
  a bound artefact. Designs at 6-12 mm are geometrically admissible (kernel floor `rho_v > 3.0`) but
  the objective does not want them. Evidence: `docs/evidence/fav008_v3_2026-12-03/README.md`.

## Candidates for printing / next verification (evidence-bounded)

1. **FAV008 v2 `099892745abd`** — 494 x 390 x 284 mm, in the 500x390x300 box (mouth height pinned at
   the 390 cap), 5503 DOF, verify re-solve OK, balloon DI 10.4–12.5 dB, H 76–87 deg across 1.26–8 kHz,
   V 50–66 deg, no lobing, min ReZ 0.953, f_load 828–896 Hz. This is the strongest *mechanism* result
   of the night and the only design with an explicit verify re-solve. It is a **large** 12-inch-class
   horn that consumes the whole box; it is a candidate for CAD review, not yet for printing (no
   mounting/rib/wall-thickness study, 3 mm shell, `manufacturing_feasibility: unassessed`).
2. **FAV008 v2 `f6e78dbf6df2`** (cont arm, J 3.6176, screen only) — same mouth, depth ≈287 mm; lower J
   than (1) but never verified and it is the design whose neighbourhood hit the `g_rho_v_mm` low wall.
   Verify before any promotion.
3. **RX V5 `4363ae40f67f`** — 411 x 292 x 206 mm (u 1.028 against the 400x340x250 box), verify re-solve
   OK, H 70–77 deg 1.26–5 kHz, 73/71 at 6.3/8 kHz, V 41–45 above 3 kHz. Compact and worth a follow-up
   arm, but J is diagnostic-dominated (`diag` 6.70) and no measured system context exists.
4. **R-OSSE width-400 `a28ca5519000`** — 400 x 330 x 250 mm, J 5.6737 under the strict hconst brief,
   the smallest of the four, but min ReZ 0.572 and weak flatness/constancy terms. Mechanism evidence,
   not a print shortlist.

## Next-step geometry headroom (from saturation, not from guesswork)

- FAV008 v2 entry/exit caps are **not** binding (top-6 at 0.64–0.86 of the widened box) — do not widen
  them again.
- The low side is binding: `g_rho_v_mm` [12, 28] hit its low wall in the second continuation
  (3/6 of the top 6), and `g_join_h_mm` sits at 0.20–0.36. A future **v3** extension should lower
  `g_rho_v_mm` (and possibly `g_join_h_mm`) under the same versioned-module + parity-test discipline;
  this was not attempted in the six-hour block.
- Correction recorded before the v3 arm: `g_rho_v_mm` is the **mouth-side V rim rollover (return)
  radius** (`_fav008_roll_v1.py:40,44`), not a throat entry dimension — the throat is the fixed
  r=18 mm source (`:31,34`), and "entry" in the family KNOBS is a naming artefact. Reducing it
  steepens the V body and is therefore expected to **widen** an already-too-wide V corridor
  (V 62/59 deg at 1.37/1.76 kHz against the 45-55 corridor), so the low-side pin is more plausibly a
  constancy/flatness trade than a coverage gain. The v3 arm runs as a predeclared *falsifier*; a 6 mm
  concave lip with a 3 mm wall offset is 2x the kernel floor (rho_v > 3.0 refused, measured) and gives
  an outer bead radius of exactly 3.0 mm — sharp, with no acoustic claim attached.
- R-OSSE and V5 remain 8 kHz-limited in the grid they were given; any 10.7–16 kHz claim needs a wider
  verify band and the source-model caveats recorded in the KH-024/025 lane.

## Tool observations (for the owning lanes)

- The runner watchdog stopped FAV008 v1 at exactly the same wall as the historical night and stopped
  cont2 at the `g_rho_v_mm` low wall — the pin rule works and produced two of the night's most useful
  findings.
- `verify` does not accept `--size-policy-exception` while `run`/`search` do; a queue entry that passes
  it fails in 1.7 s with exit 2. Asymmetric CLI surface, not a solver fault.
- The resumed FAV008 run reported 120 ndjson rows but `budget counts: valid … 108 valid of 175` and
  `attempts 108/120` with `stop: strict_draw_cap`. The 12-row difference is not explained by caching
  (`cached: False` for all rows) or duplicate design hashes (0 duplicates). Recorded, not guessed at.

## Compute accounting

Total GPU wall-clock: queue start 2026-12-03T01:45:34Z, last job end 06:49:27Z (local 20:45 → 01:49,
**304 min**, inside the 360-minute budget). 33 queue jobs: 30 `ok`, 2 `watchdog`, 1 `failed` (exit 2
CLI flag, 1.7 s, no solve). Summed per-job wall time 294.7 min. Measured rates: FAV008
38.3 s/candidate (120 evals, 3894 GPU-s, 94/h, 0 solver failures); R-OSSE 19.2 s/candidate; V5
33.1 s/candidate. VRAM baseline 1037–1148 MiB, peaks 1101–2878 MiB (verify balloon) on an 8188 MiB
card; no OOM, no `GPU busy` block, no retry, one solve at a time throughout.
