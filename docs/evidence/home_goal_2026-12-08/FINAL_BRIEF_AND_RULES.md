# FINAL_BRIEF_AND_RULES — home two-way goal (2026-12-08)

Status: **registered brief**, written 2026-12-08 in the `explorer-live-2026-12-08` worktree.
No GPU solve, search, verify or launch was run for this document. Everything below is either a
quoted owner/recorded source, a CPU replay of stored responses, or explicitly marked as a
decision or an inference.

| Artefact | Path |
|---|---|
| Registered brief | `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml` |
| Goal table (brief + driver class + distance) | `examples/explorer_goals.yaml` |
| Search pre-registration | `docs/plan/HOME_500MM_WOBBLE_SEARCH_PREREGISTRATION_2026-12-08.md` |
| Validation script (CPU, report-only) | `docs/evidence/home_goal_2026-12-08/validate_final_brief.py` |
| Validation log (real bytes) | `docs/evidence/home_goal_2026-12-08/validate_final_brief.txt` |
| Woofer secant probe (real bytes) | `docs/evidence/home_goal_2026-12-08/woofer_secant.txt` |

"Registered" means the YAML is committed under `examples/briefs/` and named by
`examples/explorer_goals.yaml`. There is no separate code registry: `load_brief` resolves a path
(`hornlab_search/config.py`), and the path plus the parsed YAML is the identity
(`objective/replay.py:181-183`, `:565-584`).

All coverage angles in this document and in the brief are **total included angles**, not
half-angles, and the stored `bw_h_deg` / `bw_v_deg` are full -6 dB widths (KH-011;
`SCORING_REFERENCE.md:57-59`). "V 45-55" is not "+/-45-55".

## 0. Precedence used here

1. The owner's 2026-12-08 words in `docs/evidence/home_goal_2026-12-08/README.md` (the newest
   statement of the goal; the handoff's line 9-10 says it wins over older plans).
2. The dated handoff `docs/handoffs/ORCHESTRATOR_HANDOFF_2026-12-08.md` lines 12-17, 81-95, 96-104.
3. `docs/plan/EXPLORER_ALIGNMENT_PLAN_2026-12-08.md` §5.1 and WP3 only. Its 700 Hz default is
   already marked superseded on its own line 6; it is not used.
4. Recorded evidence: `docs/evidence/explorer_live_2026-12-08/AUDIT_RECHECK.md`,
   `docs/evidence/explorer_alignment_2026-12-08/`, and the stored `runs/` responses.

The two 2026-12-08 drafts (`proposed_home700_pm5.yaml`, `proposed_home_two_way_steady.yaml`) stay
unregistered evidence. This brief supersedes both.

**Grounding record (research-routing).** Concepts used: coverage corridor/target and the opt-in
constancy term (`SCORING_REFERENCE.md` §2.1, §2.3), `cov_below_f0` / `cov_narrow_ratio` /
`cov_v_weight` (`metrics.yaml:387-430`), the v11 CD terms (`metrics.yaml:27-85`), DI provenance
(`metrics.yaml:189-199`), size policy (`SCORING_REFERENCE.md` §5). Claims checked in the files:
KH-011 (coverage angles are total included angles; used), KH-017 (driver-exit HOM transition is
10-16 kHz, not the 900-8000 Hz band; this corrected an earlier draft claim and is not used
in-band), KH-005 (a listening-window term needs a balloon; a cuts fallback must be labelled;
used in the fidelity rule), KH-006 (the four CD terms are distinct and none is DI level; used to
keep the CD block separate from a DI target). Family cards: `favl_canonical.md` and
`FAMILY_LAWS.md` reviewed; the pre-registered family `fav008_roll_v2` has a code validator but
**no family card** (open item).
No network call and no external research were made; the question was answered from the recorded
evidence and the code. Permitted action: read-only analysis plus these design documents and the
registered brief; no solve.

## 1. The decisions, field by field

Values not listed below are copied unchanged from the parent
`home_xo900_2026-11-20/room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml`.

