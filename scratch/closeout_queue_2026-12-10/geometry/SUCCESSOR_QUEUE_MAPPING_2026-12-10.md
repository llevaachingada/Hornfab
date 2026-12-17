# Successor queue mapping - W400 scratch packet vs staged W500 P3 campaign

Snapshot 2026-12-10, canonical checkout `C:/Users/hunte/Hrns/hornlab-search`,
branch `task/closeout-scorer-queue-2026-12-10`, observed HEAD `be6b5eb4` plus the
uncommitted parent edits. **Read-only mapping.** No GPU, solve, mesh, queue launch or
git mutation. No file outside this owned scratch document was created or edited.

Purpose: reconcile the nine-artifact W400 scratch packet
(`scratch/closeout_queue_2026-12-10/geometry/`) with the staged W500 P3 campaign
(`examples/typologies/campaign_home_2026-12-11/` + `runs/nights/campaign_home_2026-12-11_p3.yaml`),
so a successor queue can be assessed without mixing score identities or double-spending the
same physical search. **No successor queue YAML is created by this mapping**; see section 9.

**Classification vocabulary used here**

- **ADMIT** - scientifically admissible to the score cohort named in the row, with the
  evidence in the row. It is **not** a launch authorization; owner/parent admission still
  gates any GPU launch.
- **HOLD** - preserve the artifact, but do not carry it into the P3 F successor (or any new
  queue) until the named identity, owner or validation decision resolves.
- **RESEARCH-ONLY** - diagnostic, legacy-cohort or fixed-pose control; never a Home search
  arm and never a promotion claim.

D-21's `search.fitness: home_w1_v1` is **opt-in, not mandatory** (D-21 item 1). G-S5 is the
pilot that decides whether it becomes the default. The MANIFEST sentence "every new search
runs on the upgraded scorer" is scoped to the P3 campaign, not a global rule.

**Abbreviations / evidence codes**

- `W400` = `scratch/closeout_queue_2026-12-10/geometry/briefs/home_two_way_80x50_xo900_w400_v1.yaml`.
- `W500` = `examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml`.
- `CANON` = `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml`.
- `NONCD` = `scratch/closeout_queue_2026-12-10/geometry/briefs/home_two_way_80x50_room700_noncd_ref.yaml`.
- `J` = objective v11 `J_v11` (stored as `objective` when the config has no `search.fitness`).
- `F` = `search.fitness: home_w1_v1` research fitness (stored as `objective`; v11 J is in
  `terms.J_v11`; never rank F against J - D-21).
- `SC` = `shape_check` screen/verify/final, mesh-mode CPU; `FM96` = `search_preflight.py
  --samples 96` (full mesh, no `--geometry-only`); `GEO64` = `search_preflight.py`
  `--geometry-only` 64/64 (pre-mesh generator check only); `PF0` = `search_preflight.py
  --samples 0`; `SP` = `campaign_size_policy --config`; `AB` = `search_preflight.py --ab`.
- "seed" extents below are `shape_check`/mesh extents, not solved-response extents. The
  promotion rule is **measured W < 400 mm from the solved mesh**, not a nominal knob.

---

## 1. Score and size identity - read this before any ranking

| Identity | Exact resolved path | Brief content sha256 (`brief-content-v1`) | Law | Search target |
|---|---|---|---|---|
| `W400` | `scratch/closeout_queue_2026-12-10/geometry/briefs/home_two_way_80x50_xo900_w400_v1.yaml` | `7d952879710c20c651cb1e28e61119854953ef6d5652ca3ee0f83c4c760312d9` | draft W500 v11 with **one** change, `max_mouth_w_mm 500 -> 400`; constancy strict weight 1.0 / tol 0.165; band 350-8000; f0_v 900 | J (v11) |
| `W500` | `examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml` | `d5f27c726b673de975ec5814267ef50daa047d8612b6462e23b2b63d7e1129b3` | draft W500 v11; constancy strict 1.0 / 0.165; band 350-8000; f0_v 900 | J; P3 configs add `fitness: home_w1_v1` -> **F** |
| `CANON` | `examples/briefs/home_goal_2026-12-08/home_two_way_80x50_xo900_w500_steady_2026-12-08.yaml` | `752322463e35d33808f90ee457e7ca5b9f9a2a6ed078974810f94b15c0d6124e` | canonical owner goal v11; constancy strict **2.0 / 0.0625**; band **900-8000**; f0_v **1600** | **Not used by P3.** D-21/MANIFEST record it as size-policy-refused for search (unmeasurable J = 1225) |
| `NONCD` | `scratch/closeout_queue_2026-12-10/geometry/briefs/home_two_way_80x50_room700_noncd_ref.yaml` | `0cd6e7fe9f84982611b7bc5c2bc4581d18d4d3cb3edec665153471d21fb7d7d7` | objective **v7**, DI slope 5.0, di weight 0, cov_v 0.5, cov tol 8.0; **no `objective.constancy` block** | J (v7) |

Consequences, stated explicitly:

1. **W400 and W500 are different score identities.** The content hashes above differ; the
   envelope is the only intended W400 difference, and the hash moves. **Never compare raw J
   across W400, W500, CANON or NONCD.** Compare only common physical measurements (measured
   W/H/D, measured coverage, DI with its source label, loading, stored response), and even
   then only inside a declared fidelity/source cohort.
2. **J and F are different optimization identities.** P3 stores F as `objective` and keeps
   J in `terms.J_v11`. The W400 configs store J as `objective`. A J difference and an F
   difference are not the same quantity; do not sort one table by both. D-21's F key is
   **opt-in**; G-S5 is the pilot that decides whether it becomes the default. The P3 campaign
   chose F; the W400 packet remains a valid v11-J cohort, not an invalid one.
3. **`admission_id` is a size-policy identity, not a score identity.** `ef891c31...` is
   shared by the W400 CD brief and the W400 non-CD v7 brief because both resolve the same
   400 x 390 x 300 product box and soft policy. `02ccd4ce...` is the 500 x 390 x 300 policy.
   Do not use `admission_id` to claim cohort compatibility.
