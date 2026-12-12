# Contradictions found while preparing the 2026-12-11 system block

Read-only record. No source document named here was edited. Each item names both sides with
`file:line`, says why it matters for this block, and records the current reading. Nothing here is a
new contract or a silent correction of the older text.

## 1. "The 1400 Hz feature is undamped air inside the box" vs the library has no box air

**Claim A — explained by box air.**
`docs/CONTINUITY.md:626-627` (2026-12-08 night entry):
> "The 1400 Hz feature is explained: our cone and port fields reproduce Boundary Lab's result
> within 0.5%, and at 1400 Hz most of it comes out of the port. It is undamped air inside the box.
> The L1 1250-1600 Hz check is no longer needed."

**Claim B — the model has no box air.**
`tools/system/two_way_library.py:9-10`:
> "What it does not contain: the air inside the box, cone breakup, the surround, or a compression
> driver."

`docs/evidence/sys_block_2026-12-11/PLAN.md:15` and `:44` repeat that the library has no box air or
motor termination and that box/port loading must not be claimed from it.

**What the older closeouts actually established.**
`docs/handoffs/HORN_WOOFER_INTEGRATION_CLOSEOUT_2026-12-01.md:71-73`:
> "`dedea434`'s 1400 Hz feature is uninterpreted while its 1000 Hz dip is not (adjacent class)."
> "New from saved fields: the **port mouth radiates at 1400 Hz** in both builds, so no 1400 Hz
> explanation may omit the port"

and `:183` calls the L1 1250-1600 Hz diagnostic "the only test that decides whether the 1400 Hz
feature is physical or numerical". `docs/handoffs/HORN_WOOFER_REMAINING_2026-12-02.md:53-54`
repeats "uninterpreted" and "the port radiates at 1400 Hz". `docs/ISSUES.md:324` marks the L1 check
CLOSED with the same port statement.

**Why it matters.** The two_way_library mesh is three exterior surfaces (throat tag 2, cone tag 3,
port mouth tag 4) in one closed exterior model; there is no interior air volume and no passive port
duct. A 0.5 % per-surface exterior-field agreement with Boundary Lab does not demonstrate an
interior-air mechanism, and the port surface is driven independently rather than coupled to a box
resonance. The free 10/12 diagnostic and the GPU block's J8 rows must not cite the library as
evidence for "undamped air inside the box", port tuning, or a vented-box LF claim.

**Current reading.** The per-surface statement ("most of the 1400 Hz exterior field comes out of the
port surface") is compatible with the library; the physical explanation ("undamped air inside the
box") and the claim that the L1 check was unnecessary are not supported by this model. The
`CONTINUITY.md` entry is the newer dated text, but it describes a result the model cannot contain.
This is recorded, not resolved by rewriting either file.

## 2. `ISSUES.md:410` SCREEN_ONLY OPEN item vs `score.py:57-58` ineligibility

**Claim A — still winner-eligible.**
`docs/ISSUES.md:408-411` (2026-12-03 entry):
> "OPEN (unchanged): ... `score.py` `render_report` still treats `SCREEN_ONLY` as
> winner-eligible (owner/contract decision)"

**Claim B — the code excludes it.**
`hornlab_search/system/score.py:57-58`:
```python
#: SCREEN_ONLY means a null was neither found nor ruled out, so it cannot name a winner either.
_INELIGIBLE_PREFIXES = ("FAIL", "REFUSED", "BLOCKED", "PHASE_UNAVAILABLE", "SCREEN_ONLY")
```
`score.py:294-296` (`_has_ineligible_status`) and `:366-377` use that tuple to drop such rows from
`eligible` and to set `winner=None` with an explicit "ineligible status (FAIL, REFUSED,
SCREEN_ONLY, ...)" reason. `docs/CONTINUITY.md:632` (2026-12-08) says:
> "Fixed: a `SCREEN_ONLY` crossover row can no longer be named winner"

`docs/ISSUES.md:323` (same file, earlier entry) also says "DONE: ... `SCREEN_ONLY` winner".

**Why it matters.** J8/report rows must not treat a SCREEN_ONLY row as a winner, and a reader of the
current ISSUES log could believe the code still allows it. The 2026-12-01 closeout's
`admissible_rows: []` / `winner: null` (closeout section 1 line 28) is consistent with the code; it
is the 2026-12-03 ISSUES line that is stale.

**Current reading.** Code and the newer CONTINUITY entry agree: SCREEN_ONLY is winner-ineligible.
The ISSUES OPEN line is a documentation contradiction, not a live code behaviour. No source doc was
edited.

