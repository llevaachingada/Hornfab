"""``record_handles_corner_v1``: handles on a finished horn whose diagonal follows the corner (2026-12-29).

Same idea as ``record_handles_v1`` and ``record_handles_lip_v1``: a solved quarter horn is frozen as its own point grid
(the host) and smooth handles move its wall. All 21 at zero return the host arrays untouched. What is new:

* The diagonal sits at 45 degrees at the round driver exit and at ``rows.corner_deg`` from half the wall length on.
  The whole blend is stretched, ``tan psi = tan phi / tan corner``, so it peaks on the corner. A corner of 45 gives the
  old H / 45 / V law. Moving only the middle point of the old law would change nothing: it spans the same three shapes.
* Five places along the wall instead of four, from about 37 mm to 190 mm from the driver on a 280 mm horn.
* The mouth edge also moves in and out (``g_oh``, ``g_od``, ``g_ov``), besides forward and back (``g_lh``, ``g_ld``, ``g_lv``).
* One unit is one real millimetre at the handle. The older families peak at about 0.66 mm per unit.

Order: front edge along the axis, front edge in / out along each row's own radius, then the wall handles along the
normals of the moved wall. Not an acoustic model: a solve decides.

Guides: docs/knowledge/typologies/handle_lines_guide.md and docs/evidence/spline_handles_2026-12-26/research/handle_scaling.md.
"""
from copy import deepcopy
from hashlib import sha256
import math
from pathlib import Path

import numpy as np

from . import lame_shell, record_handles_family as wall, record_handles_lip_family as lip
from .registry import GeneratorError

KIND = "record_handles_corner_v1"
SCHEMA = "record-handles-corner-v1"
N_STATIONS = 5
WALL_KNOBS = tuple(f"g_{p}{i}" for p in "hdv" for i in range(1, N_STATIONS + 1))
LIP_KNOBS = lip.LIP_KNOBS
OUT_KNOBS = ("g_oh", "g_od", "g_ov")
KNOBS = WALL_KNOBS + LIP_KNOBS + OUT_KNOBS
KNOTS = (0.018, 0.045, 0.085, 0.145, 0.24, 0.39, 0.59, 0.78, 0.93)
MAX_HANDLE_MM = 40.0
MAX_LIP_MM = 120.0
MAX_OUT_MM = 60.0
CORNER_FROM = 0.5           # share of the wall length from which the diagonal sits on the corner
OUT_FROM = 0.35             # share of the way to the front edge where the in / out movement starts
ROW_KEYS = wall.ROW_KEYS | {"corner_deg"}


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    h = sha256(SCHEMA.encode())
    for path in (__file__, wall.__file__, lip.__file__, lame_shell.__file__):
        b = Path(path).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def mouth_corner(points):
    """Corner of the box around the front edge, degrees around the axis (0 = side, 90 = top)."""
    p = np.asarray(points, dtype=float)
    tip = p[np.arange(len(p)), p[:, :, 2].argmax(axis=1)]
    return math.degrees(math.atan2(tip[-1, 1], tip[0, 0]))


def spec_from_points(points, *, corner_deg=None, knots=KNOTS, **kw):
    """Generator block for a config; other arguments as ``record_handles_family.spec_from_points``."""
    spec = wall.spec_from_points(points, knots=knots, **kw)
    spec["rows"].update(type=KIND, corner_deg=float(mouth_corner(points) if corner_deg is None else corner_deg))
    return spec


def basis(u, knots=KNOTS):
    """The five cubic B-splines on nine knots, each scaled to a peak of one."""
    from scipy.interpolate import BSpline
    t, u = np.asarray(knots, dtype=float), np.asarray(u, dtype=float)
    fine = np.linspace(0.0, 1.0, 20001)
    out = np.zeros(u.shape + (N_STATIONS,))
    for i in range(N_STATIONS):
        b = BSpline.basis_element(t[i:i + 5], extrapolate=False)
        out[..., i] = np.nan_to_num(b(u), nan=0.0) / np.nanmax(b(fine))
    return out


def corner_along(share, corner_deg):
    """Angle of the diagonal at a share of the wall length, degrees."""
    t = np.clip(np.asarray(share, dtype=float) / CORNER_FROM, 0.0, 1.0)
    return 45.0 + (corner_deg - 45.0) * t * t * (3 - 2 * t)


def azimuth(phi, corner_deg):
    """Weights of the H, corner and V handles; they sum to one."""
    psi = np.arctan2(np.sin(phi), np.tan(np.radians(corner_deg)) * np.cos(phi))
    return wall.azimuth(psi)


def _arc(p):
    return np.concatenate([np.zeros((len(p), 1)), np.cumsum(np.linalg.norm(np.diff(p, axis=1), axis=-1), axis=1)], axis=1)


def _phi(p):
    return np.linspace(0.0, np.pi / 2, len(p))


