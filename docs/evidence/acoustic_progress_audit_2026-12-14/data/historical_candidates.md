# Historical candidates — pre-window and older archive archaeology

Audit lane: HornFab 14-day acoustic progress audit, read-only archive archaeology.
Frozen cutoff **2026-12-14T13:26:02Z**; window start **2026-11-30T05:00:00Z**.
No GPU, no solve, no mesh, no queue/production edit. Machine-readable companion:
`historical_candidates.json` (same folder).

**Question challenged:** do overlooked pre-window or older designs beat the 14-day winners on
measured physical metrics (H/V mean inside the corridor, worst-plane wobble, size, XO-band
loading), rather than on J alone?

## 1. Method and evidence tags

- **W1 = VERIFIED replay (this audit).** `measure_home` / `HOME_POLICY_V1` (profile
  `816cb3e56efdf5dd`) on the stored `response.npz` cuts, via
  `tools/analysis/rev6_w1_replay.py:84-130`. Profile definition:
  `hornlab_search/metrics/home_measurement.py:139-142` — H **900–8000 Hz**, V **1600–8000 Hz**,
  connected first −6 dB crossing, mean/RMS about the log-frequency level, windows H 75–85 /
  V 45–55. This is the same measurement used for the rev-6 finalists (`FINALIST_REVIEW.md:8-11`).
- **REPORTED** = archived `status.json` / `run.json` / evidence text; not re-solved or re-scored.
- **NOT TESTED / unsupported** = the stored band cannot support W1 (typed reason recorded).
- **Loading (this audit)** = stored `z_throat` real part, minimum over **700–900 Hz** and at the
  nearest 900 Hz bin (B2 method, `SEED_SHORTLIST_B2.md:32-33`). Screen grids can have only one
  bin in 700–900; it is then not a true band minimum.
- **Size** = solved mesh bbox with declared symmetry (`_dims_from_mesh`, `rev6_w1_replay.py:185-194`)
  unless marked REPORTED/doc. “Knob” size is a generator input, not an outer measurement.
- **J is never ranked across versions.** J_v7/v10/v11 and F (`home_w1_v1`) are identity labels only.
- All 25 candidate rows and the census summary are in `historical_candidates.json`. The main tables
  below carry the decisive ones.

## 2. Headline adjudication

**No overlooked pre-window or older design beats the recent Home finalist on the Home physical
criteria.** `e914a2d42736` is H 76.36 / 1.79, V 50.30 / 1.70, worst **1.791°**, 465.8 × 311.3 ×
286.2 mm (`FINALIST_REVIEW.md:17`; this audit reproduces 1.7914 exactly). The best **pre-window**
both-means-in-window candidate found is `570c5fce85a0` at **4.022°**, a 561 mm v7 horn; the best
**older in-window** candidate is `mrnp01` `34c1edbce8ec` at **3.288°**, still 1.50° behind and
101 mm wider.

**No old compact design rescues the compact cohort.** The recent compact J/F winner
`11f1bdb1a69f` is **not strictly eligible**: V mean 55.07 is 0.07° outside 45–55; its verify W1 is
H 78.96 / 4.15, V 55.11 / 4.24, worst **4.244°** (`FINALIST_REVIEW.md:38,53-55`; this audit).
The strictly eligible sibling `0bd4e9795ca3` is **4.352°** on the screen; its verify W1 is 4.237°.
No ≤355.6 mm old design found has a worst plane below **4.275°**: the best old compact seeds are
4.69, 5.91 and 6.19° (`SEED_SHORTLIST_B2.md:89-91`). A parallel-ledger cross-check also finds
`b8675f98dee6` at **4.214°** (verify, both means in window) — slightly better than the named
finalist, but still above the 4.0 gate (§5.8).

**Single-axis or system-context exceptions exist, but none is a promotion candidate:**

| design | axis where it beats a recent finalist | why it still loses |
|---|---|---|
| FAV-004 `d5667867185e` | V RMS **1.11°** screen (1.36° verify) vs Home 1.70° | H mean **63.27°**, 11.7° outside; 491.6 mm; 2-inch brief |
| FAV008 cont `f6e78dbf6df2` | worst **3.00°** vs compact 4.24° | V mean **58.19°** (3.19 outside); screen-only; 500 mm |
| `570c5fce85a0` (Nov 16) | worst **4.02°** vs compact 4.24/4.35° | 561 mm outer knob, v7 identity, loading 0.329 min |
| `a28ca5519000` (Dec 3) | worst **4.05°** at 400 mm | 80×60 brief (V 50–70); 400 mm, not ≤355.6 |
| FAV-009 `ade407ab4ebf` | installed EPW6 L_spk **2.200** (top of that cohort; no recent EPW6 comparator) | horn W1 worst 5.66°; EPW6/EPW8 never compared, so not a win over the EPW8 finalists |