| Field | Registered value | Why (source) | Alternative / cost |
|---|---|---|---|
| H angle window | 75-85 deg, preferred 80, corridor | Owner: "within plus or minus 5 degrees" (README 8-10); item 2 (README 20) | none |
| V angle window | 45-55 deg, preferred 50, corridor | Same | none |
| H anchor | 900 Hz (also `f0_hz: 900`) | Owner: "crossing near 900 Hz" (handoff 16; README 31); H is judged 900-8000 (README 51) | 700 Hz was the superseded plan default (§5.1 line 154). It would judge H below the crossover the owner asked for. |
| V anchor (constancy/coverage onset) | 1600 Hz | Owner's judged band "V above 1600 Hz" (README 51); the measured knee medians are 1564/1198/1046 Hz, all below 1600 (10_height.txt:3-9) | 1000 Hz (parent) would put the corridor where the mouth physically cannot hold 50 deg (knee 1198 at 390 mm) and charge the required widening as error |
| `f0_v_hz` | 1600 Hz | Field/value clarity: it is the V scoring floor, and the first V anchor is 1600 (`targets/profile.py:126-132`); J is identical to `f0_v_hz: 900` with the 1600 anchor (measured delta 0.000000 J on 5 designs) | 900 Hz (draft) scores identically but reads as if V were judged from 900; the trap is that the *anchor* sets the effective onset, not this field |
| Scored band | 900-8000 Hz | Owner's judged band (README 51). With `cov_below_f0: one_sided`, band 350 also puts a "not narrower than 45" floor at 350-900 that the owner did not ask for | 350 (draft/parent): measured effect -0.02 to -0.17 J on 5 stored designs, i.e. not a ranking change today, but a different identity |
| Constancy | `strict`, weight 2.0, tolerance 0.0625 (ratio 32 per plane) | Owner's stated fix (README 45-47). Ratio 32 is the measured knob in `11_scoring.py:40-44` | weight 1 / tol 0.25 (parent, ratio 4) is the "too weak" state the owner rejected. Ratio 16 (e.g. 1/0.0625) would halve the cost of wobble. |
| `cov_v_weight` | 1.0 | Owner: H and V count equally (README 21) | 0.5 (parent) halves the V steadiness cost |
| `cov_narrow_ratio` | 2.0 (unchanged) | Narrowing is charged double, widening is not; the owner wants width held (README 19-23) | 1.0 treats a collapse and an over-wide flare alike, which is the wrong asymmetry for a mouth-limited horn |
| `cov_below_f0` | `one_sided` (unchanged) | The only below-knee behaviour v11 can express: wide is free, narrow is charged (`objective/scalar_v9.py:418-436`) | `mask` would stop scoring 900-1600 entirely and lose the floor |
| CD band | 1600-8000 Hz | CD is claimed above the knee, not through it; the V knee medians are 1046-1564 Hz | 900-8000 (parent) charges the required widening below 1600 as DI roughness; `cd_di_std` is a log-frequency spread, and a physical V widening is not a CD defect |
| `weights.load` | 1.0 | Owner item 6: loading judged at the crossover (README 24); `_load_v7` measures Re(Z) from `f0` (900) to 5600 Hz (`objective/scalar_v7.py:334-371`) | lower weight loses the loading gate |
| `weights.dislope`, `weights.di_roughness` | 0.0 | The v11 CD block owns the DI-shape terms (spread / correlation / window / off-axis), not a DI level; the brief has no DI level or slope target. `dislope` and `di_roughness` are computed over 900+ and correlated with the *V width at 900* in the wrong direction (dislope +0.50/+0.35/+0.67 vs H/V wobble/V900, `11_scoring.txt:8-9`). Leaving them on rewards narrowing through the crossover | parent 0.5 each; keeping them would fight the below-knee rule |
| `weights.flat`, `flat_cv`, `rip` | 0.5, 0.5, 0.5 (unchanged) | On-axis/ripple housekeeping, not the goal | — |
| `freq_weights` | absent (uniform log-frequency) | The owner's table is a uniform per-plane cost; adding a 2500-5500 Hz 2x band would change the very numbers the table uses | parent has 2x at 2500-5500 Hz; that is a different identity |
| Envelope | 500 x 390 x 300 mm, `enforce: false`, `max_utilization: 1.3`, `sanity_max_mm: 1200`, soft `{weight 1.0, tolerance 0.05}` | Owner: 500 mm wide at most (README 12, 22); SIZE_POLICY (soft cost, no hard refusal); height is a policy trade (§3) | 450 mm high is a separate brief identity (§3); 600 mm wide was the parent and is 20 % past the owner's width |
| Driver | `exit_radius_mm: 18.0`, `exit_angle_deg: 2.0` | 1.4-inch nominal home lineage (parent); exact 1.4 in = 17.78, the repo uses 18.0 nominally | a 1-inch (12.7) or 2-inch (25.4) *search* brief is a different identity (§4) |
| Screen grid | parent extras + 1600 Hz | The V onset is 1600; without a 1600 point the next screen bin is ~1763 and the onset region is sampled only by the base 3/octave grid | removing extras is cheaper per solve and coarser near the knee |

