# STATUS_A — Lane A (GPU queue, runtime, Git, integration)

Updated: 2026-12-11 20:16 ET. Owner protocol 2026-12-11 20:00 governs; it overrides the plan where they differ.

## Done

- **Queue 1 (rev6a, `hornlab-runtime-rev6a` @ `ff6ccbc3`, night `runs/nights/rev6_queue1_2026-12-12.yaml`):**
  11 of 18 installed solves complete (12 in box), each 4.7–8.7 min, `exit 0`, peaks 3.4–3.9 GB.
  `i1_12in_ffef21b39989` was solving when the PAUSE was created at 20:14 ET; HL-1 resume has not started.
- **PAUSE armed** on the live night (`runs/nights/rev6_queue1_2026-12-12/PAUSE`); the running job is not
  killed, and the rev6b waiter stays blocked while the rev6a runner is alive.
- **rev6b ready** (`hornlab-runtime-rev6b` @ `e8f56a14`, night `rev6_queue1b_2026-12-12.yaml`, waiter pid
  34804 `-WaitPid 15900`): items 4-5 = HL-3, HL-2, CL-1, CL-2, CL-3, 200 valid each, then **B's 10 M-A
  verify solves** (appended 20:25 ET, dry-run exit 0, 19 jobs), plus identity pin and disk gates. Starts
  only when the rev6a runner exits; the PAUSE holds it.
- **M-A configs A-validated and committed** (`examples/typologies/campaign_rev6_2026-12-12/mechanisms/`,
  `ma_{7b8c,ffef}_{centre,pp,pm,mp,mm}.yaml`): `campaign_size_policy` 0/10 failures, `shape_check` all pass
  (3771-4644 dofs of 24000, matched aperture per parent, round coupling). M-B is closed (B's generator
  refusal at the pinned dose; kept in `science/refused/`).
- **R1-R4 landed** (typed seed logging, GRID wall analysis, stale-runner truth, append-only reload + identity
  pin); **R5 (b) BLOCKED** by the conservative valid under-count (163 draws for a 160-cap extension; first
  160 vectors identical) - fallback = fixed-cap child segments. Focused receipt 257 tests / 256 pass; the one
  failure is a pre-existing repo-count constant (`test_home_fitness_support.py`, 669 != 127) reproduced in the
  pristine worktree.
- **Plan §3.2-3.3 recorded** per owner: horn delay locked to on-axis phase alignment at fc, no free delay in
  the fitness; kappa recomputed after the in-phase re-score and frozen again; an unmeasured H or V angle is
  refused.

## Blocked / waiting

- **Parity solves (owner item 2): DONE** — both exit 0, both `all_pass=False`; see the table below.
  Queue resumed 20:27:31 on `05fe`; no PAUSE file and no lock left by Lane A.
- **No speaker ranking or day-0 loop** until `science/STATUS_B.md` says S2 PASS (owner item 5, latest).
- **Queue 2 not prepared** until `science/STATUS_B.md` says PASS for S1, S2 and S3 (owner item 8, latest).

## Parity solves (owner item 2) — DONE 20:27 ET

Both run from the main checkout, one at a time, `HORNLAB_GPU_LOCK=refuse`, queue paused and GPU lock free.

| case | exit | wall s | half solve s | half mesh | full-rebuild sha | comparison |
|---|---:|---:|---:|---|---|---|
| `FAV-001__12in` (horn EPW 6, run `20261120T084006Z-screen-fc4e18`/`4140768780f0`) | 0 | 181.7 | 129.2 | 8245 nodes / 16129 tris, quadrants 14, symmetry yz | `cd0c0867ef594ee8` = stored → MATCH | **all_pass=False** |
| `LEAD-500__12in` (horn EPW 8, run `20261210T081511Z-screen-cb8e6f`/`04d3561b8b20`) | 0 | 126.9 | 115.9 | 8017 nodes / 15685 tris, quadrants 14, symmetry yz | `2eb5f2e6f447183c` = stored → MATCH | **all_pass=False** |