**The newest J/F winner is not automatically the best horn.** The Home “winner” is one design class
of four within 0.11° (`FINALIST_REVIEW.md:27-30`), and the compact F winner is not the strictly
eligible choice (`FINALIST_REVIEW.md:53-55`). But on the actual physical metrics, the newest Home
finalist is genuinely ahead of every old candidate measured here — the challenge fails on W1,
size and loading, not merely on J.

## 3. Pre-window / older full-band candidates (W1)

W1 columns are **mean / RMS, degrees**, measured from the stored response by this audit. J is
archived and not comparable across rows with a different version/brief. **Evidence per cell:**
W1 = VERIFIED replay; J = REPORTED archived status/run.json; size = VERIFIED mesh bbox unless the
row says REPORTED/knob; loading = VERIFIED stored `z_throat` with the screen-grid caveat above.

| design (hash) | run | family / typology | date | H mean/RMS | V mean/RMS | worst | size W×H×D mm | load 700–900 min / @900 | J identity | why overlooked |
|---|---|---|---|---|---|---|---:|---|---|---|
| FAV-001 `4140768780f0` | `20261120T185832Z-verify-e5de4a` | FREEFORM / osse_rollback (Crowe-X OSSE) | 2026-11-20 | 72.42 / 4.15 | 59.88 / 3.26 | 4.15 | 587.4×450.3×263.5 | 0.300 / 0.376 | J_v11 **4.9939** verify; brief `c3ad3481e9c9` | H too narrow, V too wide; 587 mm; never in the 500 mm Home census |
| FAV-010 `29362ea758c4` | `20261126T115134Z-screen-2f0c92` | FREEFORM / sculpted_rosse_meridians_v1 | 2026-11-26 | 75.95 / 5.51 | 50.15 / 3.69 | 5.51 | 566.9×436.4×416.4 | 0.542 / 0.542 | J_v11 2.0659 native; 4.0730 home700 | Means in window, but 5.5° wobble and a 567 mm, 416 mm-deep horn |
| FAV-004 `d5667867185e` | `20261121T003823Z-screen-75c147` | FREEFORM / osse_rollback (2-inch) | 2026-11-21 | 63.27 / 3.01 | 57.25 / 1.11 | 3.01 | 491.6×442.5×258.0 | 0.705 / 0.705 | J_v11 1.8933; brief `d3f1a81380a6` | Steadiest V among the starred favorites, but H is 63°: a 60×60 horn, not 80×50 |
| FAV-008 `6a04b927cdaa` | `20261126T134417Z-screen-73885f` | FREEFORM / sculpted_rosse_meridians_v1 | 2026-11-26 | 74.77 / 6.25 | 49.81 / 3.14 | 6.25 | 575.5×443.0×395.2 | 0.568 / 0.568 | J_v11 2.2695 native; 4.1988 home700 | H 0.23° below the window, V in; 6.25° wobble; 575 mm wide, 395 mm deep |
| FAV-007 `ce14b43d58c8` | `20261122T161653Z-screen-c963ef` | OSSE / legacy fold `x_s2b_fold_open_b` | 2026-11-22 | 60.34 / 5.27 | 54.01 / 1.47 | 5.27 | 388.6×351.9×300.6 | 2.015 / 2.015 | J_v10 1.0243; v10 brief | V is excellent (1.47°), H 60.3 is 14.7° outside; a 60×50 horn |
| `570c5fce85a0` | `20261116T145634Z-screen-e4c778/verify` | FREEFORM / rosse_rect | 2026-11-16 | 79.25 / 4.02 | 54.12 / 2.61 | 4.02 | 561×411 knob; outer **NOT MEASURED** | 0.329 / 0.387 | J_v7 5.0107; brief `12462c62abcd` | Best pre-window in-window W1 found; v7, 561 mm, loading weak; 2.2° worse than Home |
| `ec561c920d47` | `20261124T084536Z-screen-2d02b3` | OSSE / extended throat | 2026-11-24 | 69.75 / 3.40 | 52.06 / 3.94 | 3.94 | 707.7×474.6×407.7 | 0.892 / 0.892 | J_v11 3.0969; open 80×50 | 708 mm discovery horn; H 5.2° outside |
| FAV-009 `ade407ab4ebf` | `20261126T023830Z-screen-8991b8` | FREEFORM / beak_v1 | 2026-11-26 | 72.54 / 5.66 | 52.77 / 4.39 | 5.66 | 449.4×318.7×215.5 | 0.306 / 0.306 | J_v11 9.7012 pm5const size5 | Horn-only weak, but top installed EPW6 L_spk (2.200); see §7 |
| FAV-011 `359540d37d77` | `20261201T014950Z-screen-a09307` | FREEFORM / sculpted_rosse_dir_v2p | 2026-12-01 | 72.95 / 5.69 | 56.37 / 3.05 | 5.69 | 370.6×344.3×235.2 | 0.541 / 0.541 | J_v11 5.6139 | Compact-ish, but neither 80×50 nor compact gate |
| FAV-002 `7d60f705c030` | `20261120T225416Z-screen-bdadec` | FREEFORM / osse_rollback (2-inch) | 2026-11-20 | 66.85 / 4.12 | 57.45 / 4.68 | 4.68 | 536.7×454.1×250 | 0.701 / 0.701 | J_v11 2.8505 | Wrong angle, 537 mm |
| FAV-003 `c6f0d22ff2b0` | `20261120T205235Z-screen-f96805` | FREEFORM / osse_rollback | 2026-11-20 | 65.36 / 4.20 | 58.02 / 2.39 | 4.20 | 493.2×429.6×262 | 0.513 / 0.513 | J_v11 2.9901 | Wrong angle |
| FAV-005 `bd66cfff0b40` | `20261121T011049Z-screen-0bc5aa` | FREEFORM / osse_rollback split | 2026-11-21 | 66.50 / 4.16 | 56.74 / 4.45 | 4.45 | 547.9×455.4×267 | 0.725 / 0.725 | J_v11 2.7863 | Wrong angle, 548 mm |
| FAV-006 `aa8c16949362` | `20261125T185314Z-screen-5194ae` | FREEFORM / rolled_family_rect_bb_v1 | 2026-11-25 | 74.28 / 5.58 | 63.42 / 10.74 | 10.74 | 597.9×413.3×251.7 | 1.021 / 1.021 | J_v11 4.4209 | V 63.4 / 10.7°; fails both windows |