4. **`resolved_brief_sha256` is path-inclusive and diagnostic only.** Same brief, different
   invocation spelling gives different values. Observed: W400 direct config `1f1b04e8...`,
   W400 queue `--brief` pin `a695578f...`; W500 P3 direct config `2ee6ecef...`, P3 queue
   `c8f24af4...`; NONCD queue `a66bfc64...`. Use `brief_content_hash` (above) for identity.
5. **P3's W500 is the search-safe draft, not the canonical owner goal.** CANON is a third
   identity (stricter constancy, different band/f0_v). Do not call P3 "the home-goal brief"
   without naming the path and content hash. The same draft folder also contains
   `home_two_way_80x50_xo900_w500_steady_2in.yaml` (a 2-inch variant); no P3 or W400 artifact
   in this map uses it.
6. **All search briefs in this map carry `objective.constancy` (strict).** NONCD has no
   constancy block and is a one-design diagnostic only; `hornlab-search search` would refuse
   it under the owner one-constant-angle rule. Do not queue NONCD as `kind: search`.

Size policy (both search identities, from `campaign_size_policy`):

| Policy | Product limits W/H/D mm | Candidate/mesh limits W/H/D mm | Mode | `enforce` | `max_utilization` | `sanity_max_mm` | Soft penalty |
|---|---|---|---|---|---|---|---|
| W400 (`ef891c31...`) | 400 / 390 / 300 | 520 / 507 / 390 | exploration | false | 1.30 | 1200 | weight 1.0, tolerance 0.05 |
| W500 (`02ccd4ce...`) | 500 / 390 / 300 | 650 / 507 / 390 | exploration | false | 1.30 | 1200 | weight 1.0, tolerance 0.05 |

**No hard product-box rejection.** Oversize inside the candidate/mesh limits is legal but
soft-penalized (size5: 0, 1, 4, 16, 36 J at 0/5/10/20/30 % overshoot). The candidate ceiling
is a real resource/safety guard; exact corners beyond it are refused (v2p 504 mm depth,
crowe_x 555 mm width). The sub-400 **promotion** rule is separate: measured solved-mesh
W < 400 mm, not a nominal parameter and not a search-envelope refusal.

---

## 2. Mapping table - the nine W400 artifacts

All nine are **unexecuted**: no run dir, no `config_sha`, no valid eval, no score. Budgets are
caps, not costs. The W400 queue night is `closeout_w400_2026-12-10`, lane `gpu`, nine jobs
(five `kind: command` first, then four `kind: search`), each search with per-job
`watchdog: false` and `env: {HORNLAB_GPU_LOCK: refuse}`.

| # | 1. Config path / brief path (identity) | 2. Effective budget (override -> effective) | 3. Route / night kind | 4. Scientific comparison class | 5. Physical size at seed; size5; promotion | 6. Validation evidence (exists / inherited / pending) | 7. Classification - reason |
|---|---|---|---|---|---|---|---|
| W1 | `.../configs/v2p_compact_w400_cma.yaml`; `.../briefs/home_two_way_80x50_xo900_w400_v1.yaml` (`7d952879...`, W400 v11, **J**) | queue `--budget 160`; config `budget: 160`; **no override -> 160 valid cap** | `search`, `--mode screen`, `--brief` pinned; night kind `search` | independent optimization arm (sculpted_rosse_dir_v2p, 9 DOF, sigma0 0.07) | seed 395 x 312.4 x 275 mm (SC; 4050/24000; verify 4050/8900); W400 soft policy; measured W<400 promotion | `SC` screen/verify/final; `FM96` 96/96, 0 refused; `SP ef891c31...`; `PF0`; inherited only for seed hash `18a5c25adb1e`; optimised designs pending mesh | **HOLD for the P3 F successor** - valid separate W400 v11-J optimization arm; the score identity differs from W500/F. Owner v2p budget/trial decision (160 vs 15-30) and sigma0 0.07 no run history remain. No P3 counterpart; not a duplicate. |
| W2 | `.../configs/v2p_compact_w400_control.yaml`; same W400 brief (**J**) | `run --mode screen`; config `budget: 1`; **single design, 1 evaluation** | `run`, `--mode screen`; night kind `command` | seed baseline (zero free dimensions; not a matched A/B arm) | seed 395 x 312.4 x 275 mm (SC); same soft policy/promotion | `SC` screen; `SP`; no search validation needed; `AB` vs W1 reports `pair_kind: seed_baseline` + `ab_seed_baseline` WARN | **HOLD for the P3 F successor** - valid W400 v11-J seed baseline; it stores J, so it cannot measure improvement for an F arm. It remains valid for a W400-J cohort and is already in the inactive W400 queue. |
| W3 | `.../configs/crowe_x_compact_w400_cma.yaml`; same W400 brief (**J**) | queue `--budget 100`; config `100`; **no override -> 100** | `search`, screen, `--brief` pinned; night kind `search` | independent optimization arm (osse_rollback Crowe-X, 5 DOF, sigma0 0.12) | seed 346 x 248 x 183 mm (SC; 2519/24000; verify 2519/8900); W400 soft; measured W<400 | `SC`; `FM96` 96/96; `SP`; `PF0`; inherited for seed `fc403b07466a`; optimised pending | **HOLD for the P3 F successor** - valid separate W400 v11-J arm; score identity differs from W500/F. Same generator/bounds/seed as P3 `crowe_x_fit`, so running both is a cross-brief double-spend (composition decision, not invalidity). |
| W4 | `.../configs/crowe_x_compact_w400_control.yaml`; same W400 brief (**J**) | `run`; `budget: 1`; **single design, 1 evaluation** | `run`, screen; night kind `command` | seed baseline | seed 346 x 248 x 183 mm (SC); W400 soft | `SC`; `SP`; seed `fc403b07466a`; no acoustic run | **HOLD for the P3 F successor** - valid W400-J seed baseline; J cannot measure F improvement. Already in the inactive W400 queue. |
| W5 | `.../configs/biradial_compact_portrait_w400_cma.yaml`; same W400 brief (**J**) | queue `--budget 100`; config `100`; **no override -> 100** | `search`, screen, `--brief` pinned; night kind `search` | independent optimization arm (patent biradial, 8 DOF, sigma0 0.15; seed landscape despite filename) | seed 364 x 310 x 178 mm (SC; 1784/24000 screen and verify); W400 soft; measured W<400 | `SC`; `FM96` 96/96; `SP`; `PF0`; inherited for seed `56aeac1d883a`; corner orientation/refusal pending; optimised pending | **HOLD for the P3 F successor** - valid separate W400 v11-J arm; score identity differs from W500/F. Same generator/bounds/seed as P3 `biradial_fit` (cross-brief double-spend if both run); orientation caveat. |
| W6 | `.../configs/biradial_compact_portrait_w400_control.yaml`; same W400 brief (**J**) | `run`; `budget: 1`; **single design, 1 evaluation** | `run`, screen; night kind `command` | seed baseline | seed 364 x 310 x 178 mm (SC); W400 soft | `SC`; `SP`; seed `56aeac1d883a`; extreme corners not guaranteed landscape | **HOLD for the P3 F successor** - valid W400-J seed baseline; J cannot measure F improvement. Already in the inactive W400 queue. |
| W7 | `.../configs/crowe_v2a_compact_w400_cma.yaml`; same W400 brief (**J**) | queue `--budget 100`; config `100`; **no override -> 100** | `search`, screen, `--brief` pinned; night kind `search` | independent optimization arm; **Home-goal hypothesis under the strict-CD brief, not a like-for-like CD arm** (V2A is intentionally non-CD) | seed 375 x 310 x 223 mm (SC; 2169/24000); outer W ~381 mm with the 3 mm shell estimate (estimate, not measured); W400 soft; measured W<400 | `SC`; `FM96` 96/96; `SP`; `PF0`; inherited for seed `ec6090705597`; generator `materialize()` reads the raw product envelope even with `enforce:false` (D-15 item 5); optimised pending | **HOLD for the P3 F successor** - valid separate W400 v11-J arm; score identity differs. V2A is non-CD, so a strict-CD run is a hypothesis; 09 Q-G owner hold/isolate. Same generator/seed as P3 `v2a_fit` (cross-brief double-spend if both run). |
| W8 | `.../configs/crowe_v2a_compact_w400_control.yaml`; same W400 brief (**J**) | `run`; `budget: 1`; **single design, 1 evaluation** | `run`, screen; night kind `command` | seed baseline | seed 375 x 310 x 223 mm (SC); W400 soft | `SC`; `SP`; seed `ec6090705597`; no acoustic run | **HOLD for the P3 F successor** - valid W400-J seed baseline; J cannot measure F improvement. Already in the inactive W400 queue. |
| W9 | `.../configs/crowe_v2a_compact_w400_noncd_ref.yaml`; `.../briefs/home_two_way_80x50_room700_noncd_ref.yaml` (`0cd6e7fe...`, **v7 non-CD**) | `run`; config `budget: 1`; **single design, 1 evaluation** | `run`, screen; night kind `command` | **cross-brief diagnostic** (objective v7 non-CD; family-appropriate V2A reference) | seed 375 x 310 x 223 mm (same physical seed `ec6090705597`); W400-sized soft envelope; measured W<400 is physical only, not a score claim | `SP ef891c31...` (shared size policy only); `PF0`; seed mesh evidence inherited **only** if the design hash matches; screen grid is 18 points vs 24 for W400 v11, so do not compare screen `physical_id` or raw J (D-15 item 4); non-CD brief has no constancy block | **RESEARCH-ONLY** - one-design cross-brief diagnostic; never raw-J ranked; not searchable as `kind: search` (no constancy). |

