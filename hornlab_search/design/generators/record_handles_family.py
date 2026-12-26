"""``record_handles_v1``: smooth spline handles on a finished horn (2026-12-26).

Any solved quarter horn is stored as its own point grid (the host). Twelve handles move its wall along the surface
normal, in mm, + = outward: four places along the wall (1 = nearest the driver) x three directions (H wall,
45 degrees, V wall). All zero returns the host arrays untouched.

    d(u, phi) = sum_i B_i(u) * (h_i wH(phi) + d_i wD(phi) + v_i wV(phi))

``u`` = arc length / wall length per meridian. ``B_i`` = the four inner cubic B-splines of ``rows.knots``; their value,
slope and curvature vanish at the first and last knot, so the driver ring and the lip stay put. The azimuth law is the
even H / 45 / V law of the sculpted R-OSSE kernel. Not an acoustic model: whether a handle helps is decided by a solve.

``rows.host_sha256`` ties the recipe to the points, ``rows.implementation_sha256`` to this code.
Plan and evidence: docs/evidence/spline_handles_2026-12-26/README.md.
"""
from copy import deepcopy
from hashlib import sha256
import math
from pathlib import Path

import numpy as np

from . import lame_shell
from .registry import GeneratorError

KIND = "record_handles_v1"
SCHEMA = "record-handles-v1"
N_STATIONS = 4
KNOBS = tuple(f"g_{p}{i}" for p in "hdv" for i in range(1, N_STATIONS + 1))
KNOTS = (0.045, 0.07, 0.12, 0.21, 0.34, 0.52, 0.74, 0.93)
MAX_HANDLE_MM = 8.0
OUTER_OFFSETS = ("grid", "normal")
SPEC_KEYS = {"rows", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy"}
ROW_KEYS = {"type", "schema", "implementation_sha256", "host_sha256", "host_id", "outer_offset",
            "source_auto_angle_deg", "knots", "points"}


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    h = sha256(SCHEMA.encode())
    for path in (__file__, lame_shell.__file__):
        b = Path(path).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def host_digest(points):
    p = np.ascontiguousarray(points, dtype="<f8")
    return sha256(f"{SCHEMA}|{p.shape}".encode() + p.tobytes()).hexdigest()


def spec_from_points(points, *, host_id, wall_thickness_mm, source_auto_angle_deg, outer_offset, knots=KNOTS):
    """Generator block for a config. Use the shell mode the host was solved with."""
    p = np.asarray(points, dtype=float)
    return {"name": "grid", "seed_policy": "explicit", "size_policy": "report_only", "span": "quarter",
            "n_phi": int(p.shape[0]), "n_s": int(p.shape[1]) - 1, "wall_thickness_mm": float(wall_thickness_mm),
            "rows": {"type": KIND, "host_id": str(host_id), "host_sha256": host_digest(p),
                     "outer_offset": outer_offset, "source_auto_angle_deg": float(source_auto_angle_deg),
                     "knots": [float(k) for k in knots], "points": p.tolist()}}


def basis(u, knots=KNOTS):
    """The four cubic B-splines on eight knots, shape ``u.shape + (4,)``; zero outside the knots."""
    from scipy.interpolate import BSpline
    t, u = np.asarray(knots, dtype=float), np.asarray(u, dtype=float)
    out = np.zeros(u.shape + (N_STATIONS,))
    for i in range(N_STATIONS):
        out[..., i] = np.nan_to_num(BSpline.basis_element(t[i:i + 5], extrapolate=False)(u), nan=0.0)
    return out


def azimuth(phi):
    """Weights of the H, 45-degree and V handles; they sum to one."""
    c, s = np.cos(phi) ** 2, np.sin(phi) ** 2
    q = 4 * c * s
    return np.stack([c - q / 2, q, s - q / 2], axis=-1)


def displacement(points, knobs, knots=KNOTS):
    """Normal movement in mm at every host point."""
    p = np.asarray(points, dtype=float)
    s = np.concatenate([np.zeros((len(p), 1)), np.cumsum(np.linalg.norm(np.diff(p, axis=1), axis=-1), axis=1)], axis=1)
    handles = np.array([[float(knobs[f"g_{a}{i}"]) for a in "hdv"] for i in range(1, N_STATIONS + 1)])
    phi = np.linspace(0.0, np.pi / 2, len(p))
    return np.einsum("psi,pj,ij->ps", basis(s / s[:, -1:], knots), azimuth(phi), handles)


def deform(points, knobs, knots=KNOTS):
    p = np.asarray(points, dtype=float)
    if not any(float(v) for v in knobs.values()):
        return p
    unit = lame_shell.offset_quarter_surface(p, 1.0)[0] - p
    d = displacement(p, knobs, knots)
    out = np.where(d[..., None] == 0.0, p, p + unit * d[..., None])
    out[0, :, 1] = 0.0
    out[-1, :, 0] = 0.0
    return out


def _turns(p):
    forward = np.diff(p[:, :, 2], axis=1) > 1e-8
    return np.sum(forward[:, 1:] != forward[:, :-1], axis=1)


def _shell(inner, t, mode):
    from . import grid
    outer = lame_shell.offset_quarter_surface(inner, t)[0] if mode == "normal" else grid.grid_outer_points(inner, t)
    return outer, grid.check_self_approach(inner, outer, t)


def _inputs(block):
    if not is_family_spec(block) or set(block) - SPEC_KEYS - {"knobs"}:
        raise GeneratorError(f"{KIND}: invalid recipe")
    rows = block["rows"]
    if set(rows) != ROW_KEYS or rows["schema"] != SCHEMA or rows["implementation_sha256"] != implementation_digest():
        raise GeneratorError(f"{KIND}: generator differs from saved recipe")
    if block.get("span") != "quarter" or block.get("size_policy") != "report_only":
        raise GeneratorError(f"{KIND}: only quarter hosts with size_policy report_only")
    t = block.get("wall_thickness_mm")
    if isinstance(t, bool) or not isinstance(t, (int, float)) or not (math.isfinite(t) and t > 0):
        raise GeneratorError(f"{KIND}: wall thickness must be positive")
    if rows["outer_offset"] not in OUTER_OFFSETS:
        raise GeneratorError(f"{KIND}: outer_offset must be one of {OUTER_OFFSETS}")
    if not 0 < abs(float(rows["source_auto_angle_deg"])) < 90:
        raise GeneratorError(f"{KIND}: source_auto_angle_deg must be nonzero")
    try:
        p = np.asarray(rows["points"], dtype=float)
        knots = np.asarray(rows["knots"], dtype=float)
    except (TypeError, ValueError) as exc:
        raise GeneratorError(f"{KIND}: malformed points or knots") from exc
    if p.ndim != 3 or p.shape != (block.get("n_phi"), block.get("n_s", -1) + 1, 3) or not np.isfinite(p).all():
        raise GeneratorError(f"{KIND}: points do not match n_phi x (n_s + 1) x 3")
    if host_digest(p) != rows["host_sha256"]:
        raise GeneratorError(f"{KIND}: host points differ from the recorded digest")
    if knots.shape != (N_STATIONS + 4,) or not (0 < knots[0] and knots[-1] < 1 and np.all(np.diff(knots) > 0)):
        raise GeneratorError(f"{KIND}: needs {N_STATIONS + 4} increasing knots inside (0, 1)")
    knobs = block.get("knobs") or {}
    if set(knobs) != set(KNOBS) or not all(isinstance(v, (int, float)) and not isinstance(v, bool)
                                           and math.isfinite(v) and abs(v) <= MAX_HANDLE_MM for v in knobs.values()):
        raise GeneratorError(f"{KIND}: needs exactly {list(KNOBS)}, each within +-{MAX_HANDLE_MM:g} mm")
    return p, knots, knobs, rows


def resolve_grid(block, brief):
    host, knots, knobs, rows = _inputs(block)
    if (brief or {}).get("mounting"):
        raise GeneratorError(f"{KIND}: freestanding only")
    t = float(block["wall_thickness_mm"])
    try:
        inner = deform(host, knobs, knots)
        if np.any(_turns(inner) > _turns(host)):
            raise ValueError("the wall turns back where the host does not")
        outer, clearance = _shell(inner, t, rows["outer_offset"])
    except (ValueError, FloatingPointError) as exc:
        raise GeneratorError(f"{KIND}: invalid wall: {exc}") from exc
    pts = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    meta = {"quarter": True, "row_span": "quarter", "source_auto_angle_deg": float(rows["source_auto_angle_deg"]),
            "mouth_w_mm": 2 * float(pts[:, 0].max()), "mouth_h_mm": 2 * float(pts[:, 1].max()),
            "x_span_mm": float(np.ptp(pts[:, 2])), "sampled_clearance_mm": clearance, "construction_label": SCHEMA,
            "schema": SCHEMA, "host_id": rows["host_id"], "host_digest": rows["host_sha256"],
            "record_digest": host_digest(inner), "size_policy": "report_only"}
    return {"inner_points": inner, "outer_points": outer, "meta": meta, "wall_thickness_mm": t}


def validate_grid_params(block):
    _inputs(block)


def design_params(spec, knobs, brief):
    if not is_family_spec(spec) or set(spec) - SPEC_KEYS - {"name", "seed_policy"}:
        raise GeneratorError(f"{KIND}: invalid generator fields")
    recipe = {k: deepcopy(spec[k]) for k in SPEC_KEYS if k in spec}
    recipe["rows"].update(schema=SCHEMA, implementation_sha256=implementation_digest())
    recipe["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}
    resolve_grid(recipe, brief)
    return {"grid": recipe}


def validate_search_config(spec, seed, bounds, brief):
    if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS):
        raise GeneratorError(f"{KIND}: seed and bounds need exactly the twelve handles")
    for k, b in bounds.items():
        if b.log or not (b.lo <= seed[k] <= b.hi and b.lo <= 0.0 <= b.hi):
            raise GeneratorError(f"{k}: linear bounds must contain the seed and zero (the host)")
    design_params(spec, seed, brief)
