"""``record_handles_lip_v1``: the twelve wall handles plus three that move the front edge (2026-12-26).

Same frozen host as ``record_handles_v1``. ``g_lh``, ``g_ld``, ``g_lv`` move the front edge of the H wall, the 45-degree
wall and the V wall along the horn axis, in mm, + = forward. The width of the wall is kept: each meridian is stretched
or shortened in z only,

    z' = z + L(phi) S(z / z_tip),    L = g_lh wH + g_ld wD + g_lv wV,

with S = 0 up to 5 % of the depth (driver ring and entry angle stay), S = 1 from the front edge on (the lip roll moves
as one piece) and zero slope at both ends. The wall handles then act on the moved wall, along its normals.
All fifteen at zero return the host arrays untouched. Not an acoustic model: a solve decides.

Plan and evidence: docs/evidence/spline_handles_2026-12-26/ (LEDGER L22 on).
"""
from copy import deepcopy
from hashlib import sha256
import math
from pathlib import Path

import numpy as np

from . import lame_shell, record_handles_family as wall
from .registry import GeneratorError

KIND = "record_handles_lip_v1"
SCHEMA = "record-handles-lip-v1"
LIP_KNOBS = ("g_lh", "g_ld", "g_lv")
KNOBS = wall.KNOBS + LIP_KNOBS
MAX_HANDLE_MM = 12.0
MAX_LIP_MM = 120.0
MIN_STRETCH, MAX_STRETCH = 0.35, 2.0
RAMP = (0.05, 0.30, 0.75, 1.0)          # rate of S: rises over the first pair, falls over the second (share of depth)


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    h = sha256(SCHEMA.encode())
    for path in (__file__, wall.__file__, lame_shell.__file__):
        b = Path(path).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def spec_from_points(points, **kw):
    """Generator block for a config; same arguments as ``record_handles_family.spec_from_points``."""
    spec = wall.spec_from_points(points, **kw)
    spec["rows"]["type"] = KIND
    return spec


def _ramp(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t), (b - a) * (t**3 - t**4 / 2) + np.clip(x - b, 0.0, None)


def shift_law(x):
    """(S, dS/dx) at share ``x`` of the depth to the front edge."""
    x = np.asarray(x, dtype=float)
    (r0, i0), (r1, i1) = _ramp(x, *RAMP[:2]), _ramp(x, *RAMP[2:])
    total = 1.0 - 0.5 * sum(RAMP[:2]) - (RAMP[3] - RAMP[2]) / 2
    return (i0 - i1) / total, (r0 - r1) / total


def move_front_edge(points, knobs):
    """The host with its front edge moved along the axis; widths, driver ring and lip roll unchanged."""
    p = np.asarray(points, dtype=float)
    mm = np.array([float(knobs[k]) for k in LIP_KNOBS])
    if not mm.any():
        return p
    tip = p[:, :, 2].argmax(axis=1)
    z0 = p[:, :1, 2]
    depth = p[np.arange(len(p)), tip, 2][:, None] - z0
    shift = (wall.azimuth(np.linspace(0.0, np.pi / 2, len(p))) @ mm)[:, None]
    x = np.where(np.arange(p.shape[1]) >= tip[:, None], 1.0, np.clip((p[:, :, 2] - z0) / depth, 0.0, 1.0))
    s, rate = shift_law(x)
    stretch = 1.0 + shift / depth * rate
    if stretch.min() < MIN_STRETCH or stretch.max() > MAX_STRETCH:
        raise ValueError(f"front edge moved too far: local stretch {stretch.min():.2f} to {stretch.max():.2f}")
    out = p.copy()
    out[:, :, 2] += shift * s
    return out


def deform(points, knobs, knots=wall.KNOTS):
    return wall.deform(move_front_edge(points, knobs), {k: knobs[k] for k in wall.KNOBS}, knots)


def _inputs(block):
    if not is_family_spec(block):
        raise GeneratorError(f"{KIND}: invalid recipe")
    rows, knobs = block["rows"], block.get("knobs") or {}
    if rows.get("schema") != SCHEMA or rows.get("implementation_sha256") != implementation_digest():
        raise GeneratorError(f"{KIND}: generator differs from saved recipe")
    limit = {**{k: MAX_HANDLE_MM for k in wall.KNOBS}, **{k: MAX_LIP_MM for k in LIP_KNOBS}}
    if set(knobs) != set(KNOBS) or not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                           and math.isfinite(v) and abs(v) <= limit[k] for k, v in knobs.items()):
        raise GeneratorError(f"{KIND}: needs exactly {list(KNOBS)}, wall within +-{MAX_HANDLE_MM:g} mm, "
                             f"front edge within +-{MAX_LIP_MM:g} mm")
    # every other field follows the rules of the wall-handle family
    twin = {**block, "knobs": {k: 0.0 for k in wall.KNOBS},
            "rows": {**rows, "type": wall.KIND, "schema": wall.SCHEMA,
                     "implementation_sha256": wall.implementation_digest()}}
    p, knots, _, _ = wall._inputs(twin)
    return p, knots, knobs, rows


def resolve_grid(block, brief):
    host, knots, knobs, rows = _inputs(block)
    if (brief or {}).get("mounting"):
        raise GeneratorError(f"{KIND}: freestanding only")
    t = float(block["wall_thickness_mm"])
    try:
        inner = deform(host, knobs, knots)
        if np.any(wall._turns(inner) > wall._turns(host)):
            raise ValueError("the wall turns back where the host does not")
        outer, clearance = wall._shell(inner, t, rows["outer_offset"])
    except (ValueError, FloatingPointError) as exc:
        raise GeneratorError(f"{KIND}: invalid wall: {exc}") from exc
    pts = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    meta = {"quarter": True, "row_span": "quarter", "source_auto_angle_deg": float(rows["source_auto_angle_deg"]),
            "mouth_w_mm": 2 * float(pts[:, 0].max()), "mouth_h_mm": 2 * float(pts[:, 1].max()),
            "x_span_mm": float(np.ptp(pts[:, 2])), "sampled_clearance_mm": clearance, "construction_label": SCHEMA,
            "schema": SCHEMA, "host_id": rows["host_id"], "host_digest": rows["host_sha256"],
            "record_digest": wall.host_digest(inner), "size_policy": "report_only"}
    return {"inner_points": inner, "outer_points": outer, "meta": meta, "wall_thickness_mm": t}


def validate_grid_params(block):
    _inputs(block)


def design_params(spec, knobs, brief):
    if not is_family_spec(spec) or set(spec) - wall.SPEC_KEYS - {"name", "seed_policy"}:
        raise GeneratorError(f"{KIND}: invalid generator fields")
    recipe = {k: deepcopy(spec[k]) for k in wall.SPEC_KEYS if k in spec}
    recipe["rows"].update(schema=SCHEMA, implementation_sha256=implementation_digest())
    recipe["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}
    resolve_grid(recipe, brief)
    return {"grid": recipe}


def validate_search_config(spec, seed, bounds, brief):
    if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS):
        raise GeneratorError(f"{KIND}: seed and bounds need exactly the fifteen handles")
    for k, b in bounds.items():
        if b.log or not b.lo <= seed[k] <= b.hi:
            raise GeneratorError(f"{k}: linear bounds must contain the seed")
    design_params(spec, seed, brief)