---

## 3. Mapping table - the P3 staged artifacts found

P3 night: `runs/nights/campaign_home_2026-12-11_p3.yaml` (byte-identical copy in
`docs/evidence/campaign_home_2026-12-11/campaign_home_2026-12-11_p3.yaml`, sha256
`4BDCB4B26BCBD8D9E9694046DDA45CF9CCC7F333E71F5D2950925472F022FFE6`), lane `gpu`, 20 jobs.
All five search configs use `W500` + `fitness: home_w1_v1` (**F**). Night-level watchdog is
`{no_gain_valid: 0, stall_valid: 0, min_attempts: 50, refusal_max: 0.5}`: it disables the
no-gain and stall stops but **keeps** the refusal rule and the hard-coded bound-pin rule
(`pin_min_valid 30`, 3 of top 6), so a nominal P3 budget can still truncate early. This is
not `watchdog: false`.

| # | 1. Config path / brief path (identity) | 2. Effective budget (override -> effective) | 3. Route / night kind | 4. Scientific comparison class | 5. Physical size at seed; size5; promotion | 6. Validation evidence (exists / inherited / pending) | 7. Classification - reason |
|---|---|---|---|---|---|---|---|
| P1 | `examples/typologies/campaign_home_2026-12-11/hyb_ab_fit.yaml`; `examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml` (`d5f27c72...`, W500 v11, **F**) | night `--budget 150`; config `budget: 185`; **override 150** | `search`, `--mode screen`; night kind `search` | **P3 staged arm** (500-class hybrid; 11 DOF; sigma0 0.075; independent optimization arm) | seed `04d3561b8b20` = verified W1 leader 479 x 317 x 275 mm; **500-class, not a W400 promotion candidate** (measured W 479 > 400) | seed archive verify (W1 2.18 deg); refill `SC` 4462/24000; `GEO64` 64/64; **full-box mesh pending** (MANIFEST: verify-tier P2-P4 mesh not run); refill `search_preflight` (with prior-run history) warns `no_headroom` (seed equals prior best) and `history_unusable` | **ADMIT (staged F cohort; do not duplicate in a new YAML)** - P3's W1 scorer; seed is an archive-verified leader; budget as staged 150. Launch still gated by parent route admission (Q-A-D). |
| P2 | `.../hyb_ba_fit.yaml`; same W500 brief (**F**) | night `--budget 150`; config `budget: 165`; **override 150** | `search`, screen; night kind `search` | **P3 staged arm** (500-class hybrid; 11 DOF; sigma0 0.08) | seed `cd7f1fa3199c` = verified W1 leader 441 x 309 x 291 mm; **not a W400 candidate** (441 > 400) | seed archive verify (W1 2.40 deg); refill `SC` 4549/24000; `GEO64` 64/64; full-box mesh pending | **ADMIT (staged F cohort; do not duplicate in a new YAML)** - P3's W1 scorer; seed verified; budget as staged 150. |
| P3 | `.../crowe_x_fit.yaml`; same W500 brief (**F**) | night `--budget 120`; config `budget: 100`; **override 120** | `search`, screen; night kind `search` | **P3 staged arm** (compact Crowe-X; 5 DOF; sigma0 0.12); cross-brief sibling of W400 W3, **not a replicate** | seed `fc403b07466a` 346 x 248 x 183 mm (SC); W500 soft policy; measured W<400 promotion (physical only; score is W500/F) | W400 `FM96` 96/96 inherited for the seed/box because generator/bounds/mesh/solve blocks and seed hash match; P3 itself did not re-run mesh; optimised designs pending | **ADMIT (staged F cohort; do not duplicate in a new YAML)** - P3's W1 scorer; same physical seed as W3 but a different brief/fitness/seed stream. Do **not** relabel it a W400 arm. |
| P4 | `.../biradial_fit.yaml`; same W500 brief (**F**) | night `--budget 120`; config `budget: 100`; **override 120** | `search`, screen; night kind `search` | **P3 staged arm** (patent biradial; 8 DOF; sigma0 0.15); cross-brief sibling of W400 W5 | seed `56aeac1d883a` 364 x 310 x 178 mm (SC); W500 soft; measured W<400 (physical only) | W400 `FM96` 96/96 inherited for the seed/box; corner orientation/refusal caveat; optimised pending | **ADMIT (staged F cohort; do not duplicate in a new YAML)** - P3's W1 scorer; same seed as W5, different score identity; do not relabel W400. |
| P5 | `.../v2a_fit.yaml`; same W500 brief (**F**) | night `--budget 80`; config `budget: 100`; **override 80** | `search`, screen; night kind `search` | **P3 staged arm** (V2A 4 DOF; sigma0 0.18); **non-CD V2A scored under the strict-CD W500 brief** | seed `ec6090705597` 375 x 310 x 223 mm (SC); W500 soft; measured W<400 (physical only) | W400 `FM96` 96/96 inherited for the seed/box; generator envelope caveat; optimised pending | **HOLD** - 09 Q-G: non-CD V2A under a CD fitness/brief must be held or explicitly isolated as a hypothesis; owner decision; no pooled J/F with CD arms. |
| P6 | `docs/evidence/campaign_home_2026-12-11/installed_campaign.py stage/solve LEAD-500 12in` (no brief; parent run `20261210T081511Z-screen-cb8e6f`, design `04d3561b8b20`) | one fixed-pose staged case + one solve; **1 evaluation** | `command` (`stage` then `solve`); night kind `command` | **cross-family benchmark** (installed horn + woofer system; 10 vs 12 inch fixed-pose controls) | horn 479 x 317 x 275 mm; 12 in box (`_BOX` 0.42 W x 0.62 H x 0.42 D m; driver 0.26050656 m, driver_y 0.14 m); not a W400 bare-horn promotion | no case dir exists (`system_runs/campaign_home_2026-12-11_epw8` absent); stage identity/sha check is in the script but not run; no WP7a placement | **RESEARCH-ONLY** - fixed-pose system control, D-20 woofer matching is report-only, never promote as an optimised system. |
| P7 | `.../installed_campaign.py stage/solve LEAD-500 10in` | one case + one solve; **1 evaluation** | `command`; night kind `command` | cross-family benchmark (installed system) | horn 479 x 317 x 275 mm; 10 in box (driver 0.21019375 m, driver_y 0.179 m) | as P6 | **RESEARCH-ONLY** - as P6. |
| P8 | `.../installed_campaign.py stage/solve LEAD-420 12in` (parent `20261209T204746Z-screen-fad467`, design `d5f665f17c37`) | one case + one solve; **1 evaluation** | `command`; night kind `command` | cross-family benchmark (installed system) | horn 415 mm wide (H/D not cited in the sources read; do not invent); 12 in box | as P6 | **RESEARCH-ONLY** - as P6. |
| P9 | `.../installed_campaign.py stage/solve LEAD-420 10in` | one case + one solve; **1 evaluation** | `command`; night kind `command` | cross-family benchmark (installed system) | horn 415 mm wide; 10 in box | as P6 | **RESEARCH-ONLY** - as P6. |

