# R4 half-span record route: CPU preparation (2026-12-14)

**Status: CPU ROUTE IMPLEMENTED — no GPU dispatch, no promotion.** This note records what already
exists, the exact gap, and the bounded representation to implement next. It does not change a
frozen contract or a stored quarter record.

> **UPDATE 2026-12-14 23:55 ET — the route is implemented.** `record_body.py` now accepts optional
> `rows["row_span"]`: absent/`"quarter"` is byte-identical to the historical path (same
> `points_digest` input, same `spec_from_record` output, same meta); `"half"` is an explicit,
> digest-gated x >= 0, phi -90..+90 record with both endpoint rows on x = 0, the grid outer shell
> `grid_outer_points(..., half=True)`, and `quarter: False`/`row_span: "half"`/`symmetry_plane:
> "yz"`/`quadrants: "14"` metadata. The digest includes the span, so quarter and half with the same
> numbers do not collide. `tools/analysis/classify_recipes.py` classifies the half digest too.
> Focused tests: `tests/test_design_record_body_half.py` + the record vt/beak/geometry/classifier
> tests, **43 passed, exit 0**. The neutral D = 0 oracle and the acoustic parity solve are still
> **not** done; no point arrays from Claude were used and no GPU was touched.

## 1. What already exists (inspected, do not duplicate)

- `hornlab_search/design/generators/grid.py`: `span: quarter | half | half_xz | full`. `span: half`
  is `phi` from **-90 to +90 deg inclusive**, `x >= 0`, mirror plane **yz**, quadrants `"14"`,
  twice the quarter DOFs. The phi origin is the horizontal (+x) axis in every span. The half is
  the existing representation for a left-right symmetric, top/bottom independent surface; the
  `grid_outer_points(inner, t, half=True)` shell keeps both endpoint rows on `x = 0`.
- `hornlab_search/design/generators/rolled_family_rect_v2.py`: already documents the half-symmetry
  model for its rect construction; it is a compatible consumer of the same `span` convention.
- `mesh/grid_build.py`: accepts the quarter or the half; the quadrants/symmetry flag derive from
  one source (`mesh/sizing.py`). The silent-killer guard (quadrants vs symmetry) is already
  tested.
- Quarter records: the default `span: quarter` path and every stored identity are unchanged.

## 2. The gap

`hornlab_search/design/generators/record_body.py` (`canonical_record_v2`) is quarter-only:

- `resolve_grid` hard-codes `meta["quarter"] = True` and `meta["row_span"] = "quarter"`;
- it calls `grid.grid_outer_points(inner, t)` with the default `half=False`;
- `spec_from_record` writes `n_phi, n_s` and points but no span key;
- `points_digest` covers the points array and shape, not a declared span.

A top/bottom-asymmetric explicit record (the E1 lower rollback at D = 80) therefore cannot be
represented on the record route even though the generic grid route supports it.

## 3. Bounded representation (to implement, quarter bytes preserved)

Add an **optional** `rows["row_span"]` to `canonical_record_v2`:

- absent or `"quarter"` -> the existing path byte-for-byte; the meta and digest are unchanged;
- `"half"` -> explicit half record:
  - `points` shape `(n_phi_half, n_s + 1, 3)` with `n_phi_half >= 2 * n_phi_quarter - 1`; the
    first and last rows lie on `x = 0`; `phi = -90 ... +90` inclusive; no other span values;
  - `points_digest` includes `row_span` and the shape, so a quarter and a half with the same
    numbers cannot collide; the host digest stays the point digest for the quarter control;
  - outer shell `grid.grid_outer_points(inner, t, half=True)` (the existing shell);
  - meta `quarter: False`, `row_span: "half"`, `symmetry_plane: "yz"`, `quadrants: "14"`, and the
    half-model source tag (the throat row on `x = 0`);
  - `record_body.spec_from_record(..., row_span="half")` writes the new key; the default keeps
    every old byte.
- The record is still **digest-gated**: a half record that does not verify its points/span is
  refused; no silent fallback to the quarter route.
- The mesh builder already consumes `row_span`/`quarter`; no new mesher, no new shell writer.

## 4. Validation ladder (CPU now, GPU only after the R1 verdict)

1. **Unit**: a quarter record with no `row_span` produces byte-identical inner/outer/meta to the
   current route; a half record with a mismatched digest is refused; a half record whose endpoint
   rows are off `x = 0` is refused; the half outer shell keeps both endpoint rows on `x = 0`.
2. **Neutral D = 0 oracle**: take a parent quarter record, mirror its rows into a half record
   (`phi -90..+90`, x >= 0), build the half; check geometry, orientation, symmetry, topology,
   driver exit, physical identity and quarter-parent parity. The half and quarter must describe
   the same surface where they overlap; the half's extra phi < 0 rows are the mirror of the
   quarter's positive rows.
3. **Acoustic parity (priced, not dispatched)**: one half-model solve of the neutral D = 0 record
   against the parent quarter solve, matched grid/EPW/frame/source; target H/V widths to 0.1 deg
   and Re z to 0.005 at the shared frequencies. Price from the measured 25.4 mm/36 mm solve
   receipts; do not dispatch until R1's shadowing verdict and the D = 0 mesh parity are recorded.
4. **E1**: only after (2) and the D = 0 acoustic parity. The E1 lower rollback at D = 80 is a
   separate half record against the neutral same-pose control; the inner wall, minimum wall,
   self-intersection, continuity, printability, solid clearance and moving-cone sweep are checked
   with the existing placement/feasibility code. No broad asymmetric optimizer.

## 5. Decision

D-ENG-13 records that CPU route preparation is authorized **now**, independently of R1
shadowing; GPU parity/E1 solves remain gated by the neutral oracle and R1. The quarter route,
every quarter record identity and the historical bytes stay untouched.
