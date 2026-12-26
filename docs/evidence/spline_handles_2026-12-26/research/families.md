# families (agent report, 2026-12-26, read-only)

Agent output, saved as received. Corrections are in check_repo.md and check_sources.md; they win.

## Summary

The repo already holds most of the loft/spline machinery, but nothing that combines all four needed properties: any solved host, exact zero, several local wall stations, and an independent diagonal.

- **Exact start on any solved horn:** of the registered families, only `canonical_record_v2` does this with usable knobs. On 633722def7dc its zero-edit is bit-identical [measured]. Its 4 knobs move only the vertical plane, late in the wall.
- **Nearest precedent:** `sculpted_rosse_dir_v2p_wall_v1` (G4) has 4 stations x H/V, C2, exact zero. It is locked to a v2p recipe, has no diagonal, and stops 20 mm before the lip.
- **Formula knobs cannot replace local handles.** Eleven v2p knobs leave 69% (rms) of the 633 bump unexplained, and 30-89% of generic local bumps [measured, linearised].

**Evidence against expecting an easy win:**
- G4, seeded on the exact parent 04d3561b8b20, found nothing better in 27 of 260 solves. It searched body and wall together, so it is inconclusive.
- All 18 fixed bumps on that parent made worst-plane wobble worse. 633722def7dc is one of them: J 1.989 to 1.953, but wobble 2.143 to 2.311 deg.
- Three earlier record-knob searches gained 0.015-0.227 J.

**Recommendation:** seed the proof of concept from 04d3561b8b20, not 633. Add a new record-host module rather than extending `record_body.py`. Use C2 or cubic B-spline handles in arc length, displacement along the surface normal, even azimuth modes, and zero-centred knobs. The digest must cover code as well as points. `record_body.py` hashes only the points, so an edit to `edits.py` would silently change saved knobbed designs.

## Report

## Scope
Read-only, CPU only. No web sources were used in this lane. "Measured" means a repo artifact or my CPU probe on 633722def7dc / 04d3561b8b20. Probe scripts `probe1.py`-`probe5.py` and `knobcount.py` are in the session temp folder. Paths are relative to the repo root; `gen/` = `hornlab_search/design/generators/`.

## 1. Family table
"Searched" = most common free-knob counts over 2,332 stored run configs [measured].

| Family | Governing function | Searched | Global or local | Azimuth blend | Smoothness |
|---|---|---|---|---|---|
| `sculpted_rosse_dir_v2p` (parent) | R-OSSE meridian per azimuth, superellipse mouth, 8-42 mm throat collar (`hornlab_search/geometry/_sculpted_rosse_v1.py:93-143`) | 13 or 11; example run 9 | mostly global (section 2) | cos²/sin² plus independent 45° term (`Planes.at`) | C2 collar gate |
| `osse_rollback` | OSSE wall plus return, per azimuth (`grid.py`) | 6-11 | global | cos²/sin² for the split-plane k and s laws | not checked |
| native OSSE / R-OSSE | Ath formulas, morph, `az_*` laws | 6-18 / 11-17 | global; `az_fold_*` is local in azimuth only | superformula, cos powers | formula |
| `rolled_family_rect_*` | exponential spiral, superellipse section, relief window | 3-17 | global plus one relief window | cos² | C2 windows |
| `klangfilm_lame_hv_core` | wall slope law in z, integrated; Lamé section | 12 | global | Lamé section | C2 gate |
| `fav008_roll_v2` / `v4` | separate H/V/diagonal joins and return radii | 8 / 16 available | regional | H/V/D controls | not checked |
| `lecleach`, `iwata_ar`, `salmon_elliptical` | horn-equation marches | 3-6 | global | per-row march | march |
| `keele_sweep_v1` | power-series walls, swept and intersected | 10 available | global | swept intersection | not checked |
| `directional_throat_v4` / `v5` | C2 quintic throat overlay | 9 / 10 | local, throat | rounded crest arc | C2 |
| `rows_bb_v1`, `*_bb_v1` | wall-angle schedule blended into parent | 6-17 with parent | regional, throat to lip | cos²/sin² | C2 schedule |
| `beak_v1` | axial rim shift | 8-13 with parent | local, late wall | H, V, sin²2φ | C2 |
| native FREEFORM | Hermite spline through anchors | 11 | local handles | section stations | C1 |
| native ICW | cubic B-spline curvature | 5-6 | global | one meridian plus morph | curvature C2 |
| `canonical_record_v2` | stored points | 0 in 386 of 392; 2 or 4 otherwise | V plane, late wall | sin² only | mixed (section 4) |
| `directional_wall_v1` (research only) | wall angle along the wall, integrated | 20 | global, solved | 5-point even cosine series | C2 turns |