Dims for FAV-001/002/003/004/005 are REPORTED (`S2_readout_v2.md:84-94`; FAV-001 also
`v11_common_ledger_2026-11-30/leaders.md:29`); all other dims above are VERIFIED mesh bbox. `570c`
outer is unmeasured:
the generator knobs are `g_width_mm 560.97`, `g_height_mm 410.78` (`design.json`), which is an input,
not a product measurement.

## 4. Post-2026-11-30 / older-finalist candidates (W1)

These are inside the 14-day window but older than the Dec 11–12 finalists, and were the main
“mechanism winners” proposed before them. **Evidence per cell:** W1 = VERIFIED replay except the
two HF16K rows, which are **NOT TESTED / unsupported**; J = REPORTED; size = VERIFIED mesh bbox.

| design (hash) | run | family / typology | date | H mean/RMS | V mean/RMS | worst | size W×H×D mm | load 700–900 min / @900 | J identity | why overlooked |
|---|---|---|---|---|---|---|---:|---|---|---|
| FAV008 Roll V2 `099892745abd` | `20261203T023110Z-screen-a1df06/verify` | FREEFORM / `fav008_roll_v2` | 2026-12-03 | 79.68 / 3.69 | **57.49** / 3.46 | 3.69 | 500.0×390.0×283.9 | 0.623 / 1.122 | J_v11 3.9683 verify; brief `a674ef42371f` | H in window, V 2.49° outside; worst 3.69; the J gain is consistent with a constancy trade, not corridor fit (`fav008_v3_2026-12-03/README.md:51-53,68-70`) |
| FAV008 Roll V2 cont `f6e78dbf6df2` | `20261203T051114Z-screen-b0be29` | FREEFORM / `fav008_roll_v2` | 2026-12-03 | 80.10 / 3.00 | **58.19** / 2.96 | **3.00** | 500.0×390.0×286.8 | 0.809 / 0.809 | J_v11 3.6176 screen only | Lowest FAV008 wobble, but V outside and never verified |
| RX `mrnp01` `34c1edbce8ec` | `20261201T002755Z-screen-4fbb0f` | FREEFORM / sculpted_rosse_dir_v2p | 2026-12-01 | 78.31 / 3.29 | 49.90 / 2.05 | 3.29 | 566.9×436.4×416.4 | 0.544 / 0.544 | J_v11 3.9070; home700 size5 | Best old RX both-in-window result, but a 567 mm horn; Home finalist is 1.79 at 466 mm |
| R-OSSE w400 `a28ca5519000` | `20261203T021314Z-screen-9f0467` | FREEFORM / sculpted_rosse_dir_v2p_throat_v1 | 2026-12-03 | 76.08 / 4.05 | 54.40 / 3.19 | 4.05 | 400.0×330.0×252.8 | 0.572 / 0.572 | J_v11 5.0181 on 80×60 `ef74aace3a03`; 5.6737 on strict 80×50 `20261203T021755Z-screen-7ff5b4` | Below compact 4.27/4.35 absolute, but 400 mm and a V 50–70 brief |
| RX V5 `4363ae40f67f` | `20261203T064808Z-verify-5254b7` | FREEFORM / directional_throat_v5 | 2026-12-03 | 74.23 / 3.53 | 47.99 / **8.86** | 8.86 | 411.3×292.1×209.2 | 0.411 / 0.693 | J_v11 10.6309 verify; 9.3037 screen | H looks close, V fails badly; diagnostic-dominated |
| RX compact `w08` `656d9f86e496` | `20261201T023048Z-screen-73eec2` | FREEFORM / sculpted_rosse_dir_v2p | 2026-12-01 | 74.13 / 5.44 | 54.22 / 2.95 | 5.44 | 370.6×344.3×250.8 | 0.552 / 0.552 | J_v11 5.4478; 80×60 brief `ef74aace3a03` | H 0.87° below window and 80×60 brief |
| HF16K p65 `16a81e811ebf` | `20261201T222615Z-screen-4e3f3e` | FREEFORM / directional_parent_v1 | 2026-12-01 | **unsupported** | **unsupported** | — | 366.9×330.3×181.3 | unsupported | 4–16 kHz compare only; own brief `5dacb6c8ba73` | Stored grid 4000–16000 Hz; no 900–1600 Hz and no XO loading |
| HF16K p60 `8c7c56b6a5fb` | `20261201T234231Z-screen-a2f35d` | FREEFORM / directional_parent_v1 | 2026-12-01 | **unsupported** | **unsupported** | — | 366.1×330.3×181.3 | unsupported | 4–16 kHz compare only | Same band/identity limit |