Support jobs in the same night (not arms; no scientific classification): `g_p3_disk`
(`gate.py disk ... 20`, 20 GiB gate), `verify_hyb_ab_fit` / `verify_hyb_ba_fit` (top 3),
`verify_crowe_x_fit` / `verify_biradial_fit` / `verify_v2a_fit` (top 2), `readout_p3`.
They are `kind: command`; they are promotion/readout steps, not search budgets. If an arm is
not admitted, its verify job is not queued.

---

## 4. The P3 `v2a_fit.yaml` question (09 Q-G)

**Actual config YAML:** `examples/typologies/campaign_home_2026-12-11/v2a_fit.yaml`.
**Actual night YAML:** `runs/nights/campaign_home_2026-12-11_p3.yaml` (job id `v2a_fit`,
`kind: search`, `budget: 80`, `mode: screen`; config default `budget: 100`).
**State:** staged and queued, **not executed**.

Evidence of state:

- Controller log `runs/nights/queue_campaign_home_2026-12-11.log` first lines:
  `2026-12-10T19:20:11 queue start (pid 22700): campaign_home_2026-12-11_p1 -> ..._p2 -> ..._p3 -> ..._p4`
  then only `2026-12-10T19:20:11 starting campaign_home_2026-12-11_p1`.
- No `queue_campaign_home_2026-12-11_p2.log` or `_p3.log`; no P3 run dir; no run dir named
  `v2a_fit`/`crowe_x_fit`/`biradial_fit`/`hyb_*` was found.