## 2. How local are the parent's knobs? [measured, linearised at 04d3561b8b20]
Share of wall area moved by more than 10% of that knob's own peak:
- `g_k` 0.97, `g_q` 0.78, `g_apex_radius` 0.75, `g_angle_h` 0.64, `g_angle_d` 0.63.
- The smallest are `g_angle_v` 0.25 and `g_exponent` 0.26. Those are confined in azimuth, yet `g_angle_v` still runs from 27% to 100% of the V wall.

Eleven knobs span about 6 effective shape directions (singular values above 5% of the largest).

Fraction of a target shape the knobs **cannot** make (rms, normal displacement):

| Target | 9 knobs | 11 knobs |
|---|---|---|
| +3 mm V bump of 633 | 0.74 | 0.69 |
| bump at 20% of wall, V | 0.95 | 0.89 |
| bump at 35%, diagonal | 0.75 | 0.70 |
| bump at 50%, H | 0.68 | 0.61 |
| bump at 80%, H | 0.44 | 0.30 |

Local handles therefore add real freedom, most of it in the first two thirds of the wall. The reverse also holds: 15 local modes miss 86-90% of the width and height knobs. Handles complement the formula; they do not replace its size knobs.

## 3. What is already loft-like, and what each cannot do

| Item | What it is | Cannot |
|---|---|---|
| `examples/freeform_sculpt.yaml` | 11 knobs: 4 radii per plane, 2 mouth angles, exponent | hold a returned lip; move z (pinned); represent an arbitrary host |
| FREEFORM `profileH` / `profileV` / `crossSections` | PCHIP-seeded cubic Hermite; 2-32 section stations | z must strictly increase (mesher `freeform.py:590`), so no rolled lip; C1 only; diagonal only through section shape |
| `perturb` `h_u*` / `v_u*` (`gen/profiles.py:1168`) | per-segment radius increments on formula anchors | local edits: a change carries downstream; forward FREEFORM only |
| ICW | curvature B-spline; the only true curvature handles, and it can roll back | separate H and V meridians; exact start (the seed is a fit) |
| `rows_bb_v1` | constant-angle backbone blend | arbitrary shape (one schedule, 4 knobs); parent whitelist (`cd_backbone_rows_family.py:33`) |
| `throat_sculpt_v1` | slot delay plus cos 2/4/6φ radial sculpt | leave the throat core; `osse_rollback` parents only; dispatched nowhere |
| `..._midbody_v1` | one C2 H bulge | V or diagonal; v2p parents only; settled negative for the 1.26-1.6 kHz dip |
| `..._entry_v1` | wall-angle dose near the throat, H and V | diagonal (held exact); v2p parents only |
| `..._wall_v1` (G4) | 4 C2 bumps x H/V, ±8 mm limit | diagonal of its own; lip; record hosts; frozen-body search (needs all 21 knobs named) |
| `_sculpted_host_v1.shape_host` | body and terminal windows x H/V/diagonal, radial and axial, on any host | multi-station control; not registered |
| `geometry/edits.py` | `apply_radial_edit(rec, delta(u, φ))`, a ready hook for any smooth field | radial only, z fixed; only 2 of its edits are exposed as knobs |

