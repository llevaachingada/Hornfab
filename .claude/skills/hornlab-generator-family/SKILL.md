---
name: hornlab-generator-family
description: Add or change a horn generator/typology implementation in hornlab-search without silently orphaning saved recipes. Use when the behaviour change is not a knob default (new shape law, new family, new adapter), when wiring a new generator module into the dispatch lists, or when a recipe is refused for schema/implementation mismatch. New typology/objective research is hornlab-typology-research; a knob-only variant is hornlab-shape-check.
---

# hornlab generator family

**Mesh policy (owner, 2026-12-16):** new freestanding configs use `mesh.rear_res_factor: 3.0` and the thickest outer wall of 5, 4 or 3 mm that does not fold (a fold left at 3 mm is logged in `outer_folded_cells`, never a refusal), interior at 6 EPW, routine top 16 kHz. Apply with `python -m hornlab_search.mesh.policy CONFIG --out NEW.yaml`. Never in a resume.

## Before and after

- **Log it:** read `docs/knowledge/GEOMETRY_LOG.md` before a new shape law (throats: `docs/knowledge/typologies/throat_constriction.md` too) and add
  an entry with choice, reason and checks; update it when the solve returns. Prefer knobs that each move one measurable property. See
  `docs/knowledge/typologies/lean_parameters.md`; size and shape wishes are score costs, never refusals (owner, 2026-12-16).

- **Before code:** find the parent type in `docs/knowledge/FAMILY_MAP.md`, read its card, source and settled negatives, and
  its laws in `docs/knowledge/FAMILY_LAWS.md`. A new shape law needs `hornlab-typology-research` first.
- **Same change as the code:** add the map row, the card entry (kind, module, knobs, ranges) and any joint law with its
  enforcing `file:line`. `tests/test_family_map.py` fails without the row.

## The implementation digest (read this first)

A saved recipe records `rows.schema` and `rows.implementation_sha256`; loading it re-hashes the family's
declared source files and refuses on mismatch (`hornlab_search/design/generators/cd_backbone_rows_family.py:78-86`).
The digest is a sha256 over those source files **and** the kind string, with CRLF normalised to LF
(`:47-61`):

```python
def implementation_digest():
    for path in _sources():                 # Path(__file__), kernel, base, grid, profiles, throat_hv
        data = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(data).to_bytes(8, "big")); digest.update(data)
    digest.update(f"{KIND};parent=grid.rows_grid_points".encode())
```

**Editing a digest-bound file changes recipe identity and can orphan saved recipes.** So:

- **New behaviour goes in a new module** (`<new>_family.py` + its `<new>_v1.py` kernel), with its own
  `is_family_spec` / `design_params` / `resolve_grid` / `KIND` / `SCHEMA` / `implementation_digest()`.
  Do not edit an existing family module or kernel to add a variant. Examples: `cd_backbone_rows_family.py`,
  `rim_beak_family.py`. Inspect each digest implementation: the rows backbone includes shared sources,
  while rim beak hashes its own module and kernel.
- **Knob defaults stay additive**; changing geometry for every existing hash is a different task.
- Widen a family's `_sources()` only deliberately — it is a recipe-breaking change; say so in the commit.

## New shape knobs: check both ends (owner, 2026-12-17)

Run `tools/horn_sections.py` (`check(inner)`) at zero, at both limits and on random samples of a new family. A signed knob must not be able to push a
wall centreline outward, and a free corner angle must not stretch the corners ahead of the top: `g_r_open` and `g_r_a_d` did both and cost two searches.
For a pinch, scale the height of the top and bottom rows by an even function of azimuth that fades out at the driver and the lip (`pin_tb` in
`docs/evidence/reference_speaker_2026-12-14/scripts/wrap_speakers.py`). Zero must reproduce the parent exactly.

## Register through the existing family registry (2026-11-29 owner decision)