- `tools/night_status.py --since-hours 24` (exit 1) shows the P1 lane locked by stale pid
  39788, running job `n420_2964_fit_c1` in `runs/20261211T022459Z-screen-c0ec91` with 21
  rows, newest 80 min old, and an `ALERT ... newest row is 80 min old (> 30)`. No controller
  or search process is alive (CIM query shows only the GUI, pytest and an unrelated export).
- `system_runs/campaign_home_2026-12-11_epw8` does not exist, so the installed cases were not
  even staged.

**Conflicting V2A prose (flag, do not resolve silently):**

1. `docs/evidence/campaign_home_2026-12-11/MANIFEST.md` line 15 (night table) stages
   "**Crowe V2A** (4 keys, ~375 mm) 80".
2. The same MANIFEST decision log item 6 says: "ATH and V2A: no in-window archived design
   (ATH ~H70/V61; V2A V ~8 deg wide); **not queued for the Home goal**."
3. 09 Q-G itself records "Manifest conflicting V2A prose (not queued vs P3 staged
   v2a_fit.yaml). Confirm P3 actual YAML."
4. The scratch W400 packet labels V2A a "Home-goal hypothesis under the strict-CD brief, not
   a like-for-like CD arm" and prepares a separate objective-v7 non-CD reference; the P3
   `v2a_fit` description says "upgraded scorer" but still uses the strict-CD W500 brief plus
   F. Neither P3 nor the W400 CD config is a family-appropriate non-CD benchmark.

Conclusion: the YAML is real and was staged/queued; the "not queued" sentence is stale for
this campaign. The scientific hold remains: 09 Q-G tells the owner to hold V2A or explicitly
isolate it as a non-CD hypothesis; no pooled J/F with CD arms.

---

## 5. Conflicts and material findings

**C1 - W400 J cohort vs P3 F cohort (identity, not invalidity).**
D-21's `search.fitness: home_w1_v1` is **opt-in** (D-21 item 1); G-S5 is the pilot that
decides whether it becomes the default. The MANIFEST sentence "every new search runs on the
upgraded scorer" is scoped to the P3 campaign, not a global rule. The eight W400 search/
baseline configs are a **valid, separate v11-J cohort**. They are HOLD for the P3 F successor
only because the score identity differs (W400 J vs W500 F), plus the existing owner
budget/trial and mesh holds listed in the rows. Do not silently add `fitness` to an existing
config and call it the same identity: a converted W400+F config is a new identity (new
`config_sha`), not the existing W400-J arm.

**C2 - Budget conflict; all of these numbers are real and none may be averaged.**
P3 night overrides: hyb_ab 185 -> 150, hyb_ba 165 -> 150, crowe_x 100 -> 120,
biradial 100 -> 120, v2a 100 -> 80. The W400 packet uses v2p 160, crowe_x 100, biradial 100,
v2a 100. 09 section 6 (geometry/optimizer report consolidation) and the P3 MANIFEST say
P3 allocations Crowe-X 120, biradial 120, V2A 80; 09 section 6 also says v2p 75 -> 160 with a
suggested 15-30 valid trial. D-15 item 1 already records the
budget conflict as an owner decision and says the queue is not active. Do not invent a
compromise cap.

**C3 - Duplicate physical questions under different score identities.**
The W400 `crowe_x`/`biradial`/`v2a` CMA configs and the P3 `crowe_x_fit`/`biradial_fit`/
`v2a_fit` configs have identical generator blocks, bounds, seed params and seed design
hashes (`fc403b07466a`, `56aeac1d883a`, `ec6090705597`); only name, description, brief_file,
`search.seed` and `fitness` differ. They are the same physical generator/seed under two
score identities, not two independent physical questions; running both is a cross-brief
double-spend, not an invalidity. They are **not** seed-variance replications (brief, fitness
and RNG seed all change at once). `search_preflight --ab` confirms
`pair_kind: cross_brief_diagnostic` and "changed searched bound keys: none"; matching bounds
alone do not prove cohort compatibility. Pick one score identity per lineage for any one
queue.

A recursive run-directory check (exact seed-hash directory names) found **no acoustic run**
for the four compact seed hashes `18a5c25adb1e`, `fc403b07466a`, `56aeac1d883a`,
`ec6090705597`. Only the hybrid seeds `04d3561b8b20` and `cd7f1fa3199c` have prior runs
(`20261210T081511Z-screen-cb8e6f`, `20261211T002017Z-screen-ad8ae2`; and
`20261210T110453Z-screen-4b1fea`, `home_extension_2026-12-09/integrated_refine/b/verify`).
Therefore the compact seeds' evidence is **mesh/shape only**, not archived W1 acoustic
evidence; do not call them archive-verified leaders.

**C4 - Preflight does not read `search.fitness` (evidence gap).**
`tools/search_preflight.py` contains no `fitness` occurrence; its `_arm_identity`/pair
classification compares generator, source, solver, start, optimizer and budget, but not the
fitness key. A future W400+J vs W400+F pair with the same brief/bounds/seed/budget could be
classified `matched_ab` even though J and F are different targets. The current W400 vs P3
pair is saved only by the brief difference (`cross_brief_diagnostic`). Do not use preflight
alone as proof of cohort compatibility; route the gap to the preflight owner. This document
does not edit the tool.

**C5 - P3 watchdog is not `watchdog: false`.**
The P3 night zeroes `no_gain_valid` and `stall_valid`, but the refusal rule
(`min_attempts 50`, `refusal_max 0.5`) and the hard-coded bound-pin rule (`pin_min_valid 30`,
3 of top 6, 3 % band) remain active. The W400 queue deliberately uses per-job
`watchdog: false` on all four searches. Nominal P3 budgets (120/120/80/150/150) are caps, not
guarantees; the P1 narrow arms exited 75 at 30/30/32 valid under the same night-level
watchdog. If a future owner-authorized queue wants full exploration budgets, it must choose
`watchdog: false` explicitly and record that as a deliberate exploration choice.

**C6 - P3 never executed; stale lock is not permission.**
The controller chain was launched, but only P1 started. P3 is staged/queued, not executed.
The GPU lock holder is stale and the P1 run is interrupted; do not clear the lock or start a
new controller in this lane. Parent owns the orderly hold/restart decision (09 section 1,
10 section 0).

