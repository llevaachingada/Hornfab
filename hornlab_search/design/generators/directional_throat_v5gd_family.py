"""V5gd = V5g with the V5d kernel (shape guards are diagnostics, senior direction 2026-12-01); otherwise identical.

Separate identity from V5g. Physical/sheet guards (positivity, finiteness, self-approach, frozen source/return,
owner D-1 reverse V-flare) unchanged. Original V5g docstring follows.

V5 true-waist directional throat on ANY quarter rows-grid parent (generic adapter, 2026-11-30).

The V5 kernel (``_directional_throat_v5.TrueWaist``) needs only each parent meridian's forward
``(z, r)`` samples, the H meridian at phi = 0 and a source end. This adapter obtains them from any
native rows-grid generator (``grid.rows_grid_points``: osse_rollback, lecleach*, salmon, ...), so the
SAME true-waist construction can be tested on FAV-001 (Crowe-X OSSE rollback), native-rollback BLD
landscape parents and RX variants without transplanting E6-specific code.

- rows: ``{type: directional_throat_v5g, parent_grid: <rows-grid spec>, parent_knobs: {...},
  parent_id: str, source_end_mm: float}`` (+ schema / implementation digest stamped on resolve).
- knobs: either EXACTLY the V5 key set (deformation) or EMPTY (the matched parent CONTROL through the
  identical sheet/outer/guard route - the per-parent baseline).
- Only the forward (z increasing) part of each meridian below the shortest forward end is modified;
  rollback/return stations, the source station and the outer-shell rule (``grid_outer_points``, the
  mesh route's own default) are unchanged. Reverse V-flare (owner D-1) and self-approach guards kept.
- Separate identity from V5 (E6 parent builder) and from V4; never pooled.
"""
from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import numpy as np

from . import _directional_throat_v5d as K
from .registry import GeneratorError

KIND = "directional_throat_v5gd"
SCHEMA = "directional-throat-family-v5gd"
KNOBS = K.KEYS
_ROW_KEYS = {"type", "parent_grid", "parent_knobs", "parent_id", "source_end_mm", "schema",
             "implementation_sha256"}


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    from . import grid as G
    h = hashlib.sha256(SCHEMA.encode())
    for m in (__file__, K.__file__, G.__file__):
        b = Path(m).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def _rows(spec):
    if not is_family_spec(spec) or spec.get("span", "quarter") != "quarter":
        raise GeneratorError("V5g requires a quarter-symmetric recipe")
    r = spec["rows"]
    if set(r) - _ROW_KEYS or not isinstance(r.get("parent_grid"), dict):
        raise GeneratorError("invalid V5g row recipe")
    return r


def _parent(block, brief):
    from . import grid
    r = _rows(block)
    pspec = copy.deepcopy(r["parent_grid"])
    inner, meta = grid.rows_grid_points(pspec, copy.deepcopy(r.get("parent_knobs") or {}), brief)
    inner = np.array(inner, dtype=float, copy=True)
    if inner.ndim != 3 or inner.shape[-1] != 3:
        raise GeneratorError("V5g parent did not resolve to a point grid")
    if not (np.allclose(inner[0, :, 1], 0.0, atol=1e-8) and np.allclose(inner[-1, :, 0], 0.0, atol=1e-8)):
        raise GeneratorError("V5g parent is not a quarter grid with row 0 on the H plane")
    return inner, dict(meta or {})


def _meridians(inner):
    phi = np.empty(inner.shape[0])
    info, fwd_n = [], []
    for i in range(inner.shape[0]):
        x, y, z = inner[i, :, 0], inner[i, :, 1], inner[i, :, 2]
        r = np.hypot(x, y)
        j = int(np.argmax(r))
        phi[i] = float(np.arctan2(y[j], x[j]))
        inc = np.concatenate([[True], np.diff(z) > 1e-9])
        n = int(np.argmin(inc)) if not inc.all() else z.size
        fwd_n.append(n)
        info.append({"dense_forward": (z[:n].copy(), r[:n].copy())})
    phi[0] = 0.0
    phi[-1] = np.pi / 2
    if np.any(np.diff(phi) <= 0):
        raise GeneratorError("V5g parent meridian angles are not increasing")
    return phi, info, fwd_n