HF16K reported HF results (not W1): p65 8–12.7 kHz Hmin **68.6°**, 12.7–16 kHz Hmin **53.2°** at
the standard bracket, 4–16 missH 2.5; p60 8–12.7 Hmin **70.5°**, 12.7–16 Hmin **51.8°**, 4–16 missH
2.5 (`08_SENIOR_CYCLE_CHECKPOINT_2026-12-01.md:41-49`;
`hf16k_wp3_v4_2026-12-01/README.md:32-40`). Both are 36 mm ideal-source, 4–16 kHz, and ≥11.6 kHz is
bracket-limited (±10° at the standard bracket; `08_SENIOR_CYCLE_CHECKPOINT:76-78`), so they cannot
be compared with a full-band 80×50 Home horn.

## 5. Named adjudications

### 5.1 FAV008 Roll V2 verified `099892745abd` (2026-12-03)
- **Physical:** H 79.68 / 3.69, V **57.49** / 3.46, worst **3.69**, 500.0 × 390.0 × 283.9 mm, loading
  0.623 min / 1.122 at 900 (this audit). H is inside 75–85; **V is 2.49° outside 45–55**.
- **Score identity:** verify J_v11 **3.96831** on the 29-frequency verify grid; screen J **3.75203**
  on the 18-frequency grid. The two J values are explicitly not comparable
  (`sixh_night_2026-12-02/README.md:131-137`). The six-hour night called it the strongest *mechanism*
  result and a CAD-review candidate, not a Home winner (`README.md:233-238`).
- **Why overlooked:** it was advanced on J/mechanism; the W1 V mean disqualifies it. The v3
  falsifier is consistent with the J gain being a constancy trade rather than corridor fit, but it
  produced no gain, so the mechanism was not exercised (`fav008_v3_2026-12-03/README.md:51-53,68-70,104-121`).
- **Size identity caution:** `README.md:99` labels 494.1 × 390.0 × 283.9 as “bbox”, but mesh_meta
  gives **499.98** outer width and utilization 0.99999; 494.06 is the mouth aperture. Use 500.0 as
  the product width, 494.06 as the mouth.

### 5.2 FAV-001 `4140768780f0` and FAV-010 `29362ea758c4` (the parents)
- **FAV-001:** W1 72.42/4.15 H, 59.88/3.26 V, worst **4.15**; 587.4 × 450.3 × 263.5; loading 0.300
  min / 0.376 at 900. The owner favorite and the best v11 CD-matrix verify finalist
  (`FAVORITES.yaml:30-31`: LW 0.318 dB, DI std 0.462 dB, NACC 0.9954, off-axis 0.419), but H is
  2.6° below and V 4.9° above the 80×50 window. It is a large, wide-V horn, not an 80×50 candidate.
- **FAV-010:** W1 75.95/5.51 H, 50.15/3.69 V, worst **5.51**; 566.9 × 436.4 × 416.4; loading 0.542.
  Means are in window, but the wobble is 3.1× the Home finalist and the horn is 567 mm wide / 416 mm
  deep. On the matched home700 brief it is J_v11 4.073 (`v11_common_ledger.../leaders.md:12-13`).
- **Verdict:** neither parent is a physical winner for the Home cohort. FAV-001 keeps a CD-matrix
  case for a *different* target; FAV-010 is the large R-OSSE reference, not a 500 mm candidate.

### 5.3 HF16K p65/p60 (ideal-source 10.7 kHz caveat)
- **Not W1-comparable at all.** The stored grid is 4000–16000 Hz; W1 returns `unsupported` for both
  H (no 900 Hz bracket) and V (no 1600 Hz bracket). Loading is unsupported (no 700–900 bin).
