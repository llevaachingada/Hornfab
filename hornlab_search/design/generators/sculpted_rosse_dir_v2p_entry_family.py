"""Per-plane entry wall-angle transformation ("qt_style_entry") on a frozen R-OSSE v2p / v2p-throat parent (2026-12-01).

Why (HF16K program, docs/research/typologies/hf16k_throat_mechanisms_2026-12-01/01_RESEARCH_RECONCILIATION.md sec. 3):
Peavey US6059069 (Hughes) builds each principal plane as a wall that starts at zero flare at the throat and bends
continuously to its coverage wall, both planes sharing one apparent apex in the throat plane (KH-019). The v04 parent is
astigmatic: the H body's tangent meets the axis ~3 mm from the throat plane, the V body's 13-36 mm BEHIND it, and the V
wall stays at 3-16 deg for the first 60 mm. A literal QT arc is degenerate at v04's V angles (join z 96-142 mm). The
transferable part is a continuous, direction-dependent change of how fast each plane opens near the throat, which moves
that plane's apparent origin. NEUTRAL NAME: this is NOT a Quadratic Throat reproduction (R9 rename gate, KH-019).

Construction. For plane P in {h, v} with signed knob dangle_P (realised peak wall-angle change on that meridian, deg):
    dr(z, phi) = A_P * B(u(z)) * w_P(phi),   B(t) = (1 - t^2)^3 on |t| < 1,
    u(z) = 2 * x^gamma - 1, x = (z - z_a) / (z_b - z_a) in [0, 1]  (gamma in [0.7, 1]: peak moved toward the throat,
           x_peak = 0.5^(1/gamma); C2 at both ends because B ~ (1+t)^3 and 3*gamma > 2),
    w_h = cos(2 phi)^3 (phi < 45 deg), w_v = (-cos(2 phi))^3 (phi > 45 deg); each is C2-zero at 45 deg, so the 45 deg
    diagonal is bit-exact and the in-between meridians are interpolated by the weight (our law; the patent gives none).
Positive dangle = the plane opens faster in the rising part (apparent origin moves toward the throat) and slower in the
long falling part, returning exactly to the parent at z_b: mouth, lip, return and source are unchanged. A_P is solved so
the realised max wall-angle increase on the P meridian equals dangle_P (bisection on the dense meridian).
Guards: z_a >= 14 mm (source collar samples), z_b <= apex - apex_margin on every modified row, an H term must start after
a throat-family parent's waist end + 5 mm; source ring, outer source, return and mouth W/H asserted unchanged; both
knobs 0 returns the parent exactly (neutral parity). Separate identity; parents untouched. LABELED HYPOTHESIS.
"""
from copy import deepcopy
from hashlib import sha256
import math
from pathlib import Path

import numpy as np
from scipy.interpolate import CubicSpline

from . import lame_shell
from . import sculpted_rosse_dir_v2p_family as V
from . import sculpted_rosse_dir_v2p_throat_family as T
from . import sculpted_rosse_family as P
from .registry import GeneratorError

KIND = "sculpted_rosse_dir_v2p_entry_v1"
SCHEMA = "sculpted-rosse-dir-v2p-entry-v1"
KNOBS = ("g_qe_dangle_h_deg", "g_qe_dangle_v_deg")
ROW_FIELDS = {"z_a_mm", "z_b_mm", "gamma", "apex_margin_mm"}
MIN_ZA_MM = 14.0
THROAT_MARGIN_MM = 5.0
MAX_DANGLE_DEG = 20.0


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
    raise GeneratorError("entry parent must be a sculpted_rosse_dir_v2p or v2p-throat recipe")


def _waist_end(pspec):
    if not T.is_family_spec(pspec):
        return 0.0
    t = pspec["rows"]["terms"]
    ends = ([t["h_waist"]["knots_mm"][2]] if t.get("h_waist") else []) + ([t["h_extension"]["end_mm"]] if t.get("h_extension") else [])
    return max(ends) if ends else 0.0


def bump(t):
    t = np.asarray(t, dtype=float)
    out = np.zeros_like(t)
    m = np.abs(t) < 1.0
    out[m] = (1.0 - t[m] ** 2) ** 3
    return out


def profile(z, za, zb, gamma):
    x = np.clip((np.asarray(z, float) - za) / (zb - za), 0.0, 1.0)
    out = bump(2.0 * x ** gamma - 1.0)
    out[(np.asarray(z) <= za) | (np.asarray(z) >= zb)] = 0.0
    return out


