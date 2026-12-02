"""Adapter: directional-throat overlay v2 on a directional-sculpt-v2 parent, kind ``directional_throat_v3``.

LABELED HYPOTHESIS (RX lane; owner decisions 2026-11-29: "registry + replay allow-list" and D-1 "study-only V
arms"). Program: docs/plan/DIRECTIONAL_SCULPT_PROGRAM_PLAN_2026-11-29.md (WP4 / tickets T3+T4).

Recipe (grid block)::

    span: quarter
    wall_thickness_mm: 3.0
    rows:
      type: directional_throat_v3
      parent_spec: {...}          # a RESOLVED directional-sculpt-v2 spec (e.g. E6_replay resolved_spec)
      terms: {...}                # overlay template: _directional_throat_v3.KINDS, null = term off
      parent_id: E6_replay        # label only
      variant_id: STUDY_x         # the bank variant id; required for a study-only (D-1) arm
      note: "study-only (D-1) ..." # required for a study-only arm
      schema / implementation_sha256   # written by design_params

Knobs (``g_dt3_*``) override ONE scalar of an ENABLED term each (a knob for a disabled term is refused, so no
dormant dimension reaches the optimizer):

  g_dt3_h_radius_mm    h_waist.radius_mm            g_dt3_v_lift_mm      v_channel.lift_mm
  g_dt3_h_waist_z_mm   h_waist.knots_mm[1] (span)    g_dt3_v_radius_mm    v_waist.radius_mm
  g_dt3_h_curv_per_mm  h_waist.curvature_per_mm     g_dt3_v_width_deg    v_waist.angular_width_deg
  g_dt3_h_width_deg    h_waist.angular_width_deg    g_dt3_diag_amp_mm    diagonal.amp_mm
  g_dt3_soften_amp     h_soften.amp                 g_dt3_ext_amp_mm     h_extension.amp_mm
  g_dt3_four_amp_mm    fourfold.amp_mm              g_dt3_four_rot_deg   fourfold.rot_deg

``g_dt3_soften_amp`` and ``h_soften.follow_waist`` are the owner's 2026-11-29 request ("open up the parameters here
and let the optimizer actually explore"): the soften amplitude becomes searchable and its windows can follow the
h_waist waist z instead of the v1 absolute z (off by default, so v1 bytes are untouched).

Geometry = v2 parent kernel ``build_rows(parent_spec, r0)`` -> ``grid._build_rows_grid`` -> overlay
(``_directional_throat_v3.apply``) -> constant 3 mm shell. Source disk, return and (unless a term makes it movable)
the 45 deg row are asserted unchanged. The brief's driver must match the parent's r0 and entry angle.

Digest: this file + the v2 overlay kernel + the sculpt-v2 parent kernel. It deliberately does NOT hash grid.py (the
rows_bb_v1 lesson); the grid helpers it calls are pinned by the parent-reproduction tests.
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import numpy as np

from . import _directional_sculpt_v2 as K2
from . import _directional_throat_v3 as kernel
from .registry import GeneratorError

KIND = "directional_throat_v3"
SCHEMA = "directional-throat-family-v3"
KNOBS = {
    "g_dt3_h_radius_mm": ("h_waist", "radius_mm"),
    "g_dt3_h_waist_z_mm": ("h_waist", "waist_z_mm"),
    "g_dt3_h_curv_per_mm": ("h_waist", "curvature_per_mm"),
    "g_dt3_h_width_deg": ("h_waist", "angular_width_deg"),
    "g_dt3_v_lift_mm": ("v_channel", "lift_mm"),
    "g_dt3_v_radius_mm": ("v_waist", "radius_mm"),
    "g_dt3_v_width_deg": ("v_waist", "angular_width_deg"),
    "g_dt3_diag_amp_mm": ("diagonal", "amp_mm"),
    "g_dt3_ext_amp_mm": ("h_extension", "amp_mm"),
    "g_dt3_four_amp_mm": ("fourfold", "amp_mm"),
    "g_dt3_four_rot_deg": ("fourfold", "rot_deg"),
    "g_dt3_soften_amp": ("h_soften", "amp"),
    "g_dt3_crest_radius_mm": ("crest", "radius_mm"),
    "g_dt3_crest_width_deg": ("crest", "width_deg"),
}
_ROW_META = {"type", "parent_spec", "terms", "parent_id", "variant_id", "note", "schema", "implementation_sha256"}
LABEL = ("LABELED HYPOTHESIS: directional-throat-v3 rounded-crest overlay (v1 terms + angular width / V waist / fourfold / extent "
         "/ area match) on directional-sculpt-v2 parent {parent}; not a published construction")


def is_family_spec(spec):
    return (isinstance(spec, dict) and isinstance(spec.get("rows"), dict)
            and spec["rows"].get("type") == KIND)


def implementation_digest():
    digest = hashlib.sha256()
    for path in (Path(__file__), Path(kernel.__file__), Path(K2.__file__)):
        data = path.read_bytes().replace(b"\r\n", b"\n")
        digest.update(len(data).to_bytes(8, "big"))
        digest.update(data)
    digest.update(f"{KIND};parent=directional-sculpt-v2.build_rows".encode())
    return digest.hexdigest()


def _rows(spec):
    if not is_family_spec(spec):
        raise GeneratorError("not a directional_throat_v3 specification")
    if spec.get("span", "quarter") != "quarter":
        raise GeneratorError("directional_throat_v3 requires quarter symmetry (row 0 = H, last = V)")
    rows = spec["rows"]
    if set(rows) - _ROW_META:
        raise GeneratorError(f"unknown directional_throat_v3 rows keys {sorted(set(rows) - _ROW_META)}")
    if not isinstance(rows.get("parent_spec"), dict) or not isinstance(rows.get("terms"), dict):
        raise GeneratorError("directional_throat_v3 needs rows.parent_spec and rows.terms mappings")
    try:
        kernel.validate_terms(rows["terms"])
    except ValueError as exc:
        raise GeneratorError(f"directional_throat_v3 terms: {exc}") from exc
    return rows


def terms_for(spec, knobs) -> dict:
    """Template terms with the knob values written in. Refuses knobs of disabled terms and unknown knobs."""
    rows = _rows(spec)
    terms = {k: copy.deepcopy(rows["terms"].get(k)) for k in kernel.KINDS}
    knobs = knobs or {}
    unknown = set(knobs) - set(KNOBS)
    if unknown:
        raise GeneratorError(f"unknown directional_throat_v3 knobs {sorted(unknown)}")
    for name, value in knobs.items():
        term, key = KNOBS[name]
        if terms.get(term) is None:
            raise GeneratorError(f"{name}: term {term!r} is disabled in rows.terms (dormant knob)")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not np.isfinite(value):
            raise GeneratorError(f"{name}: must be a finite number")
        if key == "waist_z_mm":
            k = terms[term]["knots_mm"]
            span = k[2] - k[1]
            terms[term]["knots_mm"] = [k[0], float(value), float(value) + span]
        else:
            terms[term][key] = float(value)
    try:
        kernel.validate_terms(terms)
        kernel.check_study_only(str(rows.get("variant_id") or ""), terms, str(rows.get("note") or ""))
    except ValueError as exc:
        raise GeneratorError(str(exc)) from exc
    return terms


def _check_recipe(block):
    rows = _rows(block)
    if rows.get("schema") != SCHEMA or rows.get("implementation_sha256") != implementation_digest():
        raise GeneratorError("directional_throat_v3 schema or implementation differs from saved recipe")
    if "knobs" not in block:
        raise GeneratorError("directional_throat_v3 knobs are required")


def design_params(spec, knobs, brief):
    rows = _rows(spec)
    block = {k: copy.deepcopy(v) for k, v in spec.items() if k not in ("rows", "knobs")}
    block.setdefault("span", "quarter")
    block["wall_thickness_mm"] = float(spec.get("wall_thickness_mm", rows["parent_spec"].get("wall_thickness_mm", 3.0)))
    block["rows"] = {"type": KIND, "parent_spec": copy.deepcopy(rows["parent_spec"]),
                     "terms": copy.deepcopy(rows["terms"]), "parent_id": str(rows.get("parent_id", "")),
                     "variant_id": str(rows.get("variant_id", "")), "note": str(rows.get("note", "")),
                     "schema": SCHEMA, "implementation_sha256": implementation_digest()}
    block["knobs"] = {k: float(v) for k, v in sorted((knobs or {}).items())}
    resolve_grid(block, brief)                       # full geometry validation
    return {"grid": block}


def build(block, brief):
    """(inner, outer, meta) for a recipe block; no recipe-digest check (used by design_params and tests)."""
    from . import grid, cd_backbone_family, cd_backbone_rows_family
    rows = _rows(block)
    spec = copy.deepcopy(rows["parent_spec"])
    r0 = float(spec["r0"])
    a0 = float((spec.get("entry") or {}).get("angle_deg", 2.0)) or 2.0
    drv = (brief or {}).get("driver") or {}
    if drv and (abs(float(drv.get("exit_radius_mm", r0)) - r0) > 1e-9 or abs(float(drv.get("exit_angle_deg", a0)) - a0) > 1e-9):
        raise GeneratorError(f"brief driver ({drv.get('exit_radius_mm')} mm, {drv.get('exit_angle_deg')} deg) "
                             f"differs from the parent's r0 {r0} mm / entry {a0} deg")
    terms = terms_for(block, block.get("knobs"))
    try:
        prow, psi, info, n_s = K2.build_rows(spec, r0)
    except (ValueError, ArithmeticError) as exc:
        raise GeneratorError(f"directional-sculpt-v2 parent: {exc}") from exc
    wall = float(block.get("wall_thickness_mm", 3.0))
    base_meta = {"family": "grid", "rows_type": K2.SCHEMA, "source_auto_angle_deg": a0, "wall_thickness_mm": wall}
    inner0, meta = grid._build_rows_grid(prow, psi, n_s, base_meta, resample=False)
    try:
        inner, forward, *_rest = kernel.apply(inner0, info, psi, int(spec["n_core"]), terms)
        modify = _rest[-1]
        outer = grid.grid_outer_points(inner, wall, check=False)
        gap = grid.check_self_approach(inner, outer, wall)
        vocabulary = kernel.describe(forward, [row["dense_forward"] for row in info], psi, r0, terms, modify)
    except (ValueError, ArithmeticError) as exc:
        raise GeneratorError(f"directional-throat overlay: {exc}") from exc
    join = int(spec["n_core"])
    if not np.array_equal(inner[:, 0], inner0[:, 0]) or not np.array_equal(inner[:, join:], inner0[:, join:]):
        raise GeneratorError("directional_throat_v3 changed the frozen source disk or return")
    if kernel.diagonal_row_is_frozen(terms) and not np.array_equal(inner[len(psi) // 2], inner0[len(psi) // 2]):
        raise GeneratorError("directional_throat_v3 changed the 45 deg row without a term that may move it")
    for name, sheet in (("inner", inner), ("outer", outer)):
        if not np.isfinite(sheet).all():
            raise GeneratorError(f"nonfinite {name} surface")
    extents = cd_backbone_family._extents(inner, outer)
    violations = cd_backbone_rows_family._envelope(extents, brief, "report")
    meta.update(construction_label=f"{SCHEMA}({rows.get('parent_id') or K2.SCHEMA})", schema=SCHEMA,
                implementation_sha256=implementation_digest(), parent_construction=K2.SCHEMA,
                directional_throat={k: terms[k] for k in kernel.KINDS}, variant_sha256=kernel.variant_sha(terms),
                variant_id=str(rows.get("variant_id", "")), study_only=bool(
                    str(rows.get("variant_id", "")).startswith(kernel.STUDY_PREFIX)),
                vocabulary=vocabulary, neck=kernel.neck_descriptors(forward, r0),
                min_self_approach_mm=float(gap),
                throat_radius_mm=float(np.hypot(inner[0, 0, 0], inner[0, 0, 1])),
                mouth_w_mm=extents[0], mouth_h_mm=extents[1], x_span_mm=extents[2],
                L_mm=float(np.max(inner[..., 2])), x_min_mm=float(np.min(inner[..., 2])),
                x_max_mm=float(np.max(inner[..., 2])), envelope_violations=violations, envelope_ok=not violations)
    meta["notes"] = [*meta.get("notes", []), LABEL.format(parent=rows.get("parent_id") or "?")]
    if rows.get("note"):
        meta["notes"].append(str(rows["note"]))
    return inner, outer, meta


def resolve_grid(block, brief):
    _check_recipe(block)
    inner, outer, meta = build(block, brief)
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def validate_grid_params(block):
    _check_recipe(block)
    terms_for(block, block["knobs"])


def validate_search_config(spec, seed, bounds, brief):
    terms_for(spec, {k: v for k, v in (seed or {}).items() if k in KNOBS})
    for key in KNOBS:
        b = bounds.get(key)
        if b is None:
            continue
        if key not in (seed or {}):
            raise GeneratorError(f"{key}: bounded knob missing from the seed")
        if not b.lo <= float(seed[key]) <= b.hi:
            raise GeneratorError(f"{key}: seed outside its declared bounds")
        if b.log:
            raise GeneratorError("directional_throat_v3 knobs use explicit linear bounds")
        if not b.search and not (b.lo == b.hi == float(seed[key])):
            raise GeneratorError(f"{key}: fixed bound must equal its seed")
    other = {k for k in (seed or {}) if k.startswith("g_") and k not in KNOBS}
    if other:
        raise GeneratorError(f"directional_throat_v3 accepts only g_dt3_* knobs, got {sorted(other)}")
    # the seed itself must build (guards: outward V, positive radius, frozen source/return/45 deg)
    build({**spec, "knobs": {k: float(v) for k, v in seed.items() if k in KNOBS}}, brief)