**C7 - Installed 10/12-inch controls are not an optimized system.**
They are fixed-pose horn + woofer cases in `_BOX` cabinets (12 in driver 0.26050656 m,
driver_y 0.14 m; 10 in driver 0.21019375 m, driver_y 0.179 m; frame origin
`[0, shift_y, 0]`, cone center `[0, driver_y, 0]`, port center `[0, port_y, 0]`).
D-20 below-knee woofer matching is **research only**; no repo objective encodes it, and the
recent `target_profile` compiler is research-only and is not used by any brief in this
table. No WP7a placement/phase-alignment claim is made. Do not promote these cases as an
optimized system.

**C8 - Size policy is soft, but the candidate ceiling is a real guard.**
`enforce: false`, 1.30, sanity 1200, soft penalty 1.0/0.05 on both search identities. W400
candidate limits are 520/507/390; W500 are 650/507/390. Oversize to the candidate limit is
legal and penalized; beyond it the design is refused. Recorded exact-corner facts: v2p
504 mm depth is hard-refused and 55/512 exact corners are generator-refused; crowe_x 555 mm
width is envelope-refused; 12/512 v2p uniform samples exceed the 390 mm candidate depth.
These are not product-box rejections; they are candidate/resource limits. Promotion still
needs measured solved-mesh W < 400 mm.

**C9 - `resolved_brief_sha256` and `admission_id` are not score identities.**
Already stated in section 1. Repeat in any report: `ef891c31...` is shared by W400 CD and
W400 non-CD; `1f1b04e8...` vs `a695578f...` is the same W400 brief spelled differently.
Use `7d952879...`/`d5f27c72...`/`0cd6e7fe...` for brief identity.

**C10 - Scratch is gitignored.**
D-15 item 7: the geometry packet and this document will not appear in `git status`. The
tracked W400 brief copy is `examples/briefs/home_w400_2026-12-11/home_two_way_80x50_xo900_w400_v1.yaml`,
byte-identical (sha256 `1889EE16D456A490126FF55FFC599800C4D874320BCCFA5B2CB5223900162B7B`).
Any future queue file placed only under `scratch/` is not staged for commit; parent must copy
it if it is to be tracked.

**C11 - v2p and hyb_ab warnings that are not failures.**
v2p sigma0 0.07 has no run history (`recommended n/a`); 09 section 6 asks for a 15-30 valid
trial, the 07 directive uses 160. hyb_ab starts at the prior best `04d3561b8b20` (headroom only in the
two new apex-radius knobs); the refill preflight WARNs `no_headroom` and `history_unusable`.
Neither is a mesh/acoustic refusal; neither proves the arm will improve.

**C12 - No descriptor/QD/causality claim in this map.**
P3 has no CMA-ME/TuRBO/QD arm; the QD arm is P2 `qd_n420_d5f6` and is out of scope. Nothing
here uses archive descriptors as a score or claims that a descriptor causes W1 quality.
Archive quality (the verified W1 leaders 04d3/cd7f) is a seed property, not the objective.

---

## 6. Verification commands and exit codes (exact interpreter `.venv/Scripts/python.exe`)

Thread caps were set before the CPU checks:
`OMP_NUM_THREADS=OPENBLAS_NUM_THREADS=MKL_NUM_THREADS=NUMEXPR_NUM_THREADS=VECLIB_MAXIMUM_THREADS=1`.
No `--samples > 0` full-mesh run, no `run --dry-run` mesh build, no solve.

