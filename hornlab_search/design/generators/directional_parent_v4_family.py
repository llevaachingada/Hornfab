"""Versioned parent family for the v4 downstream construction and the three diagonal policies (senior D-1/Q2, 2026-12-01).

Same canonical-route contract as ``directional_parent_family`` (KIND ``directional_parent_v1``): quarter-symmetric
``grid`` rows, frozen source/return, outer offset, self-approach guard, envelope report, no search knobs. Differences:

* kernel ``_directional_sculpt_v4`` (v2 + downstream V/area window), so a ``downstream`` block in ``parent_spec`` is
  honoured; without it the built points are identical to the v1 family (tested).
* ``diagonal_policy`` in ``parent_spec`` selects the reverse-flare guard:
    - ``d1_45``        - legacy D-1: any row with psi >= 45 deg must not contract on the forward wall;
    - ``v_protect_675``- the same guard only for psi >= 67.5 deg (controlled diagonal contraction allowed);
    - ``physical_only``- no psi-based guard; physical validity (positive radius, axial order, self-approach) is kept.
  The policy is part of the saved recipe and of the implementation digest, so a saved config can never be re-resolved
  under a different policy.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

from . import _directional_sculpt_v4 as parent
from .registry import GeneratorError

KIND = "directional_parent_v4"
SCHEMA = "directional-parent-family-v4"
KNOBS = ()
POLICIES = ("d1_45", "v_protect_675", "physical_only")
POLICY_PSI_MIN = {"d1_45": math.pi / 4.0, "v_protect_675": 3.0 * math.pi / 8.0, "physical_only": None}


class _Identity:
    def modify(self, z, r, phi):
        return np.asarray(r, dtype=float).copy()

    def descriptors(self):
        return {"deformation": "none"}


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    h = hashlib.sha256(SCHEMA.encode())
    for m in (__file__, parent.__file__):
        b = Path(m).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def _rows(spec):
    if not is_family_spec(spec) or spec.get("span", "quarter") != "quarter":
        raise GeneratorError("v4 parent requires quarter-symmetric recipe")
    r = spec["rows"]
    if set(r) - {"type", "parent_spec", "parent_id", "schema", "implementation_sha256"} or not isinstance(
            r.get("parent_spec"), dict):
        raise GeneratorError("invalid v4 parent row recipe")
    return r


def policy_of(spec):
    ps = _rows(spec)["parent_spec"]
    pol = ps.get("diagonal_policy", "d1_45")
    if pol not in POLICIES:
        raise GeneratorError(f"unknown diagonal_policy {pol!r}; expected one of {POLICIES}")
    return pol


@lru_cache(maxsize=4)
def _parent(json_spec):
    spec = json.loads(json_spec)
    rows, phi, info, n = parent.build_rows(spec, float(spec["r0"]))
    for z, r in rows:
        z.setflags(write=False)
        r.setflags(write=False)
    phi.setflags(write=False)
    for item in info:
        for a in item["dense_forward"]:
            a.setflags(write=False)
    return rows, phi, info, n


def continuous_model(block, brief):
    rows = _rows(block)
    spec = rows["parent_spec"]
    r0 = float(spec["r0"])
    entry = spec.get("entry") or {}
    a0 = float(entry["angle_deg"])
    drv = (brief or {}).get("driver") or {}
    if drv and (abs(float(drv.get("exit_radius_mm", r0)) - r0) > 1e-9
                or abs(float(drv.get("exit_angle_deg", a0)) - a0) > 1e-9):
        raise GeneratorError("driver/parent mismatch")
    if (spec.get("return") or {}).get("native"):
        raise GeneratorError("v4 parent requires explicit return join")
    try:
        prow, phi, info, n = _parent(json.dumps(spec, sort_keys=True, separators=(",", ":")))
    except ValueError as exc:
        raise GeneratorError(str(exc)) from exc
    if block.get("knobs"):
        raise GeneratorError("v4 parent takes no knobs")
    return _Identity(), prow, phi, info, n


def guard_error(psi, radii, policy):
    """Reverse-flare guard for one meridian: returns a message or None. Unit-tested per policy."""
    psi_min = POLICY_PSI_MIN[policy]
    if psi_min is None or psi < psi_min:
        return None
    if np.min(np.diff(np.asarray(radii, dtype=float))) < -1e-8:
        return f"reverse V-side flare (diagonal_policy={policy}, psi>={math.degrees(psi_min):.1f} deg)"
    return None


def build(block, brief):
    from . import grid, cd_backbone_family, cd_backbone_rows_family
    rows = _rows(block)
    spec = rows["parent_spec"]
    pol = policy_of(block)
    m, prow, phi, info, n = continuous_model(block, brief)
    wall = float(block.get("wall_thickness_mm", 3.0))
    a0 = float(spec["entry"]["angle_deg"])
    meta = {"family": "grid", "rows_type": SCHEMA, "source_auto_angle_deg": a0, "wall_thickness_mm": wall}
    inner0, meta = grid._build_rows_grid([(z.copy(), r.copy()) for z, r in prow], phi.copy(), n, meta, resample=False)
    inner = inner0.copy()
    join = int(spec["n_core"])
    try:
        for i, p in enumerate(phi):
            z, r = info[i]["dense_forward"]
            rr = m.modify(z, r, p)
            if not np.isfinite(rr).all() or np.min(rr) <= 0:
                raise ValueError("nonpositive forward radius")
            guard = guard_error(p, rr, pol)
            if guard:
                raise ValueError(guard)
            row = inner[i, :join + 1]
            r = np.hypot(row[:, 0], row[:, 1])
            nr = m.modify(row[:, 2], r, p)
            changed = nr != r
            row[changed, :2] *= (nr[changed] / r[changed])[:, None]
        if not np.array_equal(inner[:, 0], inner0[:, 0]) or not np.array_equal(inner[:, join:], inner0[:, join:]):
            raise ValueError("frozen source/return changed")
        outer = grid.grid_outer_points(inner, wall, check=False)
        gap = grid.check_self_approach(inner, outer, wall)
        if not np.isfinite(inner).all() or not np.isfinite(outer).all():
            raise ValueError("nonfinite sheet")
    except (ValueError, ArithmeticError) as exc:
        raise GeneratorError(str(exc)) from exc
    ext = cd_backbone_family._extents(inner, outer)
    violations = cd_backbone_rows_family._envelope(ext, brief, "report")
    desc = _downstream_descriptors(spec)
    meta.update(schema=SCHEMA, construction_label=SCHEMA, implementation_sha256=implementation_digest(),
                source_auto_angle_deg=a0, throat_radius_mm=float(spec["r0"]), mouth_w_mm=ext[0],
                mouth_h_mm=ext[1], x_span_mm=ext[2], L_mm=float(np.max(inner[..., 2])),
                x_min_mm=float(np.min(inner[..., 2])), x_max_mm=float(np.max(inner[..., 2])),
                envelope_violations=violations, envelope_ok=not violations,
                min_self_approach_mm=float(gap), diagonal_policy=pol,
                parent_control=m.descriptors(), downstream=desc,
                notes=["v4 downstream construction; diagonal policy recorded in the recipe."])
    return inner, outer, meta


def _downstream_descriptors(spec):
    d = spec.get("downstream")
    if not d:
        return {"active": False}
    return {"active": True, "v_amp_mm": float(d["v_amp_mm"]), "h_amp_mm": float(d["h_amp_mm"]),
            "z_centre_mm": float(d["z_centre_mm"]), "width_mm": float(d["width_mm"]),
            "pow": float(d.get("pow", 2.0)), "cv": float(d.get("cv", 0.0))}


def validate_grid_params(block):
    r = _rows(block)
    if r.get("schema") != SCHEMA or r.get("implementation_sha256") != implementation_digest():
        raise GeneratorError("v4 saved recipe implementation/schema mismatch")
    policy_of(block)
    k = block.get("knobs")
    if not isinstance(k, dict) or set(k) != set(KNOBS) or any(
            isinstance(v, bool) or not isinstance(v, (float, int)) or not np.isfinite(v) for v in k.values()):
        raise GeneratorError("v4 parent requires exact finite scalar knobs")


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
    if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS):
        raise GeneratorError("v4 parent seed/bounds require the exact knob set")
    build({**spec, "knobs": seed}, brief)