## 4. The `record_body.py` mechanism
- **Host:** points are stored inline. `rows.implementation_sha256` is the sha256 of sampler version, shape and float64 bytes (`points_digest`, lines 88-105), re-checked at 302-305.
- **Knobs** (lines 155-164): `g_vt_mm` is total V mouth height; `g_vt_hold` holds back early V growth (0-0.9); `g_beak_v_mm` is axial V lip projection (-30 to 60); `g_beak_start` is where it starts (0.3-0.95).
- **Application** (203-233): vertical timing, then beak. An edit is refused only for checks the host itself passes, plus a lip clearance of 2 mm or the host's own.
- **Search rule** (249-265): bounds must contain the host value.

Limits that matter here:
1. **Code is not in the identity.** The module has no `implementation_digest` [measured]. A change to `edits.py` would silently alter saved knobbed designs.
2. **`g_vt_*` is C1 only.** It uses a cubic smoothstep (`edits.py:35`); the beak uses a C2 quintic.
3. **Position is station index, not arc length.** On 633, index 0.6 is 69% of the H wall and 75% of the V wall.
4. **`g_vt_mm` is absolute** and search values round to 10 decimals, so a seeded search may miss the exact host digest [inferred]. Zero-centred knobs avoid this.
5. **Lopsided on half-span records.** A 10 mm beak moved the lower lip 0, sides 5, upper 10 mm [measured]. The existing half test checks only the upper edge.
6. **Not in `generated_knobs_families`**, so knob recovery from a saved design is missing.
7. **Radial edits fade near the mouth.** On the H wall the normal's radial share is 0.44 at 70% of arc and 0.06 at 85%. Use normal displacement.

`FAMILY_MAP.md:66` says this type "has no knobs"; that is out of date.

## 5. Who can start exactly on an arbitrary solved horn?
- **Registered, with usable knobs:** only `canonical_record_v2`. Points and digest reproduce exactly on 633 [measured].
- **Partly:** `directional_throat_v5g` accepted 633 as parent. With no knobs the inner wall is identical but the outer shell differs by up to 2.31 mm. Depth 0 is refused, so there is no continuous path from zero, and all 24 deformations I tried were refused.
- **Kernels only:** `_cd_backbone_v1`, `_rim_beak_v1` and `_sculpted_host_v1` return the same array at zero on 633, and small non-zero edits passed. Their family wrappers restrict parents, or do not exist.
- **Exact only on their own parent:** wall, midbody, entry, throat.
- **Not exact:** FREEFORM, ICW, `directional_wall_v1` (about 4 mm fit to the proven horn, `lean_parameters.md`).

**Shell trap:** 633 was solved with `outer_offset: normal`. The default `grid` shell would change the solved body, so a new family must carry the host's shell mode.

## 6. Prior results that bear on the decision
- **G4** (`docs/evidence/campaign_rev6_2026-12-12/science/G4_WALL_SEGMENT.md`): seed F 0.6849, best modified 0.7740, 27 of 260 solves, never resumed. Body knobs moved too, so it does not isolate the handles.
- **Fold study on 04d3561b8b20** (`docs/evidence/fold_study_2026-12-10/audit.json`): worst-plane wobble 2.143 deg native. Best arms: H in 3 mm 2.309, 633 (V out 3 mm) 2.311. All 18 were worse. 633 did cut H wobble 1.77 to 1.57 while V rose 2.14 to 2.31, so single bumps trade planes. Combined or sub-3 mm moves were not tested there.
- **Record-knob searches** (`docs/evidence/PRIORITY10_QUEUE_2026-11-19.md:201-202, 410`): +0.029, +0.227 and +0.015 J. The first two were blamed on a mismatch between knobs and score.
- **An earlier note proposed the same idea:** `docs/handoffs/HORN_GEOMETRY_REFINEMENT_OPUS_RESEARCH_NOTE_2026-12-16.md`, section 3.