def move_edge(points, knobs, corner_deg):
    """Front edge forward / back (widths kept) and in / out (depths kept); the lip roll moves as one piece."""
    p = np.asarray(points, dtype=float)
    fwd, side = (np.array([float(knobs[k]) for k in names]) for names in (LIP_KNOBS, OUT_KNOBS))
    if not fwd.any() and not side.any():
        return p
    w = azimuth(_phi(p), corner_deg)
    rows = np.arange(len(p))
    tip = p[:, :, 2].argmax(axis=1)
    past = np.arange(p.shape[1]) >= tip[:, None]
    z0 = p[:, :1, 2]
    depth = p[rows, tip, 2][:, None] - z0
    shift = (w @ fwd)[:, None]
    s, rate = lip.shift_law(np.where(past, 1.0, np.clip((p[:, :, 2] - z0) / depth, 0.0, 1.0)))
    stretch = 1.0 + shift / depth * rate
    if stretch.min() < lip.MIN_STRETCH or stretch.max() > lip.MAX_STRETCH:
        raise ValueError(f"front edge moved too far: local stretch {stretch.min():.2f} to {stretch.max():.2f}")
    out = p.copy()
    out[:, :, 2] += shift * s
    if side.any():
        a = _arc(p)
        t = np.where(past, 1.0, np.clip((a / a[rows, tip][:, None] - OUT_FROM) / (1 - OUT_FROM), 0.0, 1.0))
        move = (w @ side)[:, None] * t**3 * (10 - 15 * t + 6 * t * t)
        edge = p[rows, tip, :2]
        ray = edge / np.linalg.norm(edge, axis=1)[:, None]
        out[:, :, :2] += move[..., None] * ray[:, None, :]
        out[0, :, 1] = 0.0
        out[-1, :, 0] = 0.0
    return out


def displacement(points, knobs, knots, corner_deg):
    """Normal movement in mm at every point."""
    p = np.asarray(points, dtype=float)
    s = _arc(p)
    u = s / s[:, -1:]
    handles = np.array([[float(knobs[f"g_{a}{i}"]) for a in "hdv"] for i in range(1, N_STATIONS + 1)])
    w = azimuth(np.broadcast_to(_phi(p)[:, None], u.shape), corner_along(u, corner_deg))
    return np.einsum("psi,psj,ij->ps", basis(u, knots), w, handles)


def deform(points, knobs, knots=KNOTS, corner_deg=None):
    p = np.asarray(points, dtype=float)
    corner = mouth_corner(p) if corner_deg is None else float(corner_deg)
    q = move_edge(p, knobs, corner)
    if not any(float(knobs[k]) for k in WALL_KNOBS):
        return q
    unit = lame_shell.offset_quarter_surface(q, 1.0)[0] - q
    d = displacement(q, knobs, knots, corner)
    out = np.where(d[..., None] == 0.0, q, q + unit * d[..., None])
    out[0, :, 1] = 0.0
    out[-1, :, 0] = 0.0
    return out


def _limit(k):
    return MAX_LIP_MM if k in LIP_KNOBS else MAX_OUT_MM if k in OUT_KNOBS else MAX_HANDLE_MM


def _inputs(block):
    if not is_family_spec(block) or set(block) - wall.SPEC_KEYS - {"knobs"}:
        raise GeneratorError(f"{KIND}: invalid recipe")
    rows, knobs = block["rows"], block.get("knobs") or {}
    if set(rows) != ROW_KEYS or rows["schema"] != SCHEMA or rows["implementation_sha256"] != implementation_digest():
        raise GeneratorError(f"{KIND}: generator differs from saved recipe")
    number = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
    if not number(rows["corner_deg"]) or not 10.0 <= rows["corner_deg"] <= 80.0:
        raise GeneratorError(f"{KIND}: corner_deg must lie between 10 and 80")
    if set(knobs) != set(KNOBS) or not all(number(v) and abs(v) <= _limit(k) for k, v in knobs.items()):
        raise GeneratorError(f"{KIND}: needs exactly {list(KNOBS)}, wall within +-{MAX_HANDLE_MM:g} mm, front edge within "
                             f"+-{MAX_LIP_MM:g} mm along the axis and +-{MAX_OUT_MM:g} mm in or out")
    try:
        knots = np.asarray(rows["knots"], dtype=float)
    except (TypeError, ValueError) as exc:
        raise GeneratorError(f"{KIND}: malformed knots") from exc
    if knots.shape != (N_STATIONS + 4,) or not (0 < knots[0] and knots[-1] < 1 and np.all(np.diff(knots) > 0)):
        raise GeneratorError(f"{KIND}: needs {N_STATIONS + 4} increasing knots inside (0, 1)")
    # host points, wall, span and shell mode follow the rules of the wall-handle family
    twin = {**block, "knobs": {k: 0.0 for k in wall.KNOBS},
            "rows": {**{k: v for k, v in rows.items() if k != "corner_deg"}, "type": wall.KIND, "schema": wall.SCHEMA,
                     "implementation_sha256": wall.implementation_digest(), "knots": list(wall.KNOTS)}}
    return wall._inputs(twin)[0], knots, knobs, rows


def resolve_grid(block, brief):
    host, knots, knobs, rows = _inputs(block)
    if (brief or {}).get("mounting"):
        raise GeneratorError(f"{KIND}: freestanding only")
    t = float(block["wall_thickness_mm"])
    try:
        inner = deform(host, knobs, knots, rows["corner_deg"])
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
            "corner_deg": float(rows["corner_deg"]), "record_digest": wall.host_digest(inner), "size_policy": "report_only"}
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
        raise GeneratorError(f"{KIND}: seed and bounds need exactly the {len(KNOBS)} handles")
    for k, b in bounds.items():
        if b.log or not b.lo <= seed[k] <= b.hi:
            raise GeneratorError(f"{k}: linear bounds must contain the seed")
    design_params(spec, seed, brief)
