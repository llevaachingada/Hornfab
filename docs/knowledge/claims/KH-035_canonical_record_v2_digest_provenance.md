---
id: KH-035
short_title: canonical_record_v2 re-checks a contract-v2 record digest byte-for-byte and solves the record as-is
status: supported_with_scope
kind: implementation_behavior
statement: >
  `canonical_record_v2` (`record_body.py`) resolves a contract-v2 `SurfaceRecord` as data, not as a
  construction: `points_digest()` is byte-identical to `geometry.record.SurfaceRecord.digest()` for the
  same array (record_body.py:27-32 vs record.py:64-71: same `"{sampler_version}|{shape}"` header and the
  same little-endian float64 C-order payload), the recorded digest is re-checked before the surface is
  used (:185-188), record-edit knobs are admitted only if they pass structure checks RELATIVE TO THE
  HOST and keep a lip clearance floor (:106-136), and nothing is re-derived from a shape law.
scope:
  families: [canonical_record_v2]
  body: "the inline `rows.points` array of the saved recipe (n_phi, n_s, 3)"
  sources: [record_provenance_gate]
  mounting: [free_standing]
  band_hz: []
  units: "mm (points, wall thickness, sup-order), fraction (beak start)"
  conditions:
    - "outer shell is either `grid.grid_outer_points` (default, the WP 4.2 route) or `lame_shell.offset_quarter_surface` ('normal'), never re-derived from knobs (:35-38, :197-206)"
    - "explicit record bodies are freestanding only in this pass (:195-196)"
    - "record edits are optional; with no knobs the host record is solved unchanged (:144-146)"
does_not_apply_when:
  families: [rolled_family_rect_v1, klangfilm_lame_hv_core, fav008_roll_v1]
  contexts:
    - "any acoustic claim: this adapter carries none by design"
    - "treating digest equality as a tolerance-based physical match (it is a byte identity of one array)"
    - "describing canonical_record_v2 as a horn construction or a published law"
    - "claiming an edit improved the horn because its J changed"
evidence:
  - relation: supports
    ref: hornlab_search/design/generators/record_body.py
    locator: ":1-9 docstring 'solve a contract-v2 record as-is ... Nothing is re-derived from knobs'; :18-19 KIND / SAMPLER_VERSION; :27-32 points_digest; :41-55 spec_from_record; :106-136 apply_knobs; :185-188 digest re-check; :195-196 freestanding only"
    note: "the adapter's purpose is provenance, and its digest claim is testable line by line against geometry.record"
  - relation: supports
    ref: hornlab_search/geometry/record.py
    locator: ":26 SAMPLER_VERSION = 'record-v2.0'; :64-71 SurfaceRecord.digest"
    note: "the contract side of the equality"
  - relation: supports
    ref: docs/knowledge/research_routes.yaml
    locator: "family_coverage: family canonical_record_v2, status anchored, reason 'Not a construction law: it solves a contract-v2 record as-is and re-checks the record digest ... No acoustic research route applies by design.'"
    note: "the knowledge layer already routes this as a provenance affordance, not as acoustics"
review: {by: parent, on: 2026-12-01, level: not_independently_checked}
code_anchors:
  - {path: hornlab_search/design/generators/record_body.py, symbol: "KIND / SAMPLER_VERSION / points_digest / spec_from_record / apply_knobs / resolve_grid"}
  - {path: hornlab_search/geometry/record.py, symbol: "SurfaceRecord.digest / sample_record"}
  - {path: hornlab_search/geometry/edits.py, symbol: "vertical_timing / vertical_beak / validity / lip_clearance_mm"}
supersedes: []
---

# KH-035: `canonical_record_v2` is a provenance gate, not a law

The family exists so that an edited surface can be solved without losing its provenance. The saved
recipe carries the inner points inline plus their digest; resolving it re-checks that digest and
shells the surface. Every acoustic answer about such a design is an answer about **that record**,
which is why no research route applies.

## Digest equality (the checkable part)

`record_body.points_digest(inner, sampler_version)`:

```
h = sha256(); h.update(f"{sampler_version}|{inner.shape}".encode())
h.update(np.ascontiguousarray(inner, dtype="<f8").tobytes())
```

`geometry.record.SurfaceRecord.digest()` computes the same two updates over `self.inner` with
`self.sampler_version`. Same header string, same little-endian float64 C-order payload, same hex
digest. `resolve_grid` refuses a recipe whose `rows.implementation_sha256` differs from the
recomputed digest (`:185-188`), so a single changed point invalidates the recipe rather than silently
re-shaping the horn.

**That is a byte identity, not a physical identity.** Two records within a manufacturing tolerance
have different digests; `SurfaceRecord.max_deviation_mm` (record.py:73-76) is the tolerance-side
comparison, and it is not what this adapter enforces.

## Record edits are relative to the host

`apply_knobs` builds a host record, applies vertical timing and/or the V-lip beak through
`geometry.edits`, then compares `validity(host)` with `validity(edited)`: an edit is refused only for
structure the host itself passes (`record_body.py:127-130`), and it is refused if the lip comes
within `min(2.0 mm, host clearance)` of the body (`:131-135`). The host value of every knob is inside
its bounds by construction (`:152-168`), so the unedited horn is always reachable in a search.

## Why this is explicitly non-acoustic

- Nothing is derived from a wall law, an expansion law or a wavefront: the points *are* the surface.
- Two `outer_offset` modes exist only to replay a host's own shell (`grid` for the WP 4.2 route,
  `normal` for Klangfilm hosts), not to model shell acoustics (`:35-38`).
- No typology card and no source are attached, by design (`research_routes.yaml`, family_coverage).

## Forbidden inferences

- "the V-lip beak edit improved loading" — an edit is a geometry variant; measuring it is a separate
  solve with its own control.
- "same digest as the reference record" == "same horn as the reference" — digest is equality, not
  closeness.
- "canonical_record_v2 is a horn family" — it is a solve-input adapter over records.