## 7. What a new record-host family must implement
**Do not extend `record_body.py` in place.** The generator-family skill requires new behaviour in a new module.

1. **Module:** `KIND`, `SCHEMA`, `KNOBS`, `is_family_spec`, `implementation_digest`, `design_params`, `resolve_grid` (returning `inner_points`, `outer_points`, `meta`), `validate_grid_params`, `validate_search_config`.
2. **Two digests:** host points, and code (module, basis kernel, shell and check modules, LF-normalised). `rows.implementation_sha256` must be present, because `grid.rows_grid_points` branches on it. Avoid hashing `grid.py`; that is what orphaned `rows_bb_v1` recipes.
3. **Meta:** `quarter`, `row_span`, `source_auto_angle_deg`, `mouth_w_mm`, `mouth_h_mm`, `x_span_mm`, host and edited digests.
4. **Zero:** return the host arrays untouched when all knobs are 0.
5. **Registration:** add to `_added()` in `family_registry.py`; that covers all four routes. Leave `bo_surface_families` alone until tested.
6. **Tests that will fail until updated:** the exact lists in `tests/test_family_registry_and_directional_throat.py:33-45`, and `tests/test_family_map.py` (needs a backticked map row). Update the card and `FAMILY_LAWS.md` too; I found no test forcing the laws entry.
7. **New tests:** bitwise zero, tamper refusal, protected source ring, exact knob set, size-policy cases, unchanged digests of existing kinds.
8. **Mounting:** explicit bodies are refused with an enclosure (`mesh/build.py`).
9. **File size:** the points are about 284 kB of JSON per design, repeated in every search row.

**Geometry check of the idea [measured]:** 18 normal-displacement fields on 633 (6 cubic B-spline handles x constant, cos 2φ, cos 4φ), one at a time at ±3 and ±6 mm, all passed the shell and self-approach checks; minimum clearance 11.1 mm against 11.9 native. No mesh was built.

## 8. Challenge to the leading architecture
The direction is sound, with four changes:
- New module, not an extension.
- Arc-length position and normal displacement, not station index and radial.
- Include a diagonal mode: G4 lacked an independent one.
- Search handles with the body frozen, the test G4 did not run.

The main risk is acoustic, not geometric: this parent already sits at a local best for every single bump tried.

## Key claims

- (measured) canonical_record_v2 is the only registered family that starts exactly on an arbitrary solved horn and has usable knobs; its zero-edit on 633722def7dc is bit-identical in points and digest.
  - CPU probe1.py on runs/20261210T152135Z-screen-619e73 design 633722def7dc; hornlab_search/design/generators/record_body.py:273-313. V5g accepts the host only as a no-knob control, with a different outer shell.
- (measured) The existing record knobs move only the vertical plane, late in the wall; there is no H, diagonal or multi-station handle.
  - record_body.py:155-164 and 203-233; hornlab_search/geometry/edits.py:58-89 (sin^2 azimuth weight in both edits)
- (measured) The 11 commonly searched v2p formula knobs cannot reproduce 69% (rms) of the +3 mm bump in 633722def7dc, nor 30-89% of generic local bumps, so local handles add real freedom.
  - CPU probe2.py: linearised normal-displacement Jacobian at 04d3561b8b20, area-weighted least squares
- (measured) A close version of the proposal was already run on this exact parent: G4 (4 C2 stations x H/V plus 13 body knobs). The unmodified seed stayed best after 27 of 260 solves, F 0.6849 against 0.7740. It was never resumed and mixed body with wall knobs, so it is inconclusive.
  - docs/evidence/campaign_rev6_2026-12-12/science/G4_WALL_SEGMENT.md; runs/20261212T170210Z-screen-b615db/search.ndjson