| # | Command (abridged only where noted) | Exit | Observed |
|---|---|---|---|
| 1 | `git status --short; git log --oneline -3` | 0 | HEAD `be6b5eb4`; dirty parent edits; untracked 09/10, `D15...md`, `gate_receipts.jsonl`, `test_brief_content_identity.py`, `test_search_preflight_ab.py`. No mutation. |
| 2 | `tools/search_preflight.py --samples 0 "scratch/closeout_queue_2026-12-10/geometry/configs/*.yaml"` | 0 | 9 artifacts; `job optimization 9/5/8/4`, `seed_baseline 0`; brief content `7d952879...` for eight and `0cd6e7fe...` for the non-CD ref; no WARN/HARD; `Result: ok.` |
| 3 | `tools/search_preflight.py --samples 0 "examples/typologies/campaign_home_2026-12-11/*_fit.yaml"` | 0 | 8 artifacts; `job optimization` 4/5/8/11 DOF; brief content `d5f27c72...`; no WARN/HARD; `Result: ok.` |
| 4 | `python -m hornlab_search.search.campaign_size_policy --config scratch/.../v2p_compact_w400_cma.yaml` | 0 | `admission_id ef891c31...`, content `7d952879...`, candidate limits `[520,507,390]`, product `[400,390,300]`, soft 1.0/0.05 |
| 5 | `python -m hornlab_search.search.campaign_size_policy --config examples/.../v2a_fit.yaml` | 0 | `admission_id 02ccd4ce...`, content `d5f27c72...`, candidate limits `[650,507,390]`, product `[500,390,300]` |
| 6 | `tools/run_campaign_night.py --night scratch/.../QUEUE_w400_2026-12-10.yaml --dry-run` | 0 | `night: closeout_w400_2026-12-10 lane=gpu (9 job(s))`; 5 command `run --mode screen`, then 4 search argv `--budget 160/100/100/100 --mode screen --brief ...`; per-job `watchdog: false` |
| 7 | `tools/run_campaign_night.py --night runs/nights/campaign_home_2026-12-11_p3.yaml --dry-run` | 0 | `night: campaign_home_2026-12-11_p3 lane=gpu (20 job(s))`; search argv in job order `--budget 150` (hyb_ab), `120` (crowe_x), `120` (biradial), `80` (v2a), `150` (hyb_ba), all `--mode screen`; verify/installed/readout commands as listed; size policy `02ccd4ce...` |
| 8 | `brief_content_hash(load_brief_context(p))` for the five briefs | 0 | W400 `7d952879...`; W500 `d5f27c72...`; CANON `752322463...`; NONCD `0cd6e7fe...` (and the examples W400 copy `7d952879...`) |
| 9 | `DesignSpace.from_config(load_config(p)).seed.hash()` for the 14 search/control configs | 0 | v2p `18a5c25adb1e`; crowe_x `fc403b07466a`; biradial `56aeac1d883a`; v2a/ref `ec6090705597`; P3 crowe_x/biradial/v2a the same three; hyb_ab `04d3561b8b20`; hyb_ba `cd7f1fa3199c` |
| 10 | `Compare-Object` between each W400 CMA config and its P3 fit | 0 | Only name, description, brief_file, `search.seed`, `search.fitness` and YAML block formatting differ; generator/bounds/mesh/solve blocks identical (biradial also only formatting for the bound mappings) |
| 11 | `Get-FileHash` W400 brief (scratch vs examples) | 0 | both `1889EE16D456A490126FF55FFC599800C4D874320BCCFA5B2CB5223900162B7B` |
| 12 | `Get-FileHash` P3 night (runs/nights vs docs/evidence) | 0 | both `4BDCB4B26BCBD8D9E9694046DDA45CF9CCC7F333E71F5D2950925472F022FFE6` |
| 13 | `tools/search_preflight.py --samples 0 --ab <v2p control> <v2p cma>` | 0 | `pair_kind: seed_baseline`; WARN `ab_seed_baseline`; exit 0 (would be 1 under `--strict`) |
| 14 | `tools/search_preflight.py --samples 0 --ab <W400 crowe_x cma> <P3 crowe_x_fit>` | 0 | `pair_kind: cross_brief_diagnostic`; `brief content d5f27c72 != 7d952879`; `changed searched bound keys: none`; WARN `ab_cross_brief` |
| 15 | `tools/night_status.py --since-hours 24` | **1** | Lane gpu lock stale holder pid 39788; P1 `n420_2964_fit_c1` 21 rows, newest 80 min old; ALERT; no P3 run; lane cpu free |
| 16 | controller log tail + `Get-CimInstance Win32_Process` | 0 | Only the p1 start line; no controller/search process alive; the P3 night was not reached |
| 17 | `Test-Path system_runs/campaign_home_2026-12-11_epw8`; `Get-ChildItem runs -Directory` filtered for P3 names | 0 | No P3 cases dir; no run dirs for `v2a_fit`/`crowe_x_fit`/`biradial_fit`/`hyb_*` |
| 18 | Recursive `Get-ChildItem runs -Recurse -Directory \| Where-Object Name -eq <seed-hash>` for the six seed hashes | 0 | `no run dir named 18a5c25adb1e`, `fc403b07466a`, `56aeac1d883a`, `ec6090705597`; `04d3561b8b20` has `runs/20261210T081511Z-screen-cb8e6f/designs/...`, `runs/20261210T151343Z-screen-a366c9/designs/...`, `runs/20261211T002017Z-screen-ad8ae2/designs/...`; `cd7f1fa3199c` has `runs/20261210T110453Z-screen-4b1fea/designs/...` and the `home_extension_2026-12-09` verify dir |
| 19 | `tools/search_preflight.py --samples 0 "scratch/.../configs/followon/*.yaml"` | 0 | 3 artifacts (`v2p_broad`, `crowe_x_expanded`, `ath_native_s1s2_research`); 9/7/2 free dims; W400 content `7d952879...` for the two Home arms; no WARN/HARD; `Result: ok.` (a directory-path invocation, not the glob, returned exit 2; the glob is the valid run) |
| 20 | `campaign_size_policy --config .../followon/v2p_broad_w400_cma.yaml`; seed hashes for all three follow-ons | 0 | admission `ef891c31...`, content `7d952879...`, candidate 520/507/390; seeds `18a5c25adb1e` (v2p broad), `fc403b07466a` (crowe_x expanded), `b930c6c35b14` (ATH native v4) |
| 21 | `brief_content_hash(brief_from_config(p))` for the three follow-on configs | 0 | v2p broad `7d952879710c...`; crowe_x expanded `7d952879710c...`; ATH native `efffcf7d46820ae09afea8dc03bac9cc94eb02e05fe7ff0fadbc111dbcc1858d` |

Note on #7: a first attempt piped the dry-run through `Select-Object -First 45`, which
closed the pipeline and reported `EXIT=-1`; it was re-run to completion with output
redirected to a temp file and returned **0** with 46 lines. The valid exit code is 0.

---

## 7. What the classifications imply

**P3 F cohort:** `hyb_ab_fit`, `hyb_ba_fit`, `crowe_x_fit`, `biradial_fit` remain the staged
F campaign. They are scientifically admitted with the row-level evidence (archive verify for
the hybrid seeds; mesh/shape for the compact seeds), but they are **not re-queued in a new
YAML**: a new YAML containing only these P3 carry-over arms would duplicate the staged F
campaign. Keep their brief content at `d5f27c72...` and never pool their F/J
with W400 records. `v2a_fit` remains held.

**W400 J cohort:** W1-W8 are a valid, separate v11-J cohort. They are HOLD for the P3 F
successor only because the score identity differs (W400 J vs W500 F), plus the row-specific
holds (owner budget/trial, V2A owner hold, pending optimised-design mesh). Their queue remains the existing inactive
`scratch/closeout_queue_2026-12-10/geometry/QUEUE_w400_2026-12-10.yaml`; it is not edited,
replaced or activated here. A W400+F conversion would be a new identity, not the existing
W400-J arm.

**Baselines:** W2/W4/W6/W8 are valid W400-J seed baselines for their W400-J arms; they do not
measure improvement for an F arm. The P3 F arms evaluate their seed at n=0 inside the staged
night; do not reuse a J baseline across an F identity.

## 8. Follow-on configs (geometry-specialist deliverables; mapping rows)

The three follow-on configs are geometry-specialist deliverables under
`scratch/closeout_queue_2026-12-10/geometry/configs/followon/` (with
`FOLLOWON_GEOMETRY_2026-12-10.md`). "Accepted stage 1/2/3" in that document means **specialist
acceptance**, not owner/queue authorization; its own hold list asks for owner/integrator
authorization and a real full mesh. They are not in the nine-artifact W400 table above.
The two W400 follow-ons resolve the same W400 brief content
`7d952879710c20c651cb1e28e61119854953ef6d5652ca3ee0f83c4c760312d9`.