Use `hornlab_search/design/generators/family_registry.py`. The former inline dispatch
tuples in `grid.py`, `mesh/build.py` and `design/generated.py` are historical, not edit targets.
Preserve historical membership and ordering in the four lists:
- `grid_families`: grid resolution, design parameters, validation and envelope.
- `mesh_build_families`: actual mesh-build route.
- `generated_space_families`: search-config validation.
- `generated_knobs_families`: saved recipe knob recovery.
Append to `_added()` only if the family implements all four routes; otherwise coordinate
the applicable site-specific membership with the integrator. Registration is not proof
of compatibility. `bo_surface_families()` is a separate opt-in for tested closed-surface
providers; do not add a family merely because CMA or meshing works. Native and legacy
rolled BO paths retain their existing identities.

Do not edit digest-bearing `grid.py` to register a family. For intentional changes to
`grid.py`, `profiles.py` or `throat_hv.py`, follow the owner-approved
`tools/geometry/rows_bb_replay_parity.py` procedure and coordinate with the integrator.
Never hand-edit `rows_bb_v1_replay_allowlist.json`. Preserve file line endings and
existing implementation digests.

## Size policy (mandatory)

Read AGENTS.md and docs/knowledge/SIZE_POLICY.md. Generators must not refuse or clamp a
physically valid horn at the PRODUCT box. Use the shared resolved candidate limits only
where needed for compute safety; approximate negatives defer to the actual mesh when
uncertain. New families need a within-box and a valid oversized regression through
dispatch, final mesh admission and scored evaluation (mock solver allowed in CI).
Test a genuine geometry failure and a candidate-ceiling failure separately. Never
change a digest-bound historical recipe to retrofit this rule; version the repair.

## Tests: parity, then digest guard

- **Parity**: when a family defines a neutral mode, require bit-for-bit parent geometry and
  byte-identical verify mesh (see `tests/test_cd_backbone_geometry.py` and
  `tests/test_rim_beak_geometry.py`). Otherwise test the declared protected geometry and
  exact recipe replay; do not invent a neutral mode.
- **Capability-specific evidence**: independently test grid, mesh, config/knob round-trip,
  and, only if claimed, BO surface/pool and study evaluation/intake/refit/restart identity.
  Use `tests/test_family_registry_and_directional_throat.py` and the appropriate family tests.
  Unsupported, refused geometry and untested routes are distinct. Required tests must not
  depend on gitignored runs; historical replay is additional evidence.
- **Digest-unchanged guard**: adding a new kind must not move an existing kind's digest. Pin the old value
  and assert it, as `tests/test_cd_backbone_geometry.py:125-126` does with
  `SAVED_ROLLED_DIGEST_PREFIX`; a digest pin with files/environment lives in
  `tests/test_klangfilm_hv_digest_pin.py:64`.
- **Recipe refusals**: tampering with `schema` or `implementation_sha256` must raise
  (`tests/test_cd_backbone_geometry.py:183-185`, `tests/test_rim_beak_geometry.py:83-85`).

## Run (CPU)

```powershell
.venv\Scripts\python.exe -m pytest tests\test_design_generators_grid.py tests\test_mesh_build_grid.py `
    tests\test_param_catalog.py tests\test_cd_backbone_geometry.py tests\test_rim_beak_geometry.py -q
```

Then prove it meshes with `hornlab-shape-check`, and read the family's laws in
`docs/knowledge/FAMILY_LAWS.md` before choosing bounds.

Before requesting BO for a config, run the opt-in geometry preflight (one config at a time):

```powershell
.venv\Scripts\python.exe tools/bo_compare/preflight_geometry.py --config <config.yaml> --pool-size 2
```

Use `--pool-size 0` for seed-only checks. Unsupported static routes exit nonzero before seed/pool generation;
ambiguous resolver errors are reported as probe failures, not proof of unsupported capability. A passed cheap
check does not certify a mesh, acoustic response, training cohort or study lifecycle. Do not launch BO on that
basis alone.