- (measured) 633722def7dc is not an improvement on the owner's angle-hold measure: J fell 1.989 to 1.953 but worst-plane wobble rose 2.143 to 2.311 deg. All 18 fixed bumps on this parent worsened worst-plane wobble. The proof of concept should start from 04d3561b8b20.
  - docs/evidence/fold_study_2026-12-10/audit.json (parent a arms); README.md section 3 says 'no promotion'
- (measured) Three earlier searches with the record knobs gained only 0.029, 0.227 and 0.015 J; the first two were attributed to a mismatch between those knobs and the dominant score term.
  - docs/evidence/PRIORITY10_QUEUE_2026-11-19.md:201-202, 410 and the term split below the table
- (measured) record_body.py hashes only the host points, not the edit code, so changing geometry/edits.py would silently change what saved knobbed designs rebuild to. A new family needs a code digest as well.
  - record_body.py:88-105 and 302-313; probe shows no implementation_digest attribute; tools/search_preflight.py:317-319 notes the same
- (measured) Native FREEFORM spline profiles cannot represent the example horn, because anchor z must strictly increase and the horn has a returned lip; the meridian spline is also only C1.
  - .venv/Lib/site-packages/hornlab_mesher/freeform.py:590 and 792-827; host apex at station 76-82 of 96 (probe1.py)
- (measured) Smooth normal-displacement handles are geometrically safe on this host: 18 fields (6 cubic B-spline handles x 3 even azimuth modes), one at a time at +/-3 and +/-6 mm, all passed the shell and self-approach checks, minimum clearance 11.1 mm against 11.9 native.
  - CPU probe3.py using lame_shell.offset_quarter_surface and sculpted_rosse_family._check_surface; no mesh built, no combinations tried
- (measured) New handles should use arc length and normal displacement. The current edits use station index (index 0.6 is 69% of the H wall, 75% of the V wall) and radial motion, which has almost no normal effect near the H lip (0.06 at 85% of arc).
  - edits.py:29-53; CPU probe1.py
- (measured) Existing record knobs act lopsidedly on half-span records: a 10 mm beak moved the lower lip 0, sides 5 and upper lip 10 mm, and the current half test does not catch it.
  - CPU probe4.py; tests/test_design_record_body_half.py:164-176 checks only the upper edge
- (measured) Registering a new family means a new module appended to _added(), which covers all four dispatch routes, plus updating the exact lists in the registry test and adding a FAMILY_MAP row. No test was found that forces a FAMILY_LAWS entry.
  - family_registry.py:24-54; tests/test_family_registry_and_directional_throat.py:33-45; tests/test_family_map.py:26-29; .claude/skills/hornlab-generator-family/SKILL.md

## Gaps

- No web or literature work was done in this lane; the Boundary Lab Q&A was not checked, and external papers cited in the repo's 2026-12-16 note were not opened.
- No mesh, GPU or solver run. The handle fields were checked only by sampled shell and self-approach tests, one at a time, not in combination.
- The knob-coverage figures are linearised around one parent (2% range steps). Large knob moves or another parent may behave differently.
- Whether handles improve the angle hold is unknown. No search has moved smooth handles alone with the body frozen, and the fold study tested only single bumps of 3 mm or more, with a finest top frequency of 8 kHz.
- The 12.7 kHz owner requirement was not assessed: the fold study and G4 were scored to 8 kHz.
- Smoothness class of osse_rollback, fav008_roll and keele_sweep was not derived; several kernels were read only by docstring and key list.
- Knob counts come from stored run configs, including single-solve jobs with no free knobs; configs outside runs/ were not counted.
- The claim that the rounded absolute g_vt_mm seed can miss the exact host digest is inferred from the rounding rule, not tested through a search config.
- The host's outer shell must stay 'normal' for 633722def7dc; the acoustic effect of switching to the default shell was not measured.
- docs/reference/TYPOLOGIES.md and docs/CODE_MAP.md were only searched, not read in full.