def build(block, brief):
    from . import cd_backbone_family, cd_backbone_rows_family, grid
    r = _rows(block)
    knobs = block.get("knobs") or {}
    inner0, pmeta = _parent(block, brief)
    wall = float(block.get("wall_thickness_mm", 3.0))
    inner = inner0.copy()
    descriptors = {"deformation": "none (parent control)"}
    if knobs:
        phi, info, fwd_n = _meridians(inner0)
        src = float(r.get("source_end_mm", float(inner0[0, 1, 2])))
        try:
            m = K.TrueWaist(phi, info, knobs, src)
            for i, p in enumerate(phi):
                n = fwd_n[i]
                row = inner[i, :n]
                rr = np.hypot(row[:, 0], row[:, 1])
                act = (row[:, 2] >= src) & (row[:, 2] <= m.core_end)
                nr = rr.copy()
                nr[act] = m.modify(row[act, 2], rr[act], p)
                if not np.isfinite(nr).all() or np.min(nr) <= 0:
                    raise ValueError("nonpositive forward radius")
                if p >= np.pi / 4 and np.min(np.diff(nr)) < np.min(np.minimum(np.diff(rr), 0.0)) - 1e-8:
                    raise ValueError("reverse V-side flare")
                scale = np.where(rr > 0, nr / np.where(rr > 0, rr, 1.0), 1.0)
                row[:, :2] *= scale[:, None]
            if not np.array_equal(inner[:, 0], inner0[:, 0]):
                raise ValueError("frozen source station changed")
            for i, n in enumerate(fwd_n):
                if not np.array_equal(inner[i, n:], inner0[i, n:]):
                    raise ValueError("frozen rollback/return changed")
            descriptors = m.descriptors()
        except (ValueError, ArithmeticError) as exc:
            raise GeneratorError(str(exc)) from exc
    try:
        outer = grid.grid_outer_points(inner, wall)
        gap = grid.check_self_approach(inner, outer, wall)
    except (ValueError, ArithmeticError) as exc:
        raise GeneratorError(str(exc)) from exc
    if not (np.isfinite(inner).all() and np.isfinite(outer).all()):
        raise GeneratorError("nonfinite sheet")
    ext = cd_backbone_family._extents(inner, outer)
    violations = cd_backbone_rows_family._envelope(ext, brief, "report")
    meta = dict(pmeta)
    meta.update(family="grid", rows_type=SCHEMA, schema=SCHEMA, construction_label=SCHEMA,
                implementation_sha256=implementation_digest(), parent_rows_type=pmeta.get("rows_type"),
                parent_id=r.get("parent_id"), wall_thickness_mm=wall, mouth_w_mm=ext[0], mouth_h_mm=ext[1],
                x_span_mm=ext[2], envelope_violations=violations, envelope_ok=not violations,
                min_self_approach_mm=float(gap), true_waist=descriptors,
                notes=["Original true-waist hypothesis (V5g) on a generic rows-grid parent."])
    return inner, outer, meta


def validate_grid_params(block):
    r = _rows(block)
    if r.get("schema") != SCHEMA or r.get("implementation_sha256") != implementation_digest():
        raise GeneratorError("V5g saved recipe implementation/schema mismatch")
    k = block.get("knobs")
    if not isinstance(k, dict) or (k and set(k) != set(KNOBS)) or any(
            isinstance(v, bool) or not isinstance(v, (float, int)) or not np.isfinite(v) for v in k.values()):
        raise GeneratorError("V5g requires the exact V5 knob set (or none for the parent control)")


def resolve_grid(block, brief):
    validate_grid_params(block)
    a, b, m = build(block, brief)
    return {"inner_points": a, "outer_points": b, "meta": m}


def design_params(spec, knobs, brief):
    r = _rows(spec)
    block = {k: copy.deepcopy(v) for k, v in spec.items() if k not in ("rows", "knobs")}
    block["rows"] = {**copy.deepcopy(r), "schema": SCHEMA, "implementation_sha256": implementation_digest()}
    block["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}
    resolve_grid(block, brief)
    return {"grid": block}


def validate_search_config(spec, seed, bounds, brief):
    if seed and (set(seed) != set(KNOBS) or set(bounds) != set(KNOBS)):
        raise GeneratorError("V5g seed/bounds require the exact V5 knob set")
    for k, b in bounds.items():
        if not b.lo <= float(seed[k]) <= b.hi or (not b.search and not b.lo == b.hi == float(seed[k])):
            raise GeneratorError(f"invalid V5g seed or fixed bound: {k}")
    build({**spec, "knobs": seed}, brief)