| Config path / brief path (identity) | Effective budget / route | Scientific class | Size / seed | Required validation | Classification |
|---|---|---|---|---|---|
| `scratch/closeout_queue_2026-12-10/geometry/configs/followon/v2p_broad_w400_cma.yaml`; brief `scratch/closeout_queue_2026-12-10/geometry/briefs/home_two_way_80x50_xo900_w400_v1.yaml` (content `7d952879710c...`, W400 v11, **J**) | config `budget: 200`; no CLI override exists (no queue); route `search` (`--mode screen` if ever queued) | independent W400-J optimization arm (broad v2p; 9 DOF; sigma0 0.07) | seed `18a5c25adb1e`; 395.000 x 312.373 x 272.515 mm by `resolve_geometry` (compact report: 395 x 312.4 x 275 mm by shape_check; same seed hash, different measurement method - do not average) | geometry-only 81 valid / 15 refused; **full-mesh `--samples 96` (no `--geometry-only`) and DOF at the broad corners are pending**; owner v2p budget/trial (160 vs 15-30) and sigma0 no-history caveat | **HOLD** for the P3 F successor because the score identity differs; valid as a separate W400-J arm. Not admitted to any new queue; no full mesh yet. |
| `scratch/closeout_queue_2026-12-10/geometry/configs/followon/crowe_x_expanded_w400_cma.yaml`; same W400 brief (content `7d952879710c...`, **J**) | config `budget: 140`; no CLI override exists (no queue); route `search` (`--mode screen` if ever queued) | independent W400-J optimization arm (expanded Crowe-X; 7 DOF: adds `g_r_lip_mm`, `g_sf_amt`; sigma0 0.10) | seed `fc403b07466a`; 352.5919 x 254.0386 x 183.1946 mm by the rows fast path (compact report: 346 x 248 x 183 mm by shape_check; same seed hash and identical knob dict - rows inner mouth 346.5919 x 248.0386 plus 6.0 mm total shell = 352.5919 x 254.0386, while shape_check reports its own inner-mouth measurement 346.475 x 247.992; shell convention, not a design change) | geometry-only 96/0; **full-mesh `--samples 96` and DOF at the expanded corners are pending**; owner authorization for the expanded active set (geometry review section 5.1 / 09 section 6) | **HOLD** for the P3 F successor because the score identity differs; valid as a separate W400-J arm. Not admitted to any new queue; no full mesh yet. |
| `scratch/closeout_queue_2026-12-10/geometry/configs/followon/ath_native_s1s2_research.yaml`; brief `examples/briefs/campaign_2026-10-26_v4/native_ath_core_2in_v4.yaml` (content `efffcf7d46820ae09afea8dc03bac9cc94eb02e05fe7ff0fadbc111dbcc1858d`, legacy objective v4, 50 x 50) | config `budget: 100`; no CLI override exists (no queue); route `search` would be a legacy cohort, not a Home arm | legacy-ATH research arm (native OSSE, 2 DOF `s1`/`s2`; sigma0 0.15; production legacy envelope `dca6ddbd...`) | seed `b930c6c35b14`; W=H=397.000 mm, D 336.849-368.688 mm; geometry-only reports valid 0 / unvalidated 96 (native has no pre-mesh check); independent `resolve_geometry` 96/0 | **full mesh at the 12000 cap and a legacy ATH cohort decision are pending**; no WP7a/Home claim; `--geometry-only` is not a mesh result | **RESEARCH-ONLY** - not a Home candidate (single wall angle, 50/50 morph); J is not comparable with W400/W500 Home arms. |

The two W400 follow-ons are valid separate W400-J arms, not F arms. If the parent wants them in
the P3 F successor, a new W400+F identity is required (not an in-place edit); as W400-J arms
they remain in the existing inactive W400 queue until the owner decides otherwise.

## 9. Successor queue decision

**No successor queue YAML is created by this mapping.** Specifically:

- The W400 J cohort's queue remains the existing inactive
  `scratch/closeout_queue_2026-12-10/geometry/QUEUE_w400_2026-12-10.yaml`; it is not edited,
  replaced or activated.
- The F successor remains the staged P3 night
  `runs/nights/campaign_home_2026-12-11_p3.yaml` (byte-identical evidence copy under
  `docs/evidence/campaign_home_2026-12-11/`); it is not duplicated by a new YAML and is not
  edited in place.
- A new YAML containing only P3 carry-over would duplicate the staged F campaign; a YAML
  mixing W400 J with W500 F would mix score identities. Neither is created.
- Any future queue file is parent/owner work after the budget, identity and route decisions
  below are recorded.

## 10. Release blockers

1. **Stale GPU lock / P1 controller state** - stale holder pid 39788 and an interrupted P1
   run; removal is not authorized. Parent must reconcile the actual controller/lock and decide
   an orderly hold/restart.
2. **Owner budget ruling** - v2p 160 vs the 15-30 valid trial; P3/compact 100/100/100 vs the
   staged 120/120/80; hyb 185/165 vs the staged 150. No averaging.
3. **V2A** - hold or explicitly isolate as a non-CD hypothesis; owner decides. Do not pool
   J/F with CD arms.
4. **D-21 pilot decision** - G-S5 decides whether `home_w1_v1` becomes the default; it remains
   opt-in until then.
5. **Full-mesh preflight for the two new optimization arms** - v2p broad and crowe_x expanded
   have geometry-only evidence only; `--geometry-only` is not a mesh/DOF result.
6. **ATH legacy cohort decision** - objective v4, 50 x 50, native OSSE; not a Home arm and not
   rankable against W400/W500 Home J.
7. **Tracked-vs-scratch W400 brief duplication** - the scratch W400 brief is gitignored; the
   tracked `examples/briefs/home_w400_2026-12-11/home_two_way_80x50_xo900_w400_v1.yaml` is
   byte-identical. Parent must choose the tracked path for any future queue/provenance.

**Not claimed:** no mesh, solve, acoustic result, promotion, score improvement, cohort
compatibility, controller restart, queue creation or launch. No historical result, score ID or
run receipt was modified.
