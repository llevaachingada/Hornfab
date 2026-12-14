# Fixed-preview controls, 14 December — matched 80×50 vs the 80×60 mismatch

**Status:** local uncommitted review evidence. No solve, no GPU, no mesher, no live server, no commit.
Interpreter: `.venv/Scripts/python.exe` (this checkout). Base HEAD `b5bdeea5`, branch
`task/rev55-sci-2026-12-11`. Every number below was produced by the command shown, against the
dirty working tree on 2026-12-14 ~05:45–05:55 local.

This record answers the §10 next action "supply a matched Home fixture in addition to the mismatch
control" and reports what the control actually did.

## Command

```powershell
$env:OMP_NUM_THREADS='1'; $env:HORNLAB_GPU_LOCK='refuse'; $env:HORNLAB_BL_REAL_TESTS='0'
.\.venv\Scripts\python.exe -m hornlab_search.system.fixed_preview `
  --run <RUN> --design <DESIGN> --spec examples/systems/two_way_80x50_700_research.yaml
```

The spec's declared 80×50 target is a separate intent. The horn's own `brief_id` is read from the
stored asset, so a matched fixture means a design that was generated under the 80×50 brief, not a
re-labelled 80×60 design.

## Results (all exit 0, zero solves)

| Case | Run / design | Stored brief | aspect trials | sampled | LF pass | panel | pairs | frontier | mouth z (mm) | XO good |
|---|---|---|---|---|---|---|---|---|---|---|
| Mismatch | `20261212T181331Z-screen-fe7b79` / `cc2df68522be` | `home_two_way_80x60_xo900_w500_steady_2026-12-12` | 2,316 | 1,216 | 797 | 438 | 1,752 | **0** | 211.245 | — |
| Matched A | `20261209T031550Z-screen-fd61c9` / `00e2cfc04a64` | `home_two_way_80x50_xo900_w500_steady` | 2,316 | 1,216 | 797 | 438 | 1,314 | **0** | 201.987 | 57/57 |
| Matched B | `20261209T200205Z-screen-43e8c1` / `d22f9a6d46cd` | `home_two_way_80x50_xo900_w500_steady` | 2,316 | 1,216 | 797 | 438 | 1,314 | **0** | 189.647 | 57/57 |
| Matched C | `20261209T214122Z-screen-85fc28` / `1c765e0581c0` | `home_two_way_80x50_xo900_w500_steady` | 2,316 | 1,216 | 797 | 438 | 1,314 | **0** | 233.659 | 57/57 |

Mismatch wall time 1.75 s. The mismatch row reproduces every §10 count exactly (2,316 / 1,216 /
797 / 438 / 1,752 / 0 / 211.245 mm), so the §10 receipt is accepted as current-tree evidence for
that design.

Inventory context: 168 run configs and 2,524 stored `design.json` files carry the 80×50 Home brief,
so a matched fixture was available without any new solve.

## What this establishes

1. The "zero met the default frontier depth policy" outcome is **not** caused by the 80×60 brief
   mismatch. Three matched 80×50 assets, with mouth projections spanning 189.6–233.7 mm, also return
   zero frontier passes on the same spec and the same cabinet envelope.
2. The binding interaction is the default frontier depth policy against a mouth that projects
   forward 190–233 mm at this enclosure size. That is a policy/envelope question, not a brief or
   geometry defect, and it is an owner decision.
3. The pair count does separate the briefs: the 80×60 asset supports 1,752 box/XO pairs while all
   three 80×50 assets support 1,314, so band coverage — not the frontier — is the axis on which the
   mismatch case differs.

## What this does not establish

- No claim that the depth policy is wrong, or what it should be. The policy was not changed.
- No selection study, no coverage or preference claim, no ranking, no physical claim, no winner.
- Only one spec, one driver catalogue and three matched assets. This is a control, not a census.
- The 9 dB² XO screen and the 438 placements remain advisory; `quality` is `MAGNITUDE_ONLY` and
  phase stays unknown.

## Settled-state checkpoint receipts (14 December, after the two writer lanes)

Base HEAD unchanged at `b5bdeea5`; nothing committed. Two lanes ran on disjoint file clusters and
only the five files below changed. The other twelve reviewed files were byte-identical to their
pre-wave pins (`placement/feasibility.py` FFB8DAA160306A1B, `placement/preview.py`
0C19DFAD6D8AFE56, `preview_identity.py` D86A7ABF0649D78A, `crossover_study.py` 005F2A3468E0B60C,
`bass_reference.py` 6860F529C38B88ED, `fixed_preview.py` D28E4CF7A3AC0C36, `hw_new.js`
696D1351202FE5B7, plus five test files and `gui_hw_lifecycle.mjs`).

| File | Before | After | Change |
|---|---|---|---|
| `system/portfolio.py` | 0245BD3E6633E401 | 8F541B7D1BBAC941 | A2 blocker: design-hash / duplicate-id skips now emit named lost rows |
| `tests/system/test_portfolio.py` | 6EB91AB73137385C | 727EE4E43660CAE6 | completeness test for the same repro |
| `system/installed_work_audit.py` | 45F3013CC355590F | 83DF36F4D80681C7 | pinned 49-case v2 cohort + `--cohort v2` |
| `tests/system/test_installed_basis_audit.py` | B86CB348FFBF0C04 | 45482C1401810B5B | manifest pin (data-independent) + gated numeric reproduction |
| `tests/system/placement/test_preview.py` | C9812AD8E7B6D2AF | 480CAA9A31C9A04E | pins the known boundary-grazing degeneracy |

Replay block from §10, run once at the settled state (thread caps, `HORNLAB_GPU_LOCK=refuse`,
`HORNLAB_BL_REAL_TESTS=0`, 21 paths all present):

```text
381 passed, 3 skipped in 79.11s (0:01:19)        EXITCODE=0
SKIPPED [3] tests/system/test_bl_stage.py:344: real Boundary Lab staging gated off
```

The plan recorded 375 passed + 3 skipped. The six added tests are the two lanes' new tests; the
three skips are the same gated real-staging tests, not weakened assertions.

Cohort control (parent re-run, exit 0): `--cohort v2` returns `count 49`, `diagnostic_only true`,
all statuses `diagnostic_only`, 2,499 summed case-frequency matrices, 305 negative minimum
eigenvalues. FAV-009__10in at 50 Hz returns `0.14954142530444406 0.0008163324169084336`.

Independence note: the 49-case cohort is a *cohort* statement, not a tree statement. Whole-tree
today is 64 solved cases / 3,264 matrices / 401 negatives / median 9.652 % (p95 16.099 %) →
projected 0.883 % (p95 2.745 %); the §10 cohort values are 2,499 / 305 / 9.6337 % (16.0974 %) →
0.8772 % (2.7359 %), max Gram condition 4,339,678 vs 162.145, complex64 max change 6.493e-8. Both
values are recorded in the module docstring so neither can be read as the other.

## Diagnosis: the depth policy was not the blocker

The zero frontier count is explained by one line of the spec, not by the placement policy. The
policy keeps the mouth at or behind the baffle plane (forward projection 0 mm) and the horn's rear
inside the back wall. `panel_pose` clamps the horn's fore/aft shift into the range the spec declares,
and this spec declared `[-80, 80]` mm. These horns project 270–314 mm forward of their mounting
plane, so even the most rearward allowed shift left the mouth 131–190 mm ahead of the baffle.

Diagnostic run with the same four assets and the fore/aft range widened to `[-450, 80]` mm, all exit
0, zero solves:

| Asset | dz used (mm) | Mouth projection (mm) | Boxes passing the depth policy |
|---|---|---|---|
| mismatch 80×60 | −291.24 | 0.0 | 377 / 438 |
| matched A | −281.99 | 0.0 | 393 / 438 |
| matched B | −269.65 | 0.0 | 393 / 438 |
| matched C | −313.66 | 0.0 | 372 / 438 |

The remaining failures are shallow cabinets where the horn's rear would leave the back wall, which
is the correct physical refusal. Pose status stays `UNPROVEN` because displacement, flare, port exit
and clearances are still unmodelled; depth legality is not a physical-fit claim.

**Fixture change — withdrawn.** The fore/aft range was briefly widened to `[-450, 80]` to reach a
flush pose under the legacy policy. The owner amendment 2026-12-14 (AGENTS.md) supersedes that
policy for freestanding horns: a forward mouth is legal, no pose is forced flush, and the range is
evaluated as declared. The spec is back at `[-80, 80]`, so the `377 / 393 / 393 / 372` counts above
are a **legacy-flush flag artifact only** — they are not mechanical legality, not buildable poses and
not an acoustic match. The §10 mismatch receipt (mouth 211.245 mm, zero legacy passes) reproduces
from the current file.

## Consequence for the plan

The legacy flush policy is not a defect: it correctly refused a mouth that projected forward, and
the zero count was a bound artifact of a spec that could not express the required shift. For
freestanding horns the owner amendment 2026-12-14 replaces that rule: a separate horn may hang in
front of the cabinet, below its top edge, and overlap the woofer in front view. Only real finite 3-D
solid penetration, clearance below `c_req`, or the moving cone/frame sweep refuses a pose; front-view
overlap is a diagnostic and unknown support stays UNPROVEN.

So no selection study may be run on this document's legacy counts. That condition is now met: the
freestanding profile resolves as the default for new requests, `--placement-profile legacy_flush`
keeps the historical control exact, the preview body names
`geometry_first_placement_freestanding_v1`, and the workflow is exercised by tests. The settled-state
gate after that integration is `428 passed, 3 skipped` (the three real Boundary Lab staging tests),
up from 381 before the wave. The archive pilot then runs on the settled profile with a retained
observation list, not on any recovered historical count.
