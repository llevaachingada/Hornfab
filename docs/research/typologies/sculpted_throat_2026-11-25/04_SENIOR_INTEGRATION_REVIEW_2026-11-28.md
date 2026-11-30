# Sculpted throat — senior integration review (2026-11-28)

Reviewer scope: the sculpted-throat workstream ([handoff](00_HANDOFF_2026-11-25.md), [source check](01_SOURCE_VERIFICATION.md),
[audit](02_REFERENCE_AND_REPO_AUDIT.md), [optimizer note](03_OPTIMIZER_RECOMMENDATION.md),
[evidence](../../../evidence/throat_sculpting_2026-11-25/README.md)) against the handoff's six deliverables, and its consequences
for the CD-backbone line ([backbone dossier](../RETURNED_LIP_CD_BACKBONE_RESEARCH_2026-11-25.md)). Read-only review plus
CPU checks; no solve. Labels: [measured] = recomputed from files on disk in this review.

## Verdict

**Partially integrated: research, geometry and a CPU pilot are complete and committed (`2ad05ba0`); the family is not
usable by the search layer, the pilot's own release rule says hold, and two of its documents are stale.** Nothing in
it is wrong in a way that invalidates the results; the gaps are integration and bookkeeping.

## Deliverables vs status

| Handoff deliverable | Status | Evidence |
|---|---|---|
| 1. Reference and repo audit | **Done.** ST260-BLD STEP and STL sectioned; minimum wall 0.377–0.378 r0 at z 25.5 mm, STEP vs STL 0.016 mm RMS over 36,360 rays | [02](02_REFERENCE_AND_REPO_AUDIT.md), evidence README |
| 2. Versioned generator with tests, YAMLs, preview/mesh/search integration | **Code and tests done, integration not done.** `throat_sculpt_family.py` + `_throat_sculpt_v1.py` committed; `tests/test_throat_sculpt_geometry.py` 11 pass [measured]; **0 of 14 dispatch entries** in `grid.py` / `generated.py` / `mesh/build.py` [measured]; registration exists only as `dispatch_registration.patch` | this folder |
| 3. Geometry atlas | **Done.** 19 cases, analytic and emitted-mesh waists; `S_v20` refused by the symmetry-plane guard at epw 6/7.5/9 | GEOMETRY_ATLAS.md |
| 4. Matched acoustic pilot | **Run complete, readout stale.** `pilot_table.md` (23:35) holds all 18 solved cases; `MATCHED_ACOUSTIC_PILOT.md` (20:44) still says "running" and discusses two | pilot_table.md / .csv |
| 5. Optimizer recommendation | **Stale and, on the complete table, resolved to "hold".** It was written after two cases | 03 |
| 6. Index / knowledge updates | **Done.** Family card `docs/knowledge/typologies/throat_sculpt.md`, CODE_MAP and INDEX lines | card |

## What the complete pilot table says [measured, from pilot_table.md]

- **Every one of the 16 sculpt cases is worse than both controls by more than the 0.02 J numerical floor**: best `S_h10`
  +1.046 J (vs the station control 5.004), worst `P30_h` +23.1 J. By the optimizer note's own rule ("if every case loses to
  one of the controls by over 0.02 J … hold CMA release"), **the CMA lane is not released**.
- **The flare-delay slot is the only operator with useful authority**: `S_h10` lifts 8 kHz H 69 → 79° with V kept in 48–59°,
  at the cost of off-axis smoothness (weighted 0.426 → 0.990) and on-axis flatness. Larger slots break V (`S_h20` V 71° at 8 kHz).
- **True pinches and the BLD-like constrictions fail on this parent**: `P20_h` / `P30_h` / `X_bldfit_h` / `X_bldlike_h` collapse
  V to 28–33° at 6–8 kHz and raise J by 9–23. The ST260-BLD geometry does not transplant onto FAV-001's throat.
- Caveats carried over: BEAT CPU, ideal piston, one parent (FAV-001, osse_rollback, already CD-bodied at ~69° H),
  700 Hz brief; stationing sensitivity 0.0105 J; epw-9 and 12 kHz diagnostics were never run.

## Integration risks found

1. **Digest coupling [measured].** `rows_bb_v1` (`cd_backbone_rows_family._sources`) hashes all of `grid.py`, `profiles.py` and
   `throat_hv.py`. Applying the registration patch moves it; so does **the side-wall-ridge change currently staged in the index
   by another lane** (`3ce85c42…` at HEAD → `d6fb8c3a…` with the staged `grid.py`). Either commit orphans every saved
   `rows_bb_v1` design (the cd_variants evidence and the ~300 designs the 02 audit counted) unless they are replayed or the
   digest policy changes in the same commit. The sculpt lane recognised this and deliberately did not register; nobody has
   since owned the decision.
   **Update 2026-11-28 17:45 EST [measured]:** the side-wall-ridge edit has since been committed (`fae94e99`), and the digest at
   HEAD is `d6fb8c3a…`. `rows_bb_replay_check.py` (in the hardening folder) shows the saved cd_variants designs carry `344c386e…`
   and are **all refused** ("rows_bb_v1 schema or implementation differs from saved recipe"): they were already orphaned by an earlier
   `grid.py` edit before today. Their evidence numbers stand (stored responses are intact), but the designs cannot be re-verified,
   resumed or re-scored through the adapter until the digest policy is fixed or a replay shim is added.
2. **Registration is the only path to CLI `search`/`verify`/preflight.** Until then the pilot tool (`tools/geometry/throat_sculpt_pilot.py`)
   is the sole route, which bypasses the night runner, lock policy and dataset conventions.
3. **Stale status text.** The evidence README and MATCHED_ACOUSTIC_PILOT.md say the pilot is running; 03 recommends a search lane
   that the complete table rules out. A future agent reading only those would queue a CMA.
4. **Parent restriction.** The adapter accepts only `osse_rollback` rows, whose bodies are already CD (walls 40–50°). The operator
   was never tried where the backbone work shows the HF deficit actually lives (slow-flare parents).

## Recommendations

1. **Do not apply `dispatch_registration.patch` now.** Register only in a commit that (a) changes the digest policy so `rows_bb_v1`
   and `throat_sculpt_v1` hash the rows-generation functions they call rather than whole dispatch files (a new versioned kind if the
   policy changes), or (b) replays every saved `rows_bb_v1` design under the new digest and records the parity. The side-wall-ridge
   lane's staged `grid.py` edit raises the same decision today; it should be settled once, by the integrator.
2. **Close the pilot honestly**: update MATCHED_ACOUSTIC_PILOT.md, the evidence README and 03 with the full table and the "hold"
   verdict (owner lane; append-only notes if not theirs).
3. **Keep the one positive result**: a mild H flare-onset slot (10 mm) has HF authority on a CD-bodied parent. That is the same
   physics as the backbone's throat-transition finding (the first ~40–110 mm of wall decides 6–8 kHz). The combination worth testing
   is a mild slot on a backbone keeper, which needs either a slot operator inside the backbone kernel family or a composable
   overlay; it is not available today.
4. **Run the two diagnostics the sculpt lane specified but never ran** (epw 9, 2–12 kHz) on whichever horn is promoted.

## What this changed in the backbone line (done in this review)

See [cd_backbone_hardening_2026-11-28](../../../evidence/cd_backbone_hardening_2026-11-28/README.md): geometry audit with the sculpt
acceptance checks over 27 backbone candidates, loading-window robustness, digest guards, and the staged 2–12 kHz diagnostic.
