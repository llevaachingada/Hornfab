---
name: hornlab-shape-check
description: Design or edit a horn geometry variant in hornlab-search (new config, new knob values, a new hybrid or generator option) and prove it meshes before any GPU time - dof cap, brief envelope, round driver coupling, quarter/half symmetry - plus the fast tuning loop for mouth size and depth. Use whenever the owner asks for a new shape, a variant "like this one", a different coverage or size, or before queueing configs for a night.
---

# hornlab shape check

**Mesh policy (owner, 2026-12-16):** new freestanding configs use `mesh.rear_res_factor: 3.0` and the thickest outer wall of 5, 4 or 3 mm that does not fold (a fold left at 3 mm is logged in `outer_folded_cells`, never a refusal), interior at 6 EPW, routine top 16 kHz. Apply with `python -m hornlab_search.mesh.policy CONFIG --out NEW.yaml`. Never in a resume.

## Slice it first (owner, 2026-12-17)

`.venv\Scripts\python.exe tools/horn_sections.py CONFIG_OR_RUN [...] --png OUT.png` cuts the horn front to back and checks the owner's rules: top and bottom
never behind the sides, corners never ahead of the top, wall centrelines pinched in or flat, never bulging out. Open the PNG and look.
Run it on the seed, on samples across the bounds and on the best horn after about 20 solves. A warning means fix the shape or its limits, or ask the owner;
it is not a refusal in the score. Meshing and good scores prove nothing about shape.

## Read and write the geometry log

Read `docs/knowledge/GEOMETRY_LOG.md` first (throats: `docs/knowledge/typologies/throat_constriction.md`), add an entry for each new shape or hybrid, and
update it with the solved result. Wide horns: `docs/knowledge/typologies/wide_horn_design_rules.md`; report the working mouth (wall at 60 degrees) beside the outer size. Report lip depth at side, corner and top, and look at a top-down render: size and side-cut checks alone
missed 16 horns whose sides reached further forward than top and bottom (2026-12-16).

## Read the family's laws before choosing bounds

Find the type in `docs/knowledge/FAMILY_MAP.md` first. Before writing any `bounds:`, open `docs/knowledge/FAMILY_LAWS.md` and the family card under
`docs/knowledge/typologies/`, and read **all** of that family's joint validity laws — not only the one a
refusal happened to name. A bound legal in isolation can be illegal against the seed's other values, and
each violation surfaces as a separate refused eval. Examples in code: rolled axial relief ≤ 10 % of depth
and inward relief ≤ 15 % of height, disjoint non-dormant relief window, `width_lo > height_hi`
(`hornlab_search/design/generators/rolled_family.py:134-143`); Klangfilm `hv_core` and OSSE `aspect_ratio` /
R-OSSE `exponent` are throat-coupled or inert per mode. Check every bound endpoint against the seed's other
values before the first mesh.

## Size policy (mandatory)

Read AGENTS.md and docs/knowledge/SIZE_POLICY.md. Product fit and candidate admission
are separate: report measured W/H/D and utilization; valid product-oversize horns
are eligible for size5 scoring. Do not shrink or reject them merely to fit the product
box. A candidate ceiling or DOF limit is a separate refusal. Check the effective
resolved brief, not its name.

## The check (always, before queueing)

```
.venv\Scripts\python.exe tools/shape_check.py examples/typologies/<folder>/*.yaml [--save-mesh scratch/m]
```
CPU-only (gmsh); safe during a GPU night. Per config: generator refusal, dofs vs the screen cap, mouth W x H and
depth vs the brief envelope, and the driver coupling plane (mesh tag 2) vs the brief exit diameter. `--save-mesh`
keeps `mesh.msh` for the hornlab-render skill. Exit 1 if anything fails.

## Fast tuning loop (seconds, no gmsh) for rows generators

```python
from hornlab_search.design.generators import grid
pts, meta = grid.rows_grid_points(SPEC, knobs, {"driver": {"exit_radius_mm": 18.0, "exit_angle_deg": 2.0}})
meta["mouth_w_mm"], meta["mouth_h_mm"], meta["x_span_mm"]
```
Sweep a few knob sets in one script, retain physically valid candidates inside the resolved candidate ceiling (including product-oversize candidates), with the mouth size the
**family's own** sizing rule suggests, then run `shape_check.py` on the written config. The Keele K-law
(`25,400,000 / (f0 * coverage)` mm per axis) is a scoped **Keele/Bi-Radial starting estimate only**
(`docs/knowledge/claims/KH-001_keele_mouth_heuristic.md`): never a pass/fail gate, and not applicable to
JMLC/Le Cleac'h, OSSE/R-OSSE, tractrix or MEH. For other families or hybrids, check the family card or
contract in `docs/knowledge/` and let geometry, product envelope and BEM results decide.

## Pitfalls that cost iterations (2026-10-28)

- **Write configs with a Python file + `yaml.safe_dump`, not shell heredocs** with nested quotes (bash eval broke
  on triple quotes; single quotes inside a YAML single-quoted description broke the load).
- **Span, mesh quadrants and boundary conditions must agree**: confirm the actual geometric
  mirror planes, mounting and source/BC symmetry. For compatible rows routes, quarter maps
  to `mesh.quadrants: '1'` and half to `'14'`; do not infer solver symmetry from appearance
  or assume native formula and generated-grid paths share identical conventions.
- **Round coupling**: OSSE/R-OSSE `aspect_ratio` and the R-OSSE cross-section `exponent` reshape the throat itself
  (24x36 mm on a 36 mm driver). Lock `aspect_ratio: 1` (and `exponent: 2` for R-OSSE) and shape the mouth with the
  morph / superformula, whose windows open after the throat. Owner rule: round at the coupling plane is the safe
  default for prints; the effect of non-round coupling is unmeasured (memory note).
- **Envelope**: measure with the bbox (it includes the shell); X/star lobes push the diagonal extent past the
  axis width - check W, not just the axis radius.
- **DOF cap**: use the resolved per-task mesh/solve cap, backend and fidelity, not a universal
  12,000 screen limit. A successful mesh below the cap does not establish convergence.
  Adjust geometry or propose a separately validated policy; do not raise hardware caps blindly.
- **Constant directivity vs looks**: Salmon / Le Cleac'h rows are loading profiles and narrow at high frequency
  (670 stored designs: ~111 -> 70 -> 43 deg). For even coverage use `rows: {type: osse_rollback}` (OS throat +
  flutes + curled lip + superformula + a_fold/a_union petals). OS loading is set by `r0/tan(a)` (cone rule): a
  1.4" exit at 45 deg cannot load at 400-600 Hz; extra depth helps via OS `k` (slower throat), not narrower walls.
- **Generator changes are versioned**: follow `hornlab-generator-family` for new behavior
  and register via `family_registry.py`, not inline edits to digest-bearing `grid.py`.
  Check exact protected geometry, saved recipe and applicable capability tests; formula/native
  and generated routes can have different contracts. Do not infer BO support from a mesh pass.
- Brief changes for one experiment: copy the brief (`<name>_deep_v4.yaml`), never edit one a night uses.
- New typology / shape law: CLAUDE.md "Research grounding" applies (hornlab-typology-research); label
  experiments "LABELED HYPOTHESIS-SHAPE EXPERIMENT", no published names.

## Hand-off

Queue with the hornlab-night-queue skill; render with hornlab-render (`--save-mesh` output works directly).
A geometry that meshes is not yet a search worth running: before the night, run the economy gate in
`hornlab-search-economy` (`tools/search_preflight.py`) on every new box.