Resulting candidate envelope: product (500, 390, 300) mm, candidate ceiling (650, 507, 390) mm
(measured from `envelope_policy`, validation log line "envelope exploration ..."). A candidate
larger than 500 x 390 x 300 is not refused; it pays
`((max(W/500, H/390, D/300) - 1) / 0.05)^2` J (5 % over = +1.0 J, 10 % = +4.0 J).

Equal weight on H and V is a per-plane scale, not equal bandwidth: H is judged from 900 Hz and V
from 1600 Hz because the same knee logic sets both onsets. The bands differ; the weight does not.

### 1.1 What the brief intentionally does not do

- It does not score "follow the woofer" below the knee. No v11 term contains a woofer model, a
  slope, or a two-regime V shape. `coverage_v_down_deg` / `coverage_v_up_deg` are v7 C5 asymmetric
  half-angles (`objective/scalar_v7.py:540`, `:579-580`); v9+ coverage uses the profile instead
  and never reads them. Encoding the below-knee rule in J would be a **new term → stop and
  report**, not a config edit (see §2).
- It does not rank mouth height. No scored term sees 1046-1564 Hz (the V knee) or the analytic
  spacing null; the V constancy band starts at 1600. Height is a policy decision (§3).
- It does not score the woofer/horn sum, the cabinet, or the installed vertical ripple. Those are
  system-run evidence (`system_runs/two_way_library`), not horn J.
- It is a **CD brief**: it applies to horns intended to hold a constant angle. A horn designed to
  narrow (a 60 x 40 PA pattern, a diffraction-slot line array, etc.) is not "bad" but scores
  poorly here by construction and belongs to the plan's "Other goals / not constant directivity"
  group (`EXPLORER_ALIGNMENT_PLAN_2026-12-08.md:161-162`). Do not use it to rank intentionally
  non-CD typologies.

## 2. Below the vertical knee — the testable rule

### 2.1 What v11 actually does below the V onset

With `cov_below_f0: one_sided`, every solved V sample in `[band_lo, onset)` is included, but the
cost is **one-sided**: a width at or above the corridor's lower edge costs 0.0; a width below it
costs `cov_narrow_ratio * (45 - V)^2 / 100`, normalised by the `cov_profile` tolerance 3.0
(`objective/scalar_v9.py:418-436`, `:437-443`). The V onset is
`max(first V anchor, f0_v_hz)` = `max(1600, 1600)` = 1600 (`targets/profile.py:126-132`). The
constancy term starts at the same onset (`scalar_v9.py:592`), so the widening below 1600 is
**not** priced as wobble.

Measured on 5 stored designs: the minimum V anywhere in 900-1600 Hz is 59.7-68.9 deg, so the
floor is slack for every good stored horn (validation log §4). A constant 50 that never widens
would also pass the scored floor. **The floor is a collapse guard, not a woofer-following rule.**

**Contradiction to record.** `docs/knowledge/metrics.yaml:410-411` calls `cov_below_f0` "a
bookkeeping policy for the scored-frequency count; it changes which samples are scored, not how
they are scored". The code scores below-onset samples differently (one-sided,
`objective/scalar_v9.py:432-436`), and `SCORING_REFERENCE.md:77-80` agrees with the code. The
metrics.yaml sentence is wrong for this policy; the code and SCORING_REFERENCE are the authority.

### 2.2 The rule (three parts; two are reported, one is scored)

Let `V900` and `V1600` be the outermost -6 dB V width log-interpolated to 900 and 1600 Hz from the
stored response, and `s_V = (V1600 - V900) / log2(1600/900)` in deg/octave.