## 3. EPW=6 vs EPW=8: the "EPW=8" leader case is a mixed mesh and J3's literal pair is confounded

**Library baseline.** All 22 existing library cases record `elements_per_wavelength: 6.0`
(`system_runs/two_way_library/cases/FAV-*__*/case.json`). `tools/system/two_way_library.py:34`
freezes `F_MAX_HZ, EPW = 4000.0, 6.0`; `:179` writes that scalar into every `case.json`.

**Leader staging.** `docs/evidence/campaign_home_2026-12-11/installed_campaign.py`:
- `:37-42` copies the base-library `cabinets/<box>/exterior.msh` (the EPW=6 cabinet) into the
  leader library;
- `:47-48` saves `cabinet_epw = lib.EPW` and sets `lib.EPW = 8.0`;
- `:58` rebuilds only the **horn** quarter mesh at EPW=8;
- `:70-71` resets `lib.EPW = cabinet_epw` and calls `lib.build()`, so the merged case's
  `elements_per_wavelength` is 6.0 while `:73` adds `horn_epw: 8.0`.

The resulting leader case is therefore **mixed-EPW**: horn 8, cabinet/port surface 6. The scalar
field names the library default (6.0) in the old adapter; this block's adapter records
`horn_epw`, `cabinet_epw`, `mixed_epw` explicitly and refuses an unproven cabinet EPW
(`PREREGISTRATION.md` section 2.2).

**J3's literal pair is not a mesh bracket.** `docs/evidence/sys_block_2026-12-11/PLAN.md:57`:
> "J3 | mesh bracket: FAV-011__12in EPW=8 vs LEAD-500__12in EPW=6"

Neither case exists today: FAV-011 is solved at EPW=6, and LEAD-500 is specified to be staged at
horn EPW=8 (mixed with the EPW=6 cabinet). The pair also names two different horns, so it cannot
isolate a mesh effect. `PLAN.md:41-42` correctly says "Do not compare EPW=6 and EPW=8 cases before the mesh
bracket (J3)". `PLAN.md:66-67` records that the 22 existing cases are EPW=6 and EPW=8 is unmeasured.

**Why it matters.** A J3 pass/fail on the literal pair would be a horn-identity comparison, not a
mesh bracket. This block pre-registers `REFUSED: HORN_IDENTITY_CONFOUND` for the literal pair and
requires a same-horn EPW=6 vs EPW=8 pair (for example FAV-011 at both densities, or LEAD-500 at
both densities). The free 10/12 diagnostic is EPW=6 only and is not affected.

## 4. Balloon weights: theta-phi `sin(theta)` vs equal-area Fibonacci assumptions

**Stored library layout.** `system_runs/two_way_library/cases/FAV-001__12in/case.json`
`solver_meta.balloon_layout`:
> "theta-major; theta 0..180 from +Z, phi 0..360 from +X toward +Y; NOT equal-area: weight by
> sin(theta)"

The same wording is in `hornlab_search/solve/beat.py:558-560`. The stored `fields.npz` has
`balloon_dirs (2048, 3)` = 32 theta rings x 64 phi samples, and **no `balloon_grid` key**.

**System-layer assumption.** `hornlab_search/system/balloon_metrics.py:1-9, 41`:
> "Boundary Lab's full-sphere observation ... is an **equal-area Fibonacci point set** ... Equal
> weights are therefore correct for the sphere mean ... `QUADRATURE = "equal_area_fibonacci"`"

`hornlab_search/compare/bl_import.py:272,335` labels Boundary Lab balloons `balloon_kind=
"fibonacci"`; `hornlab_search/compare/hornfab_side.py:93` labels HornFab balloons
`balloon_kind="theta_phi"`. `hornlab_search/metrics/pattern_quality.py:13-14, 492-493` refuses a
balloon with no stored `balloon_grid` rather than silently recomputing with equal-area weights.

**Why it matters.** Passing the library's `balloon_pressure` to
`system/balloon_metrics.power_response(weights=None)` would take the equal-area branch and silently
mis-weight a theta-phi grid. The overlay therefore derives weights from the actual direction
vectors (ring solid angles, `sin(theta)`), refuses an equal-area/irregular set, and records
`quadrature="theta_trapz_sin_from_actual_dirs"`. The free diagnostic's balloon DI rows are computed
only on that route.

**Current reading.** Two balloon conventions coexist in the repository by design (BL Fibonacci vs
HornFab theta-phi), but `system/balloon_metrics.py` exposes only the equal-area default and the
library stores no grid label for its own balloon. The overlay's dir-derived weights are the honest
route for this data; the equal-area default must not be used on it. This is recorded, not changed
in production code.