def weights(phi):
    phi = np.asarray(phi, dtype=float)
    c = np.cos(2.0 * phi) ** 3
    wh = np.where(phi < np.pi / 4 - 1e-12, c, 0.0)
    wv = np.where(phi > np.pi / 4 + 1e-12, -c, 0.0)
    return wh, wv


def _rows(block):
    r = block["rows"]
    za, zb, g, m = (float(r[k]) for k in ("z_a_mm", "z_b_mm", "gamma", "apex_margin_mm"))
    if not (MIN_ZA_MM <= za < zb and 0.7 <= g <= 1.0 and 10.0 <= m <= 40.0):
        raise GeneratorError("invalid entry support (z_a >= 14, z_a < z_b, gamma 0.7-1, apex margin 10-40)")
    return za, zb, g, m


def _knobs(block):
    k = block.get("knobs") or {}
    if set(k) != set(KNOBS) or not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in k.values()):
        raise GeneratorError("entry requires the exact finite knob set")
    dh, dv = float(k["g_qe_dangle_h_deg"]), float(k["g_qe_dangle_v_deg"])
    if max(abs(dh), abs(dv)) > MAX_DANGLE_DEG:
        raise GeneratorError("entry dangle out of range")
    return dh, dv


def _meridian(inner, i):
    pk = int(np.argmax(inner[i, :, 2]))
    row = inner[i, :pk + 1]
    z = row[:, 2]
    if np.any(np.diff(z) <= 0):
        raise GeneratorError("nonmonotone parent forward branch")
    return z, np.linalg.norm(row[:, :2], axis=1)


def _amp_for(z, r, za, zb, g, dangle):
    """Radial amplitude so the realised max wall-angle increase on this meridian equals dangle (sign kept)."""
    zz = np.linspace(za, zb, 2001)
    rr = CubicSpline(z, r)(zz)
    base = np.degrees(np.arctan(np.gradient(rr, zz)))
    shape = profile(zz, za, zb, g)

    def realised(a):
        return np.max(np.sign(dangle) * (np.degrees(np.arctan(np.gradient(rr + a * shape, zz))) - base))

    lo, hi = 0.0, 1.0
    while realised(math.copysign(hi, dangle)) < abs(dangle):
        hi *= 2.0
        if hi > 200.0:
            raise GeneratorError("entry dangle not reachable")
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if realised(math.copysign(mid, dangle)) < abs(dangle):
            lo = mid
        else:
            hi = mid
    return math.copysign(0.5 * (lo + hi), dangle)


def apparent_origin(z, r, z_at):
    """Axis intercept z of the meridian tangent at z_at (mm); negative = behind the throat plane."""
    s = float(np.interp(z_at, z, np.gradient(r, z)))
    return float(z_at - np.interp(z_at, z, r) / s) if s > 0 else float("nan")