| Part | Statement | Expression | Violation |
|---|---|---|---|
| **BK-1** (scored, exists today) | V never collapses below the window floor through the crossover | `cov_below_f0: one_sided`, corridor min 45, `cov_narrow_ratio: 2.0`, tol `cov_profile: 3.0` | any solved V < 45 in [900,1600): 40 deg costs 0.167 J at that sample, 30 deg costs 1.50 J |
| **BK-2** (reported) | V widens smoothly downward (non-increasing with frequency) | stored V(f) at consecutive solved bins | any adjacent rise > 1 deg (report; the screen grid is ~3 points/octave, so 1 deg is the resolution, not a ranking) |
| **BK-3** (reported) | V follows the woofer's fall-off rate through the crossover | `s_V` inside the installed 12-inch cone's own 11-case secant range: median **-56.7**, range **-52.3 to -66.4 deg/oct** (woofer_secant.txt; V900 122 (117-135), V1600 74 (70-80), 09_woofer_rerun.txt:3-4) | `s_V` flatter than -52.3 (does not widen enough) or steeper than -66.4 (collapses too fast); a flat or rising V fails |

Given a `V1600` inside the window, BK-3 is a level target at 900:
`V900` must lie in `[V1600 + 43.4, V1600 + 55.1] deg` (52.3/66.4 x 0.8301). For `V1600 = 50`
that is **93.4-105.1 deg**; for `V1600 = 55`, **98.4-110.1 deg**.

Measured against the best stored 500 mm horns (validation log §4; interpolated):

| Design | size (mm) | V900 | V1600 | s_V | BK-3 |
|---|---|---:|---:|---:|---|
| `48a606bb82e8` | 400 x 330 x 251 | 100.6 | 62.7 | -45.7 | fails by 6.6 deg/oct, but V1600 is outside the window (62.7) |
| `9df2eed7d038` | 500 x 390 x 292 | 86.6 | 59.9 | -32.2 | fails (too flat) |
| `c428ea5e7e6a` | 500 x 390 x 282 | 85.8 | 60.0 | -31.1 | fails |
| `521ba24f0c73` | 500 x 390 x 289 | 83.6 | 58.3 | -30.5 | fails |
| `6552f5c8c536` (favL) | 569 x 516 x 275 (2-in; outside the 500 mm goal) | 68.1 | 66.6 | -1.8 | fails (does not widen) |

**Measured conclusion:** no stored 500 mm horn follows the woofer's V rate. The 400 mm
`48a606bb82e8` is closest and would pass if its V1600 were inside 45-55 instead of 62.7. The
500 mm horns are 7-20 deg/oct too flat: at their own V1600 (58-60) they would need V900 of
102-115 deg, and even with V1600 corrected into the window (50-55) they would need 93-110 deg,
against the 84-87 they have. This is a real search target, not a scoring artefact.

**Stop condition.** BK-3 cannot be scored without a new objective term (a two-frequency V
slope/level rule or a woofer-model term). This document does not add one. BK-3 is a promotion
gate and a reported descriptor; a search that wants to *optimise* it must first get an owner
decision and a new objective version.

## 3. Recommended mouth height

All numbers below are stored-snapshot descriptors with an ideal source; none is a hardware
measurement. Knee = frequency where V is 10 deg wider than the horn's own angle; designs with
V 45-57, V wobble <= 4.5, H wobble <= 8 (`10_height.txt:1-9`). Null = analytic two-point-source
first vertical null at 900 Hz; "case" is the stored 12-inch layout, "tight12" is the touching
12-inch layout (`10_height.txt:11-17`; AUDIT_RECHECK 38-43).

| Mouth height | Knee 10/50/90 % (Hz) | First null @900, case / tight12 | V at 900 median (nearest bin) | V secant 900->1600 (bin medians, derived) | BK-3 |
|---|---|---|---|---|---|
| 280-320 | 1438 / **1564** / 1674 | 34 / 37 (300 mm) | 97 | about -52 | plausible |
| 320-350 | 1278 / **1476** / 1603 | 32 / 34 (340 mm) | 93 | about -47 | marginal |
| 380-400 | 1068 / **1198** / 1367 | 30 / 32 (390 mm) | 81 | about -33 | fails at the median |
| 430-455 | 1001 / **1046** / 1244 | 27 / 29 (450 mm) | 71 | about -20 | fails |

