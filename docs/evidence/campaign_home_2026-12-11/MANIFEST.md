# Home campaign 2026-12-11 - manifest for owner sign-off (NOT launched)

Four chained nights, about 3.5-4 days of GPU at measured speed (~60-65 s per screen eval; caps sum ~67 h
plus verify). Every new search runs on the upgraded scorer (`search.fitness: home_w1_v1`, Phase S /
D-21) except the matched v11 control. Optimisers: CMA-ES, CMA-ME, TuRBO (owner instruction 2026-12-10).
All configs: one brief identity (`home_two_way_80x50_xo900_w500_steady`, size5 soft), except the neck
pilot, which keeps the handoff's embedded W400 study brief (single solves, judged by W1 only).

## Nights

| Night | ~Caps | What | Gate at start |
|---|---|---|---|
| `campaign_home_2026-12-11_p1` | ~14 h | disk gate; **G-S4** one-solve scorer end-to-end + gate; verify the 10 best sub-420 screen designs (none verified before); **G-S5** matched pilot: `n420_d5f6_fit` vs `n420_d5f6_v11` (same start/knobs/seed, 80 valid each); 12 native Crowe-neck screens (A395/B395, r14 = deliberate area-dip diagnostics); `n400_748a_fit` (width 350-400) and `n420_2964_fit` (second basin), 80 valid each; W1 readout | disk |
| `campaign_home_2026-12-11_p2` | ~18 h | chunk 2 of all four narrow arms to 160 valid (resume, same run dir); verify top 3 each; **TuRBO** follow-on from the narrow CMA rows (self-holds unless >=100 rows and >=0.5 deg gain); **CMA-ME** 8x8 H/V beamwidth map on the sub-420 space, 150 evals; readout | disk + P1 arms usable |
| `campaign_home_2026-12-11_p3` | ~20 h | 500-class hybrids `hyb_ab_fit`, `hyb_ba_fit` (150 each); compact sub-400 lineages from the geometry review: **Crowe-X** (osse_rollback, ~346 mm seed) 120, **patent biradial** (portrait, c>=0 coupled bounds, ~364 mm) 120, **Crowe V2A** (4 keys, ~375 mm) 80; verify each; **horn+woofer**: W1 leaders `04d3561b8b20` (479 mm) and `d5f665f17c37` (415 mm) staged and solved in 10- and 12-inch cabinets (fixed-pose controls, not WP7a placement); readout | disk |
| `campaign_home_2026-12-11_p4` | ~13 h | only if a narrow arm beat its seed by >= 0.10 deg W1 (frozen): chunk 3 to 260 valid; TuRBO round 2; final verify; readout | disk + `any_improved` |

Narrow arms (sub-420 / sub-400, owner priority, about half the search time): `n420_d5f6_*` from
`d5f665f17c37` (W1 2.75 deg, 415 mm), `n400_748a_fit` from `748aceaacb7c` (3.15, 400 mm),
`n420_2964_fit` from `296434a0914f` (2.88, 419 mm); width bound contains the size (knob tracks outer
width within 1 mm); 11 free knobs (k, q, H/V apex radii added to the 7 already searched).

## Decision log

1. Angle windows unchanged (H 75-85, V 45-55): the archive (22,538 solves) shows no gain from V 45-60
   or H 70-85 at <=420 mm; below 420 mm the H plane limits 100% of the top designs. Readouts still
   report a V 45-60 column (owner allowance).
2. Sub-400: no archived design reaches 3 deg; 0 were ever searched on W1. Width-bounded fitness CMA
   is the test, plus the H-throat neck pilot (the H plane is the limit).
3. Resumes of J-converged runs dropped (W1 flat after the first third of cma_a).
4. Home-goal brief not used for search (size-policy refusal); fitness supersedes it.
5. v2f roundover arm dropped (every value refused by the meridian guard).
6. ATH and V2A: no in-window archived design (ATH ~H70/V61; V2A V ~8 deg wide); not queued for the
   Home goal. AudioHorn long/roll variants scored 11-17 deg worst RMS on Dec 10; not re-queued.
7. TuRBO and CMA-ME included on owner instruction. Known risks: the Dec 9 TuRBO arms failed
   (GP fit; GeneratedSpace.normalize). The campaign driver only warms from the same config's CMA
   rows (same space), and holds itself when the row/gain floor fails. CMA-ME `infeasible_penalty: flat`
   (resample_strict is CMA-only). Neither is a default; compare against CMA at equal valid budget.
8. HF (4-16 kHz) and source-alpha brackets are **not** staged: their mechanics review was stopped.
   Add them after this campaign, or splice them into P3 once a config is confirmed.

## Geometry review (verified claims, `scratch/closeout_queue_2026-12-10/geometry/GEOMETRY_REVIEW_2026-12-10.md`)

Verified: biradial needs c >= 0 (L <= ~237 mm at 36 deg, <= ~191 mm at 42 deg for a 190 mm mouth radius), so its
bounds are coupled; V2A has exactly 4 searchable keys; osse_rollback wrap cap 200 deg; canonical_record_v2 cannot
search the probe's window coordinates. Refuted: native OSSE s1/s2 are not searchable in the staged ATH configs
(no ATH search arm). All 30 handoff configs mesh; none exceeds 400 mm. W400 brief recorded at
`examples/briefs/home_w400_2026-12-11/` (not used by this campaign: width bounds contain size).

## Checks run (receipts in this folder)

- Size-policy admission: P1 configs and `size_admission_later.log` - all admitted.
- `shape_screen_p1.log`: all 17 P1 configs mesh at screen (4288-5659 DOF / 24000).
- `dry_run_p1..p4.log`: `run_campaign_night --dry-run` exit 0 for all four nights.
- Phase S: `docs/evidence/closeout_scorer_2026-12-10/` (unit tests, CPU gates, 335 targeted tests).
- Not run (owner: "stop testing"): sigma preflight, verify-tier mesh checks of P2-P4 configs, full
  offline suite (code agent Q1). Failures in those surface as typed job failures, not silent results.

## Launch, pause, stop (owner only)

```powershell
.venv\Scripts\python.exe tools/night_status.py --since-hours 6
powershell -NoProfile -ExecutionPolicy Bypass -File tools\night_queue\launch_detached.ps1 -Script tools\night_queue\queue.ps1 -ScriptArgs "-Nights campaign_home_2026-12-11_p1,campaign_home_2026-12-11_p2,campaign_home_2026-12-11_p3,campaign_home_2026-12-11_p4 -Log runs\nights\queue_campaign_home_2026-12-11.log"
```

- **Pause** (holds before the next job; searches are chunked so this takes effect within ~2-3 h):
  `New-Item runs\nights\<current night>\PAUSE` ; resume: `Remove-Item runs\nights\<current night>\PAUSE`.
- **Stop a night** after the current job: `New-Item runs\nights\<night>\STOP`.
- Status: `tools/night_status.py --since-hours 12`; readouts: `READOUT_<night>.md` here.
- While a night runs: no edits to imported `hornlab_search/` code (08 handoff).
- Re-stage after edits: `.venv\Scripts\python.exe docs/evidence/campaign_home_2026-12-11/stage.py`.