def resolve_grid(block, brief):
    validate_grid_params(block)
    pspec = block["rows"]["parent_spec"]
    original = _parent_module(pspec).resolve_grid(deepcopy(pspec), brief)
    dh, dv = _knobs(block)
    za, zb, g, margin = _rows(block)
    if dh == 0.0 and dv == 0.0:
        return original
    if dh != 0.0 and za < _waist_end(pspec) + THROAT_MARGIN_MM:
        raise GeneratorError("H entry support overlaps the parent's throat waist")
    inner0, outer0 = original["inner_points"], original["outer_points"]
    inner = inner0.copy()
    n_phi = inner.shape[0]
    phi = np.linspace(0.0, np.pi / 2.0, n_phi)
    wh, wv = weights(phi)
    amps = {"h": 0.0, "v": 0.0}
    if dh:
        amps["h"] = _amp_for(*_meridian(inner0, 0), za, zb, g, dh)
    if dv:
        amps["v"] = _amp_for(*_meridian(inner0, n_phi - 1), za, zb, g, dv)
    peaks = np.argmax(inner0[..., 2], axis=1)
    for i in range(n_phi):
        a = amps["h"] * wh[i] + amps["v"] * wv[i]
        if a == 0.0:
            continue
        pk = peaks[i]
        if zb > inner0[i, pk, 2] - margin:
            raise GeneratorError("entry support reaches the rolled termination")
        row = inner[i, :pk + 1]
        delta = a * profile(row[:, 2], za, zb, g)
        rho = np.linalg.norm(row[:, :2], axis=1)
        if np.any(rho + delta <= 0.5 * rho):
            raise GeneratorError("entry constriction deeper than half the parent radius")
        mask = delta != 0
        row[mask, :2] *= (1.0 + delta[mask] / rho[mask])[:, None]
    inner[0, :, 1] = 0.0
    inner[-1, :, 0] = 0.0
    try:
        outer, _ = lame_shell.offset_quarter_surface(inner, 3.0)
        clearance = P._check_surface(inner, outer)
    except (ValueError, ArithmeticError) as e:
        raise GeneratorError(str(e)) from e
    if not np.array_equal(inner[:, 0], inner0[:, 0]) or not np.array_equal(outer[:, 0], outer0[:, 0]):
        raise GeneratorError("source ring changed")
    if not np.array_equal(inner[n_phi // 2], inner0[n_phi // 2]):
        raise GeneratorError("45 deg diagonal changed")
    for i, pk in enumerate(peaks):
        if not np.array_equal(inner[i, pk - 1:], inner0[i, pk - 1:]):
            raise GeneratorError("protected return changed")
    for axis in (0, 1):
        if not math.isclose(float(inner[..., axis].max()), float(inner0[..., axis].max()), abs_tol=1e-9):
            raise GeneratorError("mouth dimension changed")
    desc = {}
    for lab, i in (("h", 0), ("v", n_phi - 1)):
        z0, r0 = _meridian(inner0, i)
        z1, r1 = _meridian(inner, i)
        ang0 = np.degrees(np.arctan(np.gradient(r0, z0)))
        ang1 = np.degrees(np.arctan(np.gradient(r1, z1)))
        desc[lab] = {"amp_mm": amps[lab],
                     "origin_z60_mm": [apparent_origin(z0, r0, 60.0), apparent_origin(z1, r1, 60.0)],
                     "origin_z40_mm": [apparent_origin(z0, r0, 40.0), apparent_origin(z1, r1, 40.0)],
                     "r_at_z30_mm": [float(np.interp(30, z0, r0)), float(np.interp(30, z1, r1))],
                     "wall_deg_z20_40_60": [[float(np.interp(q, z0, ang0)) for q in (20, 40, 60)],
                                            [float(np.interp(q, z1, ang1)) for q in (20, 40, 60)]],
                     "min_wall_deg_in_support": float(np.min(ang1[(z1 >= za) & (z1 <= zb)]))}
    combined = np.concatenate((inner.reshape(-1, 3), outer.reshape(-1, 3)))
    meta = dict(original["meta"], construction_label=SCHEMA,
                mouth_w_mm=2 * float(combined[:, 0].max()), mouth_h_mm=2 * float(combined[:, 1].max()),
                x_span_mm=float(np.ptp(combined[:, 2])), sampled_clearance_mm=clearance,
                entry={"dangle_h_deg": dh, "dangle_v_deg": dv, "z_a_mm": za, "z_b_mm": zb, "gamma": g,
                       "peak_z_mm": za + (zb - za) * 0.5 ** (1.0 / g), "planes": desc})
    return {"inner_points": inner, "outer_points": outer, "meta": meta}


def validate_grid_params(block):
    if not is_family_spec(block) or set(block) - {"rows", "knobs", "span", "wall_thickness_mm", "n_phi", "n_s", "size_policy"}:
        raise GeneratorError("invalid v2p entry recipe")
    rows = block["rows"]
    if (set(rows) != {"type", "parent_spec", "schema", "implementation_sha256"} | ROW_FIELDS or rows["schema"] != SCHEMA
            or rows["implementation_sha256"] != implementation_digest()):
        raise GeneratorError("v2p entry recipe digest mismatch")
    if (block.get("span"), block.get("wall_thickness_mm"), block.get("n_phi"), block.get("n_s"), block.get("size_policy")) \
            != ("quarter", 3.0, 49, 96, "report_only"):
        raise GeneratorError("v2p entry requires the parent grid")
    _parent_module(rows["parent_spec"])
    _knobs(block)
    _rows(block)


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
        raise GeneratorError("entry seed/bounds require the exact knob set")
    for k, b in bounds.items():
        if b.log or not b.lo <= seed[k] <= b.hi or (not b.search and not b.lo == b.hi == seed[k]):
            raise GeneratorError("invalid entry bound")
    design_params(spec, seed, brief)