The owner's README quotes 38 and 33 deg for the 300 and 390 mm tight layouts; this table's rerun
gives 37 and 32. A 1 deg difference is not a ranking (README 73-74) and does not change the
trade. The 30 vs 32 deg difference between the two 390 mm layouts is likewise not a ranking.

**Recommendation: 390 mm high** (the brief's 500 x 390 x 300). One number, because the owner's
priority order puts steadiness and CD first, and the 380-400 mm knee bin is the tallest whose
case-layout analytic 900 Hz vertical null stays at 30 deg (tight12 32); the 400-430 mm bin drops
to 28. It is also the height the owner's own Keele paragraph anchors at 1.3 kHz (README 27-29).

What is lost at each end:

- **300-330 mm** (alternative if the woofer match is weighted above CD range): knee 1476-1564 Hz,
  so the horn is only CD above ~1.5 kHz and crosses at 900 Hz while already widening; the null
  moves out to 34-37 deg and V900 rises to 93-97, which is the only height bin whose median can
  pass BK-3. Loses ~300-370 Hz of CD at the bottom.
- **430-455 mm** (only if the crossover moves to ~1000-1050 Hz): knee 1046 Hz, the best CD range;
  but the null moves in to 27-29 deg (inside the ±30 deg window) and V900 falls to 71, making both
  the woofer level mismatch and BK-3 worse. Not recommended for a 900 Hz crossover.
- The 27 vs 34 deg difference between 450 and 300 mm is the direction, not a fine ordering.

**Why J cannot choose this.** Every scored V term starts at 1600 Hz; the knee range is
1046-1564 Hz, entirely below the scored band. The H plane is set by width. Between 390 and 450 mm
the difference appears only in the one-sided V floor (both pass) and in the V value at the first
bin above 1600 (a few degrees). So height is a **policy parameter**, not a search dimension. A
450 mm variant is a separate brief identity (`max_mouth_h_mm: 450` changes the envelope and the
brief hash), not a free search key.

## 4. Driver-size lists and how the page routes them

Recorded nominal exits in the brief corpus (counted by `driver.exit_radius_mm`): 12.7 mm (20
briefs), 17.78 mm (10), 18.0 mm (79), 17.0-17.9 mm (7), 25.4 mm (16); 76.0 mm (2, cone mid) is
not a compression-driver class.

| List | Recorded radius | Exit diameter | Notes |
|---|---|---|---|
| 1-inch | `0 < r <= 15.0` mm | 25.4 mm nominal | 12.7 mm exact conversion |
| 1.4-inch | `15.0 < r <= 22.0` mm | 35.6 mm nominal | 18.0 nominal home, 17.78 exact, 17.0-17.9 customs |
| 2-inch | `22.0 < r <= 30.0` mm | 50.8 mm nominal | 25.4 mm exact |
| unknown | null | — | missing config or no driver block; count separately, never guess |
| unclassified | outside 0-30 mm | — | e.g. 76 mm cone mid; not a compression-driver class |

The boundaries 15.0 and 22.0 mm sit between the recorded nominal radii; no recorded brief is
within 1 mm of a boundary. They are policy choices, not acoustic constants.

**How the page should route it.** Read the occurrence's `driver_exit_radius_mm` from the live
index (recorded per occurrence from `config.yaml`: `explorer/live.py:227-229` falls back from
`brief.driver.exit_radius_mm` to `target.driver_exit_radius_mm`; stored at `:248`; DB column at
`:90`/`:100`; exposed in the published snapshot at `:895-910`). Bucket it with the table above. Do
**not** derive the class from the brief name
(`hf2in` names a target, not the built driver) or from the goal label. Show the radius on the
card so a mis-bucketed row is visible. A row with a null radius is `unknown`: it is excluded from
the three class lists (the list must add up) and counted in the aggregate.

**What "no driver filter" means.** The owner asked for it (README 25). The reason is statistical,
not an acoustic exemption: a DI/aggregate population is a statement about the stored library, and
filtering it by driver class would condition the statistic on a variable that is not the quantity
being summarised. The acoustic caveat is the opposite of a licence: the stored solves use an
idealised source cap (18 mm in the home lineage; 12.7 / 25.4 mm in the other classes), so a pooled
DI is a corpus statistic, not a like-for-like device comparison. A real driver's exit profile is
outside the supported band above ~10 kHz (KH-017: 10-16 kHz for the 2-inch and the two 1.4-inch
development drivers), and nothing here claims it. The three class lists exist because a 2-inch
throat is a different device and a 1-inch horn cannot be substituted into a 2-inch system; the
pooled list exists because the owner asked for the whole library to be visible. The aggregate
entry in `examples/explorer_goals.yaml` (`all_drivers_10m`) includes every radius including null,
reports the class counts, and is marked `aggregate: true` so it is never used as a ranked
candidate list. Distances are separate lists: 2 m and 10 m rows are never pooled in one ranking
(`EXPLORER_ALIGNMENT_PLAN_2026-12-08.md:160`).

**Search vs scoring.** The registered brief's own driver is 18.0 mm (1.4 in). A search for a
1-inch or 2-inch horn needs a brief copy with `driver.exit_radius_mm` changed (12.7 / 25.4); that
is a new `brief_hash` and a new J/BO identity. Scoring a stored 1-inch or 2-inch horn under this
brief is a *comparison*: the driver radius is inert in J because `loaded_hi_hz: 5600` is explicit
and `target.driver_exit_radius_mm` is null (`objective/scalar_v7.py:313-331`).

## 5. Brief identity — what is comparable

`score_id` hashes `metric_id` + score-code version + objective version + `weights` +
`objective_block` + `brief_hash` + `brief_name` (`objective/replay.py:565-584`). `brief_hash`
hashes the **parsed YAML plus the name and objective version** (`replay.py:181-183`). Consequences:

- A `#` comment does not change identity. The `description:` string, the `grid:` block, the
  envelope and the driver block **do** (they are parsed values), even when they do not change a
  single stored-response score.
- The envelope policy is separately hashed for search admission (`config.py:301-312`), but it is
  also inside the parsed brief, so changing it changes `brief_hash` too.
- `metric_id` includes the target key, the metric source, the DI source and digests of the metric
  arrays (`replay.py:565-574`), so a different solved grid, a different balloon/cuts source, or a
  different target is a different metric identity even under the same brief.
- **The brief path is inside the hash (measured bug).** `load_brief` returns
  `raw["path"] = str(path)` (`config.py:436`), and `brief_hash` hashes the whole raw
  (`replay.py:181-183`). The same bytes loaded as `examples/briefs/...` hash
  `ce69cabf8c99eff4`, while the absolute worktree path hashes `ed9ffa565b27b852` (same file, same
  J; measured this session). Until `config.py` stops putting the path in the hash, the path form
  is part of the identity: resolve to one canonical absolute path in the campaign/replay harness.
  This is a recorded identity bug, not a scoring difference; it needs its own code fix and is
  not edited here.

**Comparable stored runs under this brief: none yet.** No run's `config.yaml` names this brief,
and no stored row has this `score_id`. The 33,760 library rows, `canonical_j`, the parent
`..._pm5const_size5` rows and both 2026-12-08 draft scores are **not comparable** to this brief's
J. The stored `response.npz` files can be re-scored offline under this exact file; that creates
comparable rows, and only `exact_complete` replay rows may rank (`SCORING_REFERENCE.md:50-53`).

Fields that change relative to the parent `..._900_..._pm5const_size5_2026-11-25.yaml`:

| Field | Parent | Registered | J effect |
|---|---|---|---|
| `name`, `description` | parent | new | identity only |
| `target.band_lo_hz` | 350 | 900 | -0.02..-0.17 J on 5 stored rows |
| `target.f0_v_hz` | 900 | 1600 | 0.000000 J (measured) |
| `target.coverage_profile.v[0].hz` | 1000 | 1600 | real: V constancy starts at 1600 |
| `target.freq_weights` | 2x at 2500-5500 | absent | real: uniform log-frequency |
| `weights.dislope`, `weights.di_roughness` | 0.5, 0.5 | 0.0, 0.0 | real: CD block owns DI |
| `objective.cov_v_weight` | 0.5 | 1.0 | real |
| `objective.constancy` | 1.0 / 0.25 | 2.0 / 0.0625 | real (ratio 4 -> 32) |
| `objective.cd.band_hz` | 900-8000 | 1600-8000 | real |
| `envelope` | 600 W x 480 H x 480 D | 500 W x 390 H x 300 D | real (soft size cost + admission) |
| `grid.screen_extra_hz` | 6 points | 13 points incl. 900/1550/1600 | identity + sampling only |

The rank order also changes: under the parent the five replayed designs order 521b (3.99) <
c428 (5.06) < 9df2 (5.24) < 48a6 (5.41) < favL (6.36); under the registered brief it is 48a6
(8.23) < 521b (9.72) < c428 (10.90) < 9df2 (11.07) < favL (45.47). That is exactly why J is
never ranked across briefs; the responses are comparable, the scores are not.

## 6. The owner's steadiness table, re-measured

The README table (lines 35-47) is a per-plane cost under the brief that produced it
(`proposed_home700_pm5.yaml`: constancy ratio 4, `cov_v_weight` 0.5). Re-run through the
production functions on the same seeded beams (`validate_final_brief.py` §5):

| Beam (one plane) | Owner's table | Re-measured, table brief | Re-measured, registered brief |
|---|---:|---:|---:|
| Constant anywhere in the window (H 80, V 46, V 50) | 0 | **0.000** | **0.000** |
| Random inside the window, V | 0.17 | **0.166** | **2.556** (seeded draw) / 2.67 analytic |
| Random inside the window, H | 0.33 | **0.327** | **2.518** / 2.67 analytic |
| Jumping edge to edge, V | 0.50 | **0.500** | **8.000** |
| Jumping edge to edge, H | 1.00 | **1.000** | **8.000** |

The table is reproduced to its two-decimal rounding under the brief that produced it. The
registered brief deliberately does **not** reproduce those numbers: ratio 4 -> 32 multiplies H by
8 and V by 16 (V also loses its 0.5 weight). If someone expected the new brief to still charge
0.17/0.33/0.5/1.0, that expectation is wrong; the owner asked for a much stronger term
("a random 45-55 beam costs about 2.7 J", README 47). No tuning was done to make the numbers
match anything.

Two consequences that matter for the search:

1. An exactly constant plane inside 75-85 / 45-55 costs **0** constancy J; the angle is free in
   the window. A constant 3.0 deg rms plane costs 2.88 J; 4 deg, 5.12 J; 5 deg, 8.0 J.
2. A screen/verify descriptor shift of 1.85 deg (p90, `AUDIT_RECHECK.md:60-63`) can move J by
   several J at ratio 32. Screen-tier J near a tie is not a ranking; promote on verify.

## 7. Validation (exact command, exit status, result)

Run from `C:/Users/hunte/Hrns/hornfab-explorer` (the worktree code via `PYTHONPATH`; the main
checkout's venv; stored responses read from the main checkout, read-only; thread caps 1):

```powershell
$env:OMP_NUM_THREADS="1"; $env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"; $env:NUMEXPR_NUM_THREADS="1"; $env:VECLIB_MAXIMUM_THREADS="1"; $env:PYTHONPATH="C:\Users\hunte\Hrns\hornfab-explorer"; C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe docs/evidence/home_goal_2026-12-08/validate_final_brief.py
```

Exit status **0**. Key output (full bytes in `validate_final_brief.txt`):

```text
1. brief loads
   name home_two_way_80x50_xo900_w500_steady_2026-12-08  objective v11
   target band 900-8000 Hz  f0 900  f0_v 1600  H 75-85 @900-8000 Hz  V 45-55 @1600-8000 Hz
   objective cov_v 1.0  cov_below_f0 one_sided  cov_narrow_ratio 2.0  constancy strict w2.0 tol0.0625 ratio 32/plane
   CD band 1600-8000 Hz  envelope exploration product (500.0, 390.0, 300.0) candidate (650.0, 507.0, 390.0)
   brief_hash ed9ffa565b27b852
...
   48a606bb82e8  H  76.0+- 3.6   V  54.0+- 2.8   100.6  62.7  -45.7   68.9  8.234 3.169 0.028
   9df2eed7d038  H  81.7+- 2.7   V  53.0+- 3.8    86.6  59.9  -32.2   61.4 11.072 3.956 0.007
...
     V random 45-55   constancy  2.556  coverage  0.000
     H random 75-85   constancy  2.518  coverage  0.000
     V jumps 45/55    constancy  8.000  coverage  0.000
     H jumps 75/85    constancy  8.000  coverage  0.000
```

What this proves: the registered brief resolves through the production loader; five stored
designs score under `metrics_from_response` + `objective_v11`; the owner's table reproduces under
the brief that produced it and scales as the ratio predicts under the registered brief; the
`f0_v_hz` 1600-vs-900 choice has zero J effect; `band_lo` 900-vs-350 is <= 0.17 J on these rows.
It does **not** prove any acoustic superiority, any hardware behaviour, or that a new search will
find a 3 deg horn.

These are **acoustic J** from `objective_v11`. The brief's soft size cost is added outside the
frozen scorer (`search/evaluate.py`, `objective/replay.py`; SIZE_POLICY). It is 0 for the four
designs inside 500 x 390 x 300; the favL row (569 x 516 x 275) is outside the envelope, would pay
a large size cost, and is already last on acoustic J. No ranking changes.

## 8. Measured / derived / inferred

| Claim | Status |
|---|---|
| The brief loads, identity hash, envelope, 5 J scores, table reproduction, band_lo/f0_v deltas | **measured** this session (CPU replay of stored responses; log file) |
| Knee medians 1564/1198/1046; nulls at 300/390/450 mm = 37/32/29 tight12 (34/30/27 case); V900 medians by height; woofer V900 122 (117-135), V1600 74 (70-80) | **measured** in the recorded evidence (10_height/09_woofer reruns), reproduced by the audit |
| Woofer per-case secant -56.7 (range -52.3..-66.4) deg/oct; horn secants -45.7..-1.8 | **derived** from stored widths (woofer_secant.txt; validation log §4) |
| V900 must be 93-105 for V1600=50 to follow the woofer's rate | **derived** (BK-3 arithmetic) |
| 500 mm horns cannot match the woofer's V *level* at 900 within 500 mm; the best are 14-38 deg narrow depending on the V-at-900 definition (nearest bin 89-108, interpolated 84-101, woofer 122) | **inferred** from measured widths (a geometry limit, not a theorem) |
| Height is a system trade, not a J term; 390 is the compromise | **inferred** from the measured knee/null tables and the scored band |
| The installed vertical ripple (2.5 dB real vs 0.5 dB phase-dropped) is mostly spacing/phase | **inferred** from the recorded sum experiment (AUDIT_RECHECK 33-36); not re-derived here |
| Any claim about a new design, a driver, or a room | **not supported** by this document |

Supported band: **H 900-8000 Hz, V 1600-8000 Hz**, from stored responses with an ideal source at
10 m (or the stored distance). Stored screen grids are ~3 points/octave (18 bins, 250-8000 Hz in
the five checked responses); wobble between bins is unseen. Nothing here is a nonlinear, thermal,
maximum-output, or hardware claim; the BEM is linear and the source is idealised.

## 9. Open items

1. **BK-3 is unscored.** A search cannot optimise "follow the woofer" under v11. This is a stop
   condition for any request to add it; it needs an owner decision and a new objective version.
2. **No sigma0 sweep was run** (it belongs to the launch lane; the pre-registration fixes the
   bound logic and defers sigma0 to `tools/search_preflight.py`).
3. **Height is not ranked by J.** If the owner wants the 320 mm woofer-match-first trade, that is
   a separate brief (`max_mouth_h_mm: 320`, new identity), and its knee/null trade is in §3.
4. **The full-library re-score under this brief is not done.** `12_full_score.py` stopped at
   14,400/33,175 rows and was scoring other identities; none of its partial numbers is known to
   be this identity, so none is used here.
5. **Two-meter and ten-meter rows are separate lists**; no 2 m home goal has been scored yet.
6. **The 1-inch/2-inch lists are empty until the live index routes the radius**; the goals file
   declares the buckets but no page code was edited (WP3/WP4 own that).
7. **No family card exists for `fav008_roll_v2`.** `FAMILY_LAWS.md` does not list it; its
   constraints live in `design/generators/fav008_roll_v2_family.py` (knob ranges, fixed sampling,
   implementation digest). A card is a knowledge-base gap to fill before the next typology edit,
   not a licence to copy its numbers into a plan.
8. **Brief-hash path dependence** (`config.py:436` puts `str(path)` into the hashed raw): the
   same brief file hashes differently as a relative vs absolute path. The registered hash quoted
   here is the absolute worktree path (`ed9ffa565b27b852`). A code fix (exclude `path` from the
   hash) is needed before score_ids from different harnesses can be trusted to match. Not fixed
   here; report to the integrator.