- The established claim is H improvement **through 10.7 kHz** under ideal-source conditions
  (4–10.7 kHz bracket-insensitive <1.1°), with V and spectral trade-offs; 12.7–16 kHz carries ±10°
  at the standard bracket and is source-dependent (`08_SENIOR_CYCLE_CHECKPOINT:41-49,74-86`).
- Their own WP3 says **no arm beats the control** and the V lever trades V for H
  (`hf16k_wp3_v4_2026-12-01/README.md:42-60`). They cannot beat a full-band Home finalist on W1
  because the required band is not measured; this is a **NOT TESTED** gap, not a physical loss.

### 5.4 Directional-sculpt V5 / RX winners
- **V5 `4363ae40f67f`:** verify J_v11 10.6309 (screen 9.3037, different grid); W1 H 74.23/3.53,
  V 47.99/**8.86**, worst 8.86; 411.3 × 292.1 × 209.2; loading 0.411/0.693. It is reproducible
  (verify 0 failed) but not steady (`sixh_night.../README.md:184-187`).
- **RX `mrnp01` `34c1edbce8ec`:** J_v11 3.907; W1 H 78.31/3.29, V 49.90/2.05, worst 3.29; but
  566.9 × 436.4 × 416.4. It is the best old RX both-in-window result and a real improvement over
  FAV-010 (`13_PROGRAM_STATE_2026-11-30.md:266-271`), yet it is a large horn and loses to `e914` on
  every W1 criterion except H mean being slightly closer to 80.
- **R-OSSE w400 `a28ca5519000`:** W1 76.08/4.05 H, 54.40/3.19 V, worst 4.05; 400.0 × 330.0 ×
  252.8. It is below the compact finalists' absolute wobble (4.24/4.35) but is 400 mm wide and was
  measured on the 80×60 home400B brief (`J 5.0181`); the strict 80×50 hconst solve of the same hash
  is J 5.6737 in `20261203T021755Z-screen-7ff5b4`. Same geometry, two brief identities — not a
  score improvement.
- **RX compact `w08`:** H 74.13/5.44, V 54.22/2.95, worst 5.44; 370.6 mm; 80×60 brief. Not 80×50.

### 5.5 favL 2-inch compact500 “best 1.691470”
- The **1.691470** is an early row (`ee6709fa0b62`, n=0) in
  `runs/20261125T204727Z-screen-02b4bf`, not the run's final best: the run's `run.json` best is
  **1.388238** (`6552f5c8c536`, n=123). `PREDECLARED.md:118` records 1.691470 as the early best.
- W1 for `ee6709fa0b62`: H **65.30** / 3.32, V **58.77** / 1.93, worst 3.32; 517.7 × 457.2 × 261.1.
  For `6552f5c8c536`: H **67.42** / 3.28, V **62.43** / 2.08, worst 3.28; 569.2 × 516.4 × 277.7.
  Both are outside the 80×50 window, and neither is “compact500” in outer width.
- The low J is a **score-identity artifact** of the 60–90 / 40–60 corridor: H 67 is inside, and V 62
  is only 2.4° above the 60° max, so the frequency-weighted excess leaves `cov_profile` at 0.0100
  (`SCORING_REFERENCE.md:240-256`); under the owner ±5 constancy brief the same design is J **6.3633**
  (`SCORING_REFERENCE.md:240-246,258-268`). This is the canonical “false win” example.
- The early 1.691 → final 1.388 change is a *within-run* improvement, not a cross-design physical
  improvement; do not quote 1.691 as the run best.

### 5.6 Pre-Nov-30 runs with low worst-plane wobble
Bounded census: **all 186 designs in the pre-2026-12-02 verify directories that actually exist**
(run names 2026-11-15 … 2026-11-21 and 2026-12-01; no Nov 22–30 verify directories exist) were
replayed with official W1. Results:
- **186/186 valid**, only **9** have both means in 75–85 / 45–55.
- Best in-window: `570c5fce85a0` at **4.022°** (H 79.25, V 54.12; 561 mm v7; outer not measured).
- **30** designs have worst < 4.275° absolute, but the lowest-wobble ones are **wrong-angle**:
  FAV-004 `d5667867185e` 2.835–3.011° (H 63.15), `b230ed907f05` 2.866° (V 59.75),
  `af12709a6fca` 2.933° (V 58.73). This is exactly the owner's constant-angle rule: low wobble at
  the wrong angle is not a Home/Compact win.
- No pre-Nov-30 verify design was found with both means in window and worst < **1.791°**. The Home
  finalist remains ahead by at least **2.23°** over the best pre-window in-window design.
- **Independent cross-check:** the parallel audit ledger `cohort_designs.csv` (384 rows; 380 valid;
  49 both-mean-eligible) lists 12 pre-window both-mean-eligible designs, the same best
  `570c5fce85a0` at 4.0219°, and none below 1.791°. That ledger is a different cohort selection,
  not the full archive, but it agrees with the bounded replay.
- This is a **mixed-identity census** (v6/v7 briefs, different EPW/mesh policies, several legacy
  families). It is a candidate screen, not a cohort ranking; only the W1 measurement is common.

The `home_goal` library census independently reports 0 designs at ≤500 mm with both planes ≤3° and
≤4° counts of 22 at ≤500 mm (`home_goal_2026-12-08/results.json:28-72`), but that census uses the
legacy `bw_*` arithmetic (`steady_first.py:45-70`), not official W1; it is supporting context, not a
substitute for the 186-design replay.

### 5.7 size-aware Crowe 490 mm “product lead” `fbaa37e52eb9` (2026-11-24)
The size evidence advertises a 490 mm product lead with screen J 2.758 / verify J 2.694 and a 770 mm
discovery lead with verify J 1.608 (`size_aware_2026-11-24/README.md:17,25-33`). W1 says they are
Crowe 60° horns, not 80×50:

| design | size W×H×D mm | H mean/RMS | V mean/RMS | worst | loading 700–900 min / @900 | verify J_v11 |
|---|---|---|---:|---:|---:|---:|
| `fbaa37e52eb9` (product) | 490.4×444.1×274.0 | **63.29** / 3.75 | 57.26 / 0.85 | 3.75 | 0.458 / 0.591 | 2.6941 |
| `7d0caa63b55c` (1.25) | 607.3×475.9×342.6 | **64.32** / 3.62 | 52.89 / 1.85 | 3.62 | 0.423 / 0.612 | 1.9759 |
| `138f09ce5472` (discovery) | 770.0×547.8×393.5 | **70.34** / 3.78 | 53.51 / 1.37 | 3.78 | 0.466 / 0.653 | 1.6083 |

All three H means are 5–12° below the 75° lower bound. The low verify J values are the same
wide-corridor Crowe identity, not a physical 80×50 win; the 490 mm lead cannot be compared with the
Home cohort. It does have the steadiest V found in this lane (0.85°), which is a single-axis note,
not a promotion case.

### 5.8 Cross-check: the named compact finalist is not uniquely best
The parallel audit ledger (`cohort_designs.csv`, 384 rows, 380 valid, 49 both-mean-eligible) and my
own replay of the same verify designs show the compact verify class is:

| design | W mm | verify F | H mean/RMS | V mean/RMS | worst |
|---|---:|---:|---|---|---:|
| `b8675f98dee6` | 348.4 | 1.4274 | 79.56 / 4.21 | 54.74 / 4.01 | **4.214** |
| `0bd4e9795ca3` | 347.5 | 1.4278 | 79.64 / 4.24 | 54.57 / 4.17 | 4.237 |
| `11f1bdb1a69f` (named) | 347.9 | 1.4358 | 78.96 / 4.15 | 55.11 / 4.24 (0.11 outside) | 4.244 |

The three are one class: the F spread is 0.008, inside the campaign's 0.05 F tie margin
(`lanes/PROTOCOL.md:82`); the wobble spread is 0.03°, small but not governed by that F margin. The
named finalist is therefore not a unique physical winner, and may be a lineage representative.
**All three are above the 4.0 compact gate**, so none is a promotion and the historical conclusion
is unchanged; this is a caution against reading F as the physical selection.

## 6. Flag (a): NOT comparable to the 80×50 CD Home/Compact cohorts

Clearly not comparable, with the specific identity reason:

1. **HF16K p65 `16a81e811ebf` / p60 `8c7c56b6a5fb`** — 4–16 kHz ideal-source screens; W1
   unsupported; no 900–1600 Hz, no XO-band loading; 36 mm source; top band bracket-limited. They are
   HF **mechanism experiments**, not full-band horns.
2. **favL `ee6709fa0b62` / `6552f5c8c536`** — 2-inch driver, 60–90 / 40–60 corridor, V mean 58.8 /
   62.4; 518 / 569 mm outer. The “compact500” name is not a 500 mm measured product and not the
   80×50 window.
3. **FAV-007 `ce14b43d58c8`** — compact400 v10, H 60.3; a 60×50 horn. Its V steadiness (1.47°) is
   not a Home result.
4. **a28ca `a28ca5519000` / w08 `656d9f86e496`** — 80×60 home400B brief (V 50–70); a28ca is also
   400 mm, outside the ≤355.6 mm compact class; w08 is 371 mm.
5. **`570c5fce85a0`** — objective v7, 561 mm knob, no outer mesh measurement, loading 0.329; a
   different score identity and a much larger horn.
6. **`ec561c920d47`** — 708 mm discovery OSSE, H 69.75; not a 500 mm Home candidate.
7. **FAV-001/002/003/005/006** — the 2-inch/large-Crowe family, H 65–74 and/or V 57–63; none holds
   the 80×50 window. FAV-006 V 63.4 / 10.7° is the clearest failure.
8. **size-aware Crowe `fbaa37e52eb9` / `7d0caa63b55c` / `138f09ce5472`** — verify J 2.694 / 1.976 /
   1.608 looks competitive, but W1 H is 63.3 / 64.3 / 70.3: wide-corridor 60° Crowe horns at 490 /
   607 / 770 mm, not 80×50 (§5.7).

## 7. Flag (b): older design rescued by a different woofer/box/XO

**One documented system-context re-ranking exists: FAV-009 `ade407ab4ebf`.** In the S2 v2 installed
readout it is **first in the EPW6 cohort** with a 10-inch woofer at 800/LR2/+0.40 ms, L_spk
**2.200** (`S2_readout_v2.md:59,115`), ahead of FAV-011 (2.691) and FAV-001 (2.731) in the same
cohort. Its horn-only W1 is poor (H 72.54/5.66, V 52.77/4.39, worst 5.66), so the installed result
is a genuine re-ranking by system context.

**But this is not a win over the recent finalists.** The EPW6 and EPW8 cohorts are never compared
across mesh policy (`S2_readout_v2.md:13`); the top EPW8 case is HOME-A at 2.723
(`S2_readout_v2.md:64`). The v2 rule also increases SYS-18 FAILs and must not be read as a null-free
speaker (`S2_readout_v2.md:78-79`). FAV-009 is a system-context lead worth an installed check, not
evidence that the newest horns are worse.

Apart from the FAV-009 system-context re-ranking above, no measured **box** or **crossover** change
rescues an older horn in this audit. The apparent “rescues” from re-solving FAV-008/FAV-010 on the
home700 brief are score-identity changes, not physical ones (§8).

## 8. Flag (c): claimed improvement that is only a score-identity change

- **favL:** J 1.691470 → 1.388238 within one run; the same design is J_pm5 **6.3633** under the
  owner ±5 constancy brief (`SCORING_REFERENCE.md:240-246,258-268`). The 1.388 “win” is the wide
  corridor being silent (`SCORING_REFERENCE.md:248-256`).
- **FAV-008 / FAV-010 native vs home700:** same geometry, J_v11 2.2695 → 4.1988 and 2.0659 → 4.0730;
  W1 is unchanged (6.25 / 5.51). Different brief, not a physical change
  (`v11_common_ledger_2026-11-30/leaders.md:12-13,29`; this audit).
- **FAV-008 v2 screen 3.7520 vs verify 3.9683:** 18 vs 29 frequencies; `sixh_night.../README.md:131-137`
  explicitly says not comparable. The physical W1 is measured from the verify response.
- **a28ca:** J 5.0181 on the 80×60 home400B brief vs 5.6737 on the strict 80×50 hconst brief; same
  geometry, two identities. Neither is a physical improvement.
- **FAV-001 verify 4.9939 vs size5 screen 4.9338, and W1 4.15 vs 3.50:** the W1 difference is a
  fidelity/grid change (29 vs 18 frequencies), not a geometry change.

## 9. Contradictions and metric-identity traps found

1. **Three different “loading” numbers, never interchangeable.**
   - B2/shortlist XO band: Re(z) **700–900 Hz** min and at 900 (`SEED_SHORTLIST_B2.md:32-33`).
   - `home_w1_v1` fitness: Re(z) **900–5600 Hz** min (`hornlab_search/search/home_fitness.py:37-65`),
     stored as `fit_load_min_re_z`.
   - `home_goal` census: Re(z) **800–1100 Hz** min (`results.json:61-66`).
   For `e914`, the 700–900 min is **0.638** but `fit_load_min_re_z` is **0.876**; for the compact
   finalist, 0.372 vs 0.903. Reporting one as “the loading” would be wrong.
2. **FAV008 Roll V2 size:** `sixh_night.../README.md:99-101` calls 494.1 × 390.0 × 283.9 the bbox
   and also reports max utilization 0.99999 against a 500 mm box. Mesh_meta gives 499.98 outer
   width; 494.06 is the mouth aperture. Use the mesh/utilisation pair, not the mouth, for product
   size.
3. **FAV008 Roll V2 “min ReZ 0.953”** (`sixh_night.../README.md:115`) is not the 700–900 XO-band
   minimum (this audit: 0.623). It is a different band/definition; do not quote it as crossover
   loading.
4. **`a28ca` J 5.6737** (`sixh_night.../README.md:245`) and **J 5.0181** (run `9f0467`) are the same
   geometry under two briefs (strict 80×50 hconst vs 80×60 home400B), not a contradiction and not a
   score improvement.
5. **`FAVORITES.yaml` is modified in the working tree** by other lanes; line citations refer to the
   current working copy at audit time, not `HEAD 080be154`.
6. **`home_goal` library counts use legacy `bw_*`**, not official W1 (`steady_first.py:45-70`); the
   official counts are the 186-design replay in §5.6, which is verify-tier only.

## 10. Files read and exact checks

Scope folders checked without a candidate: `cd_backbone_2026-11-25/` is a rolled-transfer study on
body `20874108fe25` (583.9 × 347.8 mm, screen J 7.942); its W1 is **H 82.78 / 18.74, V 63.19 /
9.38**, so it is not a Home candidate. `directivity_attribution_2026-11-24/` is a mechanism study on
the Lamé body (J 8.1–11.2) with no Home candidate. `favL_2in_c500_continue_2026-11-25/` is a
predeclaration with no results. `v11_common_ledger_2026-11-30/` was used for FAV-001/OSSE/
directional rows and J identities.

Docs (bounded reads/greps): `docs/knowledge/metrics.yaml`, `docs/knowledge/SCORING_REFERENCE.md`,
`docs/favorites/FAVORITES.yaml`, `docs/evidence/CATALOG.md` (grep), `docs/evidence/home_goal_2026-12-08/{README.md,results.json,steady_first.py}`,
`docs/evidence/sixh_night_2026-12-02/README.md`, `docs/evidence/fav008_v3_2026-12-03/README.md`,
`docs/evidence/v11_common_ledger_2026-11-30/leaders.md`,
`docs/evidence/cd_backbone_2026-11-25/README.md`,
`docs/evidence/directivity_attribution_2026-11-24/README.md`,
`docs/evidence/size_aware_2026-11-24/{README.md,crowe_verify.json}`,
`docs/evidence/favL_2in_c500_continue_2026-11-25/PREDECLARED.md`,
`docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/08_SENIOR_CYCLE_CHECKPOINT_2026-12-01.md`
and `07_HANDOFF_2026-12-01_PM.md` (grep), `docs/evidence/hf16k_wp3_v4_2026-12-01/README.md`,
`docs/research/typologies/rx_freestanding_2026-11-28/13_PROGRAM_STATE_2026-11-30.md`,
`docs/evidence/campaign_rev6_2026-12-12/selection/{SHORTLIST.md,SEED_SHORTLIST_B2.md}`,
`docs/evidence/campaign_rev6_2026-12-12/build/{FINALIST_REVIEW.md,MEASUREMENT_PLAN.md}`,
`docs/evidence/campaign_rev6_2026-12-12/speaker/S2_readout_v2.md`,
`docs/evidence/home_next_2026-12-09/SNAPSHOT.md`, and
`docs/evidence/archive_rescore_audit_2026-12-08/SCORING_REVIEW.md` (grep).

Run data read (no writes): named `run.json`, `status.json`, `design.json`, `mesh_meta.json`,
`response.npz` for the 25 rows in `historical_candidates.json`, plus all 186
`runs/*/verify/designs` that exist before 2026-12-02. I also read (never edited) the parallel audit
ledgers `data/cohort_designs.csv` and `data/w1_replay_all.csv` for the independent cross-checks in
§5.6 and §5.8.

Exact command (CPU-only; caps set; no GPU lock acquired):

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"
$env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"; $env:HORNLAB_GPU_LOCK="refuse"
@'<inline replay/census script>'@ | .venv\Scripts\python.exe -
```