Measured error (summary JSON: `speaker/parity/{FAV-001__12in,LEAD-500__12in}.json`; stdout:
`queue/parity/*.out`):

- `FAV-001__12in`: on-axis 2.234–2.546 dB (worst at 2000/4000 Hz), RMS60 1.993–2.457 dB, beamwidth
  1.29–26.13°.
- `LEAD-500__12in`: on-axis 2.314–2.517 dB, RMS60 2.004–2.459 dB, beamwidth 1.03–16.10°.

Both cases fail the S1 acceptance numbers (≤0.3 dB on-axis per driver, ≤0.5 dB RMS within ±60°,
≤1.5° beamwidth) by roughly 5–8× on the level terms, with a *systematic* signature: the same
~2.3–2.5 dB on-axis error and the same worst frequencies (2 kHz for tag 2, 4 kHz for tags 3–4) on
both mesh policies. The full-model rebuild sha matched in both cases, so the stored reference and the
half mesh are the same geometry — the disagreement is in the half-model solve or the comparison, not
in the identity gate. Lane A records the numbers; diagnosis belongs to Lane S / Lane B.

PAUSE removed at 20:27:31; queue resumed on `i1_12in_05fe12484ab9` (12th of 13 12-inch solves), so the
13-solve set S needs for the kappa freeze completes after `a6b3`.

**Leftover host (reported, not killed — owner rule):** the parity tool left an idle Julia host behind
(pid 24144, created 20:22:12, worker dir in `%TEMP%`, so lane-scoped `gpu-clean` does not see it; the next
job's pre-hygiene reported "no project Julia/BEAT processes found" at 1589 MiB baseline). It holds
≈0.4 GB VRAM and no solve. Lane S should shut its host down on exit; Lane A will not kill it.

## Read at 20:20 ET — `speaker/STATUS_S.md` (2026-12-11 20:20)

S is executing the owner delay decision: in-phase selection per fc (new score id), re-score of every stored
case, unfreeze + recompute kappa `cfdf60a43df3eaaf`, refuse an unmeasured H/V mean before the solve, and
installed mesh sha256 in the cache identity. `science/STATUS_B.md` is still absent.

S's dependencies on Lane A, mapped to this queue:

| S item | needs from A | state |
|---|---|---|
| 3 kappa final freeze | A's **13 x 12-inch** Queue-1 solves finished | 11/13 solved (10 done + `ffef` running when paused); `05fe` and `a6b3` are the next two jobs after the resume |
| 8 smoke + kill/resume | the two S1 parity solves to exist and pass in `speaker/parity/` | Lane A runs them at this pause |
| 6 `5f97` switch | half-model error from parity | follows from the parity summaries |

## Needs from Lane S (`speaker/STATUS_S.md`)

1. The smoke-run command + an explicit `READY` line (item 6); Lane A will pause between jobs, run it, do one
   kill/resume of that smoke run only, then resume.
2. Nothing else: `tools/system/speaker_solve_parity.py`, `speaker_solve.py`, `speaker_score.py` are present
   and unmodified by Lane A.

## Needs from Lane B (`science/STATUS_B.md` — absent)

1. PASS/FAIL for S1, S2, S3 (gates Queue 2).
2. No new horn configs needed for now: B1 (HL-2/3, CL-1/2/3) is already queued; M-A's 10 configs are
   present and will be appended after CL-3 (M-B closed per `science/B4_MECHANISM_PREREG.md`).

## Next actions (Lane A)

1. Pause confirmed -> two parity solves -> remove only that PAUSE file -> confirm resume -> record here.
2. At the rev6a/rev6b boundary: append B's 10 M-A verify solves after CL-3 (`--mode verify`,
   `HORNLAB_GPU_LOCK=refuse`, one fresh process each) and keep the night append-only.
3. Keep >= 24 h of ready work; check `STATUS_S.md`/`STATUS_B.md` at every check-in.
