"""H mid-body wall-angle (curvature) control on a frozen R-OSSE v2p / v2p-throat parent (2026-12-01, owner-directed).

Why: the compact R-OSSE finalists keep a horizontal coverage dip at ~1.37 kHz (66 deg) that neither the v2p body knobs
(CMA, 30 valid, no gain) nor the throat waist touch. LEADING HYPOTHESIS (not established): the H-plane wall-angle
progression in the mid body (z ~55-120 mm, 33 -> 51 deg) sets it (doc 16: wall-angle problem, Manta-Ray non-radial walls;
Kasolis/Wadbro/Berggren 2012 low-order angle/curvature modes). This family adds ONE smooth mode to test it.

Construction. With the mouth size fixed, a local wall-angle change must integrate to zero radial change, so the mode is a
C2 radial bulge in the H half of the forward core:
    dr(z, phi) = a * B((z - zc) / (span/2)) * w(phi),  B(t) = (1 - t^2)^3 on |t| < 1 (B, B', B'' = 0 at |t| = 1),
    w(phi) = cos(2 phi)^3 for phi < 45 deg, 0 otherwise (C2 at 45 deg; diagonal and V meridians bit-exact).
`g_mb_dangle_deg` is the signed PEAK wall-angle change on the H meridian (positive = steeper wall in the front half of
the span and shallower in the back half, i.e. an outward bulge; negative = the reverse):
a = tan(dangle) * (span/2) / max|B'| / cos^2(theta_c), theta_c = parent H wall angle at zc (slope -> angle conversion).
Guards: support must start after the parent's throat overlay (waist end knot + 5 mm; v2p parent: 55 mm) and end >= apex_margin_mm (recipe field, 10-40 mm, default 20)
before every modified row's lip apex; source ring, 45-90 deg half, return, mouth width/height and outer source are
asserted unchanged; dangle 0 returns the parent exactly (neutral parity). Separate identity; parents untouched.
LABELED HYPOTHESIS; no published replica.
"""
from copy import deepcopy
from hashlib import sha256
import math
from pathlib import Path

import numpy as np

from . import lame_shell
from . import sculpted_rosse_dir_v2p_family as V
from . import sculpted_rosse_dir_v2p_throat_family as T
from . import sculpted_rosse_family as P
from .registry import GeneratorError

KIND = "sculpted_rosse_dir_v2p_midbody_v1"
SCHEMA = "sculpted-rosse-dir-v2p-midbody-v1"
KNOBS = ("g_mb_dangle_deg", "g_mb_center_mm", "g_mb_span_mm")
_BPRIME_MAX = 6.0 * (1.0 / math.sqrt(5.0)) * (1.0 - 1.0 / 5.0) ** 2   # max |d/dt (1-t^2)^3| = 1.7173
APEX_MARGIN_MM = 20.0          # default clearance before the lip apex; recipe may set rows.apex_margin_mm
APEX_MARGIN_RANGE = (10.0, 40.0)  # owner 2026-12-01: B arms reach Keele's last-third position (15 mm), still pre-apex
THROAT_MARGIN_MM = 5.0
V2P_MIN_START_MM = 55.0
MAX_DANGLE_DEG = 15.0


def is_family_spec(spec):
    return isinstance(spec, dict) and isinstance(spec.get("rows"), dict) and spec["rows"].get("type") == KIND


def implementation_digest():
    h = sha256(KIND.encode())
    h.update(V.implementation_digest().encode())
    h.update(T.implementation_digest().encode())
    b = Path(__file__).read_bytes().replace(b"\r\n", b"\n")
    h.update(len(b).to_bytes(8, "big"))
    h.update(b)
    return h.hexdigest()


def _parent_module(pspec):
    if V.is_family_spec(pspec):
        return V
    if T.is_family_spec(pspec):
        return T
    raise GeneratorError("mid-body parent must be a sculpted_rosse_dir_v2p or v2p-throat recipe")


def _min_start(pspec):
    if T.is_family_spec(pspec):
        terms = pspec["rows"]["terms"]
        ends = [terms["h_waist"]["knots_mm"][2]] if terms.get("h_waist") else []
        if terms.get("h_extension"):
            ends.append(terms["h_extension"]["end_mm"])
        return (max(ends) if ends else 0.0) + THROAT_MARGIN_MM
    return V2P_MIN_START_MM


def bump(t):
    t = np.asarray(t, dtype=float)
    out = np.zeros_like(t)
    m = np.abs(t) < 1.0
    out[m] = (1.0 - t[m] ** 2) ** 3
    return out


def azimuth_weight(phi):
    phi = np.asarray(phi, dtype=float)
    w = np.cos(2.0 * phi) ** 3
    return np.where(phi < np.pi / 4 - 1e-12, w, 0.0)


def _apex_margin(rows):
    """Clearance between the support end and every modified row's lip apex (mm); recorded in the recipe."""
    m = rows.get("apex_margin_mm", APEX_MARGIN_MM)
    if isinstance(m, bool) or not isinstance(m, (int, float)) or not APEX_MARGIN_RANGE[0] <= float(m) <= APEX_MARGIN_RANGE[1]:
        raise GeneratorError("apex_margin_mm out of range")
    return float(m)


def _knobs(block):
    k = block.get("knobs") or {}
    if set(k) != set(KNOBS) or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)
                                       for v in k.values()):
        raise GeneratorError("mid-body requires the exact finite knob set")
    d, c, s = float(k["g_mb_dangle_deg"]), float(k["g_mb_center_mm"]), float(k["g_mb_span_mm"])
    if abs(d) > MAX_DANGLE_DEG or s <= 0:
        raise GeneratorError("mid-body amplitude or span out of range")
    return d, c, s