The inline script imports `replay`, `identity`, `loading`, `_dims_from_mesh` from
`tools/analysis/rev6_w1_replay.py`, calls `measure_home` with `HOME_POLICY_V1`, and writes only
`historical_candidates.json`. No pytest, mesher, solver, queue or controller was invoked.

## 11. Remaining gaps (typed)

- **NOT TESTED: exhaustive screen-tier census.** The 186-design replay covers every pre-Dec-2
  *verify* design, not the ~33k stored screen solves. A pre-Nov-30 screen design at >500 mm with
  in-window means and low wobble could exist; the bounded evidence cannot rule it out.
- **NOT TESTED: full compact census replay.** `SEED_SHORTLIST_B2.md:93-97` says the 14k compact
  census has not been replayed; our compact conclusion rests on the named seeds plus the Dec 12
  finalists.
- **NOT TESTED: HF16K real-source and full-band.** All HF16K numbers are 36 mm ideal-source,
  4–16 kHz; the ≥11.6 kHz bracket is the only uncertainty statement, and no driver/excursion/
  nonlinear claim exists.
- **UNRESOLVED: installed check for the Home finalist.** `e914` is screen-only; the 1.791 is an
  official W1 but not a verify or installed result (`FINALIST_REVIEW.md:30-32`).
- **UNRESOLVED: loading definition for ranking.** The audit uses the B2 700–900 XO-band min; the
  Home fitness uses 900–5600. A future ranking should freeze one loading definition before
  comparing candidates.
- **UNRESOLVED: `570c` outer size.** No `mesh_meta.json`; the 561 × 411 mm figure is a generator
  knob, not a product measurement. It cannot be admitted to a size class without a mesh/CAD check.