def resolve_grid(block, brief):
    validate_grid_params(block)
    pspec = block["rows"]["parent_spec"]
    original = _parent_module(pspec).resolve_grid(deepcopy(pspec), brief)
    dangle, zc, span = _knobs(block)
    margin = _apex_margin(block["rows"])
    if dangle == 0.0:
        return original
    lo, hi = zc - span / 2.0, zc + span / 2.0
    if lo < _min_start(pspec):
        raise GeneratorError("mid-body support overlaps the throat overlay")
    inner0, outer0 = original["inner_points"], original["outer_points"]
    inner = inner0.copy()
    n_phi = inner.shape[0]
    phi = np.linspace(0.0, np.pi / 2.0, n_phi)
    w = azimuth_weight(phi)
    peaks = np.argmax(inner0[..., 2], axis=1)
    # Wall angle = atan(dr/dz): a slope increment ds changes the angle by ~ds * cos^2(theta). Scale by the parent's H wall
    # angle at the bump centre so the knob is the realised peak H wall-angle change (not a raw slope change).
    pk0 = peaks[0]
    z0, r0 = inner0[0, :pk0 + 1, 2], np.linalg.norm(inner0[0, :pk0 + 1, :2], axis=1)
    theta_c = math.atan(float(np.interp(zc, z0, np.gradient(r0, z0))))
    amp = math.tan(math.radians(dangle)) * (span / 2.0) / _BPRIME_MAX / math.cos(theta_c) ** 2
    for i in range(n_phi):
        if w[i] == 0.0:
            continue
        pk = peaks[i]
        if hi > inner0[i, pk, 2] - margin:
            raise GeneratorError("mid-body support reaches the rolled termination")
        row = inner[i, :pk + 1]
        z = row[:, 2]
        if np.any(np.diff(z) <= 0):
            raise GeneratorError("nonmonotone parent forward branch")
        delta = amp * w[i] * bump((z - zc) / (span / 2.0))
        rho = np.linalg.norm(row[:, :2], axis=1)
        if np.any(rho + delta <= 0):
            raise GeneratorError("nonpositive mid-body radius")
        mask = delta != 0
        row[mask, :2] *= (1.0 + delta[mask] / rho[mask])[:, None]
    inner[0, :, 1] = 0.0
    try:
        outer, _ = lame_shell.offset_quarter_surface(inner, 3.0)
        clearance = P._check_surface(inner, outer)
    except (ValueError, ArithmeticError) as e:
        raise GeneratorError(str(e)) from e
    half = n_phi // 2
    if not np.array_equal(inner[:, 0], inner0[:, 0]) or not np.array_equal(inner[half:], inner0[half:]):
        raise GeneratorError("source or protected diagonal/V half changed")
    for i, pk in enumerate(peaks):
        if not np.array_equal(inner[i, pk - 1:], inner0[i, pk - 1:]):
            raise GeneratorError("protected return changed")
    if not np.array_equal(outer[:, 0], outer0[:, 0]):
        raise GeneratorError("outer source changed")
    for axis in (0, 1):
        if not math.isclose(float(inner[..., axis].max()), float(inner0[..., axis].max()), abs_tol=1e-9):
            raise GeneratorError("mouth dimension changed")
    combined = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    meta = dict(original["meta"], construction_label=SCHEMA,
                mouth_w_mm=2 * float(combined[:, 0].max()), mouth_h_mm=2 * float(combined[:, 1].max()),
                x_span_mm=float(np.ptp(combined[:, 2])), sampled_clearance_mm=clearance,
                midbody={"dangle_deg": dangle, "center_mm": zc, "span_mm": span, "radial_amp_mm": amp})
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def validate_grid_params(block):
    if not is_family_spec(block) or set(block) - {"rows", "knobs", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy"}:
        raise GeneratorError("invalid v2p mid-body recipe")
    rows = block["rows"]
    if (set(rows) - {"apex_margin_mm"} != {"type", "parent_spec", "schema", "implementation_sha256"} or rows["schema"] != SCHEMA
            or rows["implementation_sha256"] != implementation_digest()):
        raise GeneratorError("v2p mid-body recipe digest mismatch")
    if (block.get("span"), block.get("wall_thickness_mm"), block.get("n_phi"), block.get("n_s"), block.get("size_policy")) \
            != ("quarter", 3.0, 49, 96, "report_only"):
        raise GeneratorError("v2p mid-body requires the parent grid")
    _parent_module(rows["parent_spec"])
    _knobs(block)
    _apex_margin(rows)


def design_params(spec, knobs, brief):
    if set(spec) - {"name", "seed_policy", "rows", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy"}:
        raise GeneratorError("unexpected generator fields")
    block = {k: deepcopy(spec[k]) for k in ("rows", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy")}
    block["rows"].update(schema=SCHEMA, implementation_sha256=implementation_digest())
    block["knobs"] = {k: float(v) for k, v in sorted(knobs.items())}
    resolve_grid(block, brief)
    return {"grid": block}


def validate_search_config(spec, seed, bounds, brief):
    if set(seed) != set(KNOBS) or set(bounds) != set(KNOBS):
        raise GeneratorError("mid-body seed/bounds require the exact knob set")
    for k, b in bounds.items():
        if b.log or not b.lo <= seed[k] <= b.hi:
            raise GeneratorError(f"{k}: expected linear bounds containing the seed")
    design_params(spec, seed, brief)
