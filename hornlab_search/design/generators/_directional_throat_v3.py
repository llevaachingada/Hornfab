# V3 independent experiment: smooth mirrored lobe seams and a local quintic
# Bezier transverse cap. V2 is frozen. Patent US11012773B2 motivates smooth
# meridians/lofting but does not prescribe this independent transverse method.
"""Directional-throat overlay kernel v3 (``directional-throat-v3``): the v1 deformations, byte-identical, plus the
owner brief's remaining sculpting mechanisms as named C2 compact terms (WP4 / plan tickets T3+T4).

LABELED HYPOTHESIS (RX lane, docs/research/typologies/rx_freestanding_2026-11-28/). The parent is a
directional-sculpt-v2/v3 forward core; this module deforms its dense per-azimuth rows.

v1 terms first, byte-for-byte (copied from the FROZEN ``_directional_throat_v1.py``; that file is untouched because
CMA rows depend on its digest). When no v2 option is set the arithmetic here is the v1 arithmetic:

  v_channel   outward V relief through breaks_mm [start, entry, shoulder, end]; slope; lift_mm at the shoulder
  h_waist     rounded H pinch through knots_mm [start, waist, end]; radius_mm; curvature_per_mm; end_offset_mm
  h_soften    legacy angular softening of H-adjacent rows (with h_waist)
  h_tail      legacy "long" tail (amp_mm, hold_mm, end_mm)
  h_extension clean C2 downstream H narrowing (amp_mm, on_mm, peak_mm, end_mm)
  diagonal    signed C2 radial change around 45 deg (amp_mm, width_deg, on/peak/end_mm)

v2 vocabulary (each records a REALIZED descriptor through :func:`describe`):

  h_waist.angular_width_deg   circumferential roundedness: the H weight becomes ``1 - S(psi / w)`` (w = 45 deg is the
                              v1 weight). ``w > 45`` reaches past the diagonal, so the 45 deg row is then *legitimately*
                              shaped (``diagonal_row_is_frozen`` reports it). Descriptor: the half-depth angle
                              (|delta| >= 50 % of the H value) and the circumferential curvature there.
  v_waist                     twofold V constriction: the h_waist law mirrored to the V side (STUDY-ONLY, owner
                              decision D-1; see :func:`check_study_only`). Descriptor: min r_V/r0.
  fourfold {amp_mm, rot_deg, width_deg, on_mm, peak_mm, end_mm}
                              fourfold ridges rotated 0/22.5/45 deg: ``amp * sum_k g(psi - rot - 90k) * bump(z)``,
                              mirrored about 0 and 90 deg. Descriptor: a4 of r(psi) at the waist.
  extent {class: throat|mid|body|mouth}
                              ridge extent: sets the ``h_extension`` bump end to 0.15/0.5/0.8/0.95 of the core depth.
                              Descriptor: measured authority (last z where |dr| >= 0.25 mm, / depth).
  area_match                  section area: per z, rescale the NON-sculpted azimuths so A(z) = A_parent(z).
                              Descriptor: max |A/A_parent - 1|.

Owner request 2026-11-29 (verbatim: "I wanna open up the parameters here and let the optimizer actually explore"):
``h_soften.amp`` is a v2 knob (``g_dt2_soften_amp`` in the family) and ``h_soften.follow_waist`` moves the soften
windows with the ``h_waist`` waist z (v1 windows are absolute z). Both are off by default, so the v1 bytes are kept.

Guards are the v1 guards plus: v_waist keeps a positive radius and (unless ``area_match``) a monotone section area;
fourfold needs 0 < width_deg <= 45 and on_mm < peak_mm < end_mm; ``extent`` needs an enabled ``h_extension``;
``area_match`` needs at least one non-sculpted azimuth and a non-negative area budget.
"""
from __future__ import annotations

import copy
import hashlib
import json
import math

import numpy as np
from scipy.interpolate import BPoly, CubicSpline

from . import _directional_sculpt_v2 as K

SCHEMA = "directional-throat-v3"
KINDS_V1 = ("v_channel", "h_waist", "h_soften", "h_tail", "h_extension", "diagonal")
KINDS = KINDS_V1 + ("v_waist", "fourfold", "extent", "area_match", "crest")
EXTENT_FRACTION = {"throat": 0.15, "mid": 0.50, "body": 0.80, "mouth": 0.95}
_AREA_N = 4001                       # z stations of the area-match solve and of its descriptor
SOFTEN_REFERENCE_WAIST_MM = 32.0     # the v1 soften windows [8, 43] were authored for the default 32 mm waist
STUDY_PREFIX = "STUDY_"
STUDY_NOTE = "study-only (D-1)"
blend = K._S

LEGACY_DEFAULTS = {
    "v_channel": {"breaks_mm": [4.0, 18.0, 28.0, 36.0], "slope": 0.035, "lift_mm": 0.8},
    "h_waist": {"knots_mm": [8.0, 32.0, 68.0], "radius_mm": 10.5, "curvature_per_mm": 0.008, "end_offset_mm": 0.0,
                "angular_width_deg": 45.0},
    "h_soften": {"amp": 0.48, "on_mm": 8.0, "rise_mm": 21.0, "off_mm": 43.0, "fall_mm": 25.0,
                 "follow_waist": False, "z_ref_mm": None},
    "h_tail": None,
    "h_extension": None,
    "diagonal": None,
    "v_waist": None,
    "fourfold": None,
    "extent": None,
    "area_match": None,
    "crest": None,
}
DEFAULTS = LEGACY_DEFAULTS             # the bank's ``defaults:`` block merges over these
_TERM_KEYS = {
    "v_channel": {"breaks_mm", "slope", "lift_mm"},
    "h_waist": {"knots_mm", "radius_mm", "curvature_per_mm", "end_offset_mm", "angular_width_deg"},
    "h_soften": {"amp", "on_mm", "rise_mm", "off_mm", "fall_mm", "follow_waist", "z_ref_mm"},
    "h_tail": {"amp_mm", "hold_mm", "end_mm"},
    "h_extension": {"amp_mm", "on_mm", "peak_mm", "end_mm"},
    "diagonal": {"amp_mm", "width_deg", "on_mm", "peak_mm", "end_mm"},
    "v_waist": {"knots_mm", "radius_mm", "curvature_per_mm", "end_offset_mm", "angular_width_deg"},
    "fourfold": {"amp_mm", "rot_deg", "width_deg", "on_mm", "peak_mm", "end_mm"},
    "extent": {"class"},
    "area_match": {"on"},
    "crest": {"radius_mm", "width_deg"},
}


# ----------------------------------------------------------------------------- terms
def _as_mapping(kind: str, value):
    """``None`` disables; ``True``/``False`` is accepted for ``area_match`` only; a mapping is a partial override."""
    if value is None or value is False:
        return None
    if isinstance(value, bool):
        if kind != "area_match":
            raise ValueError(f"{kind}: expected a mapping or null, got {value!r}")
        return {"on": True}
    if not isinstance(value, dict):
        raise ValueError(f"{kind}: expected a mapping or null, got {type(value).__name__}")
    return value


def validate_terms(terms: dict) -> None:
    """Unknown terms, unknown keys and out-of-range v2 options raise. ``note`` is metadata, not a term."""
    for kind, value in terms.items():
        if kind == "note":
            continue
        if kind not in KINDS:
            raise ValueError(f"unknown term {kind!r} (allowed {KINDS})")
        body = _as_mapping(kind, value)
        if body is None:
            continue
        unknown = set(body) - _TERM_KEYS[kind]
        if unknown:
            raise ValueError(f"{kind}: unknown keys {sorted(unknown)} (allowed {sorted(_TERM_KEYS[kind])})")
    hp, vp = _as_mapping("h_waist", terms.get("h_waist")), _as_mapping("v_waist", terms.get("v_waist"))
    for kind, body in (("h_waist", hp), ("v_waist", vp)):
        if body and "angular_width_deg" in body and not 0.0 < float(body["angular_width_deg"]) <= 90.0:
            raise ValueError(f"{kind}: angular_width_deg must be in (0, 90] deg")
    ff = _as_mapping("fourfold", terms.get("fourfold"))
    if ff:
        if not 0.0 < float(ff["width_deg"]) <= 45.0:
            raise ValueError("fourfold needs 0 < width_deg <= 45")
        if not (float(ff["on_mm"]) < float(ff["peak_mm"]) < float(ff["end_mm"])):
            raise ValueError("fourfold needs on_mm < peak_mm < end_mm")
    crest = _as_mapping("crest", terms.get("crest"))
    if crest:
        if hp is None:
            raise ValueError("crest requires h_waist")
        if not (0.5 <= float(crest["radius_mm"]) <= 12.0 and 5.0 <= float(crest["width_deg"]) <= 25.0):
            raise ValueError("crest radius 0.5..12 mm, width 5..25 deg")
        if _as_mapping("area_match", terms.get("area_match")) is not None:
            raise ValueError("crest and area_match need a separately validated joint operator")
    ex = _as_mapping("extent", terms.get("extent"))
    if ex:
        if ex.get("class") not in EXTENT_FRACTION:
            raise ValueError(f"extent.class must be one of {sorted(EXTENT_FRACTION)}, got {ex.get('class')!r}")
        if _as_mapping("h_extension", terms.get("h_extension")) is None:
            raise ValueError("extent needs an enabled h_extension term (it sets that bump's end)")
    sw = _as_mapping("h_soften", terms.get("h_soften"))
    if sw and sw.get("follow_waist"):
        if hp is None:
            raise ValueError("h_soften.follow_waist needs an enabled h_waist term")


def merge_terms(base: dict | None, body: dict) -> dict:
    """Defaults (``base`` or LEGACY_DEFAULTS) + per-variant overrides, validated. None disables a term."""
    terms = copy.deepcopy(LEGACY_DEFAULTS if base is None else base)
    for k, v in body.items():
        if k not in KINDS:
            raise ValueError(f"unknown term {k!r} (allowed {KINDS})")
        body_v = _as_mapping(k, v)
        terms[k] = None if body_v is None else {**(terms.get(k) or {}), **body_v}
    validate_terms(terms)
    return terms


def variant_sha(terms: dict) -> str:
    body = {k: terms[k] for k in KINDS}
    return hashlib.sha256(json.dumps(body, sort_keys=True, default=_jsonable).encode()).hexdigest()


def _jsonable(value):
    if isinstance(value, (np.floating, np.integer)):
        return float(value)
    raise TypeError(f"not JSON serialisable: {type(value).__name__}")


def check_study_only(variant_id: str, terms: dict, note: str = "") -> None:
    """Owner decision D-1: V-side constriction (``v_waist``, V-inward fourfold lobes) is a labelled STUDY_ arm."""
    ff = _as_mapping("fourfold", terms.get("fourfold"))
    v_inward_fourfold = bool(ff and float(ff["amp_mm"]) < 0.0 and _fourfold_weight(np.array([math.pi / 2]),
                                                                                  float(ff["rot_deg"]),
                                                                                  float(ff["width_deg"]))[0] > 0.0)
    if _as_mapping("v_waist", terms.get("v_waist")) is None and not v_inward_fourfold:
        return
    if not str(variant_id).startswith(STUDY_PREFIX):
        raise ValueError("v_waist and V-inward fourfold lobes are study-only (owner D-1): the variant id must start "
                         f"with {STUDY_PREFIX!r}, got {variant_id!r}")
    if not str(note).startswith(STUDY_NOTE):
        raise ValueError(f"study-only arms need a note starting {STUDY_NOTE!r}, got {note!r}")


def diagonal_row_is_frozen(terms: dict) -> bool:
    """True when the 45 deg row must come out bit-identical to the parent (the v1 builder assertion)."""
    hp = _as_mapping("h_waist", terms.get("h_waist"))
    vp = _as_mapping("v_waist", terms.get("v_waist"))
    widths = [float(b.get("angular_width_deg", 45.0)) for b in (hp, vp) if b is not None]
    return (not terms.get("diagonal") and not terms.get("fourfold") and _as_mapping("area_match", terms.get("area_match"))
            is None and all(w == 45.0 for w in widths))


# ----------------------------------------------------------------------------- v1 curves (byte-identical)
def endpoint(spline, z):
    return [float(spline(z, nu=i)) for i in range(3)]


def channel(baseline, p):
    start, entry, shoulder, end = p["breaks_mm"]
    slope = p["slope"]
    end_radius = float(baseline(shoulder)) + p["lift_mm"]
    return BPoly.from_derivatives(p["breaks_mm"], [endpoint(baseline, start),
                                  [end_radius - slope * (shoulder - entry), slope, 0],
                                  [end_radius, slope, 0], endpoint(baseline, end)])


def waist(baseline, p):
    start, waist_z, end = p["knots_mm"]
    tip = endpoint(baseline, end)
    tip[0] -= -p["end_offset_mm"]          # legacy "long": tip[0] -= 2.2 (kept as the same float operation)
    return BPoly.from_derivatives(p["knots_mm"], [endpoint(baseline, start),
                                  [p["radius_mm"], 0.0, p["curvature_per_mm"]], tip])


def difference(z, base, shape):
    result = np.zeros_like(z)
    active = (shape.x[0] < z) & (z < shape.x[-1])
    result[active] = shape(z[active]) - base(z[active])
    return result


def bump(z, on, peak, end):
    """C2 compact bump: 0 at/below on, 1 at peak, 0 at/after end (quintic smoothstep both sides)."""
    up = blend((z - on) / (peak - on))
    down = 1.0 - blend((z - peak) / (end - peak))
    return np.where(z < peak, up, down)


def neck_descriptors(forward, r0, z_max=80.0):
    """Neck ellipticity descriptor aspect(z) = r_V(z) / r_H(z) on the forward core (z 0..z_max). Wave 1 (2026-11-29)
    showed it does NOT predict the 8.5 kHz neck node (the outward V channel does); kept as a realized-shape record."""
    z = np.linspace(0.0, z_max, 801)
    (zh, rh), (zv, rv) = forward[0], forward[-1]
    a = np.interp(z, zv, rv) / np.interp(z, zh, rh)
    k = int(np.argmax(a))
    return {"aspect_max": float(a[k]), "aspect_max_z_mm": float(z[k]), "aspect_at_20_40_60_mm":
            [float(np.interp(q, z, a)) for q in (20.0, 40.0, 60.0)], "r_h_min_mm": float(np.interp(z, zh, rh).min()),
            "r_h_min_over_r0": float(np.interp(z, zh, rh).min() / r0), "z_range_mm": [0.0, z_max]}


# ----------------------------------------------------------------------------- v2 angular weights
def _fourfold_dist(psi, rot_deg):
    """Angular distance to the nearest fourfold ridge centre, mirrored about psi = 0 and psi = 90 deg."""
    rot = math.radians(float(rot_deg))
    psi = np.asarray(psi, dtype=float)

    def fold(t):
        return np.abs(np.mod(t + np.pi / 4, np.pi / 2) - np.pi / 4)

    return np.minimum(fold(psi - rot), fold(psi + rot))


def _fourfold_weight(psi, rot_deg, width_deg):
    """C2 periodic smooth maximum of two reflected C2 lobes.

    Smooth the difference of weights, not angular distance (which itself has
    a cusp at each lobe centre). Exact max outside a 0.15 weight overlap.
    The blend keeps the original value at equal weights and has zero slope
    at the reflected seam. Fixed smoothing scale; crest radius is independent.
    """
    psi = np.asarray(psi, dtype=float)
    rot = math.radians(float(rot_deg))
    w = math.radians(float(width_deg))
    def lobe(t):
        d = np.abs(np.mod(t + np.pi/4, np.pi/2) - np.pi/4)
        return 1.0 - blend(d / w)
    a, b = lobe(psi - rot), lobe(psi + rot)
    d = np.abs(a-b)
    eps = 0.15
    t = np.minimum(d/eps, 1.0)
    smooth_abs = np.where(d >= eps, d, eps * t*t*(3.0-3.0*t+t*t))
    return (a+b+smooth_abs)/2.0


def _crest_bezier(t, width, r0, radius, r1, dr1, ddr1):
    """Quintic Bezier in polar angle. Zero r' at crest; physical concave
    radius R implies r''(0)=r0+r0**2/R. Match r,r',r'' at the outer join."""
    k = r0 + r0*r0/radius
    p0 = r0
    p1 = r0
    p2 = r0 + width*width*k/20.0
    p5 = r1
    p4 = r1 - width*dr1/5.0
    p3 = r1 - 2*width*dr1/5.0 + width*width*ddr1/20.0
    u = 1.0-t
    return (p0*u**5 + 5*p1*u**4*t + 10*p2*u**3*t*t
            + 10*p3*u*u*t**3 + 5*p4*u*t**4 + p5*t**5)


def _core_depth(info):
    """Forward-core depth (roll-on z), the shortest row so a term never reaches a return."""
    return float(min(float(row["dense_forward"][0][-1]) for row in info))


def _v_waist_params(terms: dict):
    """``v_waist`` is the h_waist law mirrored: a partial mapping inherits the h_waist defaults."""
    body = _as_mapping("v_waist", terms.get("v_waist"))
    if body is None:
        return None
    return {**LEGACY_DEFAULTS["h_waist"], **body}


def _effective_terms(terms: dict, depth: float) -> dict:
    """Fold the v2-only options into the v1 keys. Nothing changes when the options are off (bit-identical path)."""
    t = copy.deepcopy(terms)
    ex = _as_mapping("extent", t.get("extent"))
    if ex is not None:
        ext = {**(_as_mapping("h_extension", t["h_extension"]) or {})}
        ext["end_mm"] = float(EXTENT_FRACTION[ex["class"]]) * float(depth)
        t["h_extension"] = ext
    sw = _as_mapping("h_soften", t.get("h_soften"))
    if sw is not None and sw.get("follow_waist"):
        knots = _as_mapping("h_waist", t["h_waist"])["knots_mm"]
        z_ref = sw.get("z_ref_mm")
        shift = float(knots[1]) - float(SOFTEN_REFERENCE_WAIST_MM if z_ref is None else z_ref)
        t["h_soften"] = {**sw, "on_mm": float(sw["on_mm"]) + shift, "off_mm": float(sw["off_mm"]) + shift}
    return t


def axes_and_modifier(info, terms):
    """v1 axes/curves plus the v2 terms. Returns (h0, v0, h, v, modify); ``modify(z, r, psi)`` is the radial delta."""
    validate_terms(terms)
    depth = _core_depth(info)
    eff = _effective_terms(terms, depth)
    h0 = CubicSpline(*info[0]["dense_forward"])
    v0 = CubicSpline(*info[-1]["dense_forward"])
    vp, hp = eff.get("v_channel"), eff.get("h_waist")
    vwp = _v_waist_params(eff)
    v = channel(v0, vp) if vp else None
    if v is not None:
        check_v = np.linspace(vp["breaks_mm"][0], vp["breaks_mm"][-1], 3001)
        if (v(check_v) - v0(check_v)).min() < -1e-8 or v(check_v, nu=1).min() <= 0:
            raise ValueError("the V channel moved inward or reversed the axial flare")
    h = waist(h0, hp) if hp else None
    vw = waist(v0, vwp) if vwp else None
    tail, soft = eff.get("h_tail"), eff.get("h_soften")
    ext, diag = eff.get("h_extension"), eff.get("diagonal")
    ff = _as_mapping("fourfold", eff.get("fourfold"))
    if ext is not None and not (ext["on_mm"] < ext["peak_mm"] < ext["end_mm"]):
        raise ValueError("h_extension needs on_mm < peak_mm < end_mm")
    if diag is not None and not (diag["on_mm"] < diag["peak_mm"] < diag["end_mm"] and 0 < diag["width_deg"] <= 45):
        raise ValueError("diagonal needs on_mm < peak_mm < end_mm and 0 < width_deg <= 45")
    w_h = float(hp["angular_width_deg"]) if hp else 45.0
    w_v = float(vwp["angular_width_deg"]) if vwp else 45.0

    def h_weight(psi):
        if w_h == 45.0:                                    # the v1 expression, character for character
            return 1.0 - blend(psi / (np.pi / 4))
        return 1.0 - blend(psi / math.radians(w_h))

    def v_waist_weight(psi):
        return 1.0 - blend((np.pi / 2 - psi) / math.radians(w_v))     # == v1's V weight at w_v = 45

    def base(z, r, psi):
        out = np.zeros_like(z)
        if psi > np.pi / 4:
            if v is not None:
                weight = blend((psi - np.pi / 4) / (np.pi / 4))
                out = weight * difference(z, v0, v)
            if vw is not None:
                out = out + v_waist_weight(psi) * difference(z, v0, vw)
        if h is not None and (psi < np.pi / 4 or w_h > 45.0):
            weight = h_weight(psi)
            delta = difference(z, h0, h)
            if tail:
                end_knot = hp["knots_mm"][-1]
                t = (z >= end_knot) & (z < tail["end_mm"])
                delta[t] = -tail["amp_mm"] * (1.0 - blend((z[t] - tail["hold_mm"]) /
                                                          (tail["end_mm"] - tail["hold_mm"])))
            if soft:
                soften = soft["amp"] * blend((z - soft["on_mm"]) / soft["rise_mm"]) * \
                    (1.0 - blend((z - soft["off_mm"]) / soft["fall_mm"]))
                active = soften > 0
                delta[active] -= soften[active] * (r[active] - h0(z[active]))
            if ext:
                delta = delta - ext["amp_mm"] * bump(z, ext["on_mm"], ext["peak_mm"], ext["end_mm"])
            out = out + weight * delta
        if ff is not None:
            out = out + ff["amp_mm"] * _fourfold_weight(psi, ff["rot_deg"], ff["width_deg"]) * \
                bump(z, ff["on_mm"], ff["peak_mm"], ff["end_mm"])
        return out

    def modify(z, r, psi):
        out = base(z, r, psi)
        if diag:
            d = abs(np.degrees(psi) - 45.0)
            if d < diag["width_deg"]:
                g = 1.0 - blend(d / diag["width_deg"])
                out = out + diag["amp_mm"] * g * bump(z, diag["on_mm"], diag["peak_mm"], diag["end_mm"])
        return out

    crest = _as_mapping("crest", eff.get("crest"))
    if crest:
        raw = modify
        width = math.radians(float(crest["width_deg"]))
        radius = float(crest["radius_mm"])
        start, peak, end = hp["knots_mm"]
        # K2 uses equally spaced quarter azimuths. The interpolation weights
        # give an even, clamped parent profile without changing saved parent rows.
        az = np.linspace(0.0, np.pi/2, len(info))
        basis = CubicSpline(az, np.eye(len(info)), axis=0, bc_type="clamped")
        parents = [row["dense_forward"] for row in info]
        step = 0.001  # rad, outer derivative approximation
        def parent_at(z, p):
            return basis(p) @ np.stack([np.interp(z, zz, rr) for zz, rr in parents])
        def profile(z, p):
            rr = parent_at(z, p)
            return rr + raw(z, rr, p)
        def modify(z, r, psi):
            delta = raw(z, r, psi)
            if not 0.0 < psi < width:
                return delta
            active = (z > start) & (z < end)
            if not np.any(active):
                return delta
            q = z[active]
            a = profile(q, 0.0)
            lo = profile(q, width-step)
            mid = profile(q, width)
            hi = profile(q, width+step)
            dr = (hi-lo)/(2*step)
            ddr = (hi-2*mid+lo)/step**2
            cap = _crest_bezier(psi/width, width, a, radius, mid, dr, ddr)
            # C2 activation peaks at the requested waist; source, return and
            # the H meridian are unchanged relative to the smooth-fourfold arm.
            w = bump(q, start, peak, end)
            delta[active] += w*(cap-r[active]-delta[active])
            return delta
    return h0, v0, h, v, modify


# ----------------------------------------------------------------------------- area match
def _radii_at(rows, z):
    return np.stack([np.interp(z, zz, rr) for zz, rr in rows])


def _section_area(z, psi, R):
    """Quarter-section area from a radius matrix R (n_psi, n_z): 0.5 * trapezoid of r^2 over psi."""
    dpsi = float(psi[1] - psi[0])
    w = np.full(psi.size, dpsi)
    w[0] = w[-1] = 0.5 * dpsi
    return 0.5 * (w[:, None] * R ** 2).sum(axis=0)


def _area_match_scale(parent_rows, new_rows, sculpted, psi, n=_AREA_N):
    """(z, s, scaled parent radii): rescale the non-sculpted azimuths so A(z) = A_parent(z)."""
    z = np.linspace(0.0, min(float(zz[-1]) for zz, _ in parent_rows), n)
    Rp = _radii_at(parent_rows, z)
    Rn = _radii_at(new_rows, z)
    dpsi = float(psi[1] - psi[0])
    w = np.full(psi.size, dpsi)
    w[0] = w[-1] = 0.5 * dpsi
    sel = ~np.asarray(sculpted, dtype=bool)
    if not sel.any():
        raise ValueError("area_match: every azimuth is sculpted, so there is nothing to rescale")
    free = 0.5 * (w[sel][:, None] * Rp[sel] ** 2).sum(axis=0)
    fixed = 0.5 * (w[~sel][:, None] * Rn[~sel] ** 2).sum(axis=0)
    ratio = (_section_area(z, psi, Rp) - fixed) / free
    if not np.all(np.isfinite(ratio)) or np.any(ratio < 0.0):
        k = int(np.argmin(ratio))
        raise ValueError(f"area_match: the sculpting removes more section area than the non-sculpted azimuths can "
                         f"restore (z={z[k]:.1f} mm)")
    s = np.sqrt(ratio)
    s = np.where(np.abs(s - 1.0) < 1e-12, 1.0, s)
    return z, s, s * Rp


def _scale_at(zq, z, s):
    zq = np.asarray(zq, dtype=float)
    out = np.where((zq < z[0]) | (zq > z[-1]), 1.0, np.interp(zq, z, s))
    return np.where(np.abs(out - 1.0) < 1e-12, 1.0, out)


# ----------------------------------------------------------------------------- apply
def apply(inner: np.ndarray, info, psi, join: int | None, terms: dict):
    """Deform a parent quarter grid. Returns (new_inner, forward_rows, h0, v0, h, v, modify). Raises on a guard."""
    h0, v0, h, v, modify = axes_and_modifier(info, terms)
    out = inner.copy()
    stop = (join + 1) if join is not None else out.shape[1]
    depth = _core_depth(info)
    am = _as_mapping("area_match", terms.get("area_match"))
    dense = []
    for row, p in zip(info, psi):
        z, r = row["dense_forward"]
        dense.append((z, r, modify(z, r, p)))
    sculpted = _sculpted_rows(dense)
    scale = _area_match_scale([row["dense_forward"] for row in info], [(z, r + d) for z, r, d in dense],
                              sculpted, psi) if am is not None else None
    forward = []
    for i, (row, p) in enumerate(zip(info, psi)):
        z, r, delta = dense[i]
        new = r + delta
        if scale is not None and not sculpted[i]:
            # the exact area-matched radius on the solve grid, sampled back at the row's own stations
            sm = _scale_at(z, scale[0], scale[1])
            new = np.where(sm != 1.0, np.interp(z, scale[0], scale[2][i]), new)
        if np.min(new) <= 0 or (p >= np.pi / 4 and v is None and v_waist_absent(terms)
                                and np.min(np.diff(new)) < -1e-8):
            raise ValueError("the variant creates a nonpositive radius or a reverse V-side flare")
        forward.append((z, new))
        inner_row = out[i, :stop]
        r_grid = np.hypot(inner_row[:, 0], inner_row[:, 1])
        d_grid = modify(inner_row[:, 2], r_grid, p)
        if scale is not None and not sculpted[i]:
            d_grid = (_scale_at(inner_row[:, 2], scale[0], scale[1]) - 1.0) * r_grid
        changed = d_grid != 0
        inner_row[changed, :2] *= (1.0 + d_grid[changed] / r_grid[changed])[:, None]
    if scale is not None:
        forward, residual = _refine_area_match(forward, [row["dense_forward"] for row in info], sculpted, psi)
        if residual > 1e-6:
            raise ValueError(f"area_match could not close the section-area budget (max |A/A_parent - 1| = "
                             f"{residual:.2e}): too few non-sculpted azimuths carry it")
    if _as_mapping("v_waist", terms.get("v_waist")) is not None and am is None:
        _require_monotone_area(forward, psi, depth)
    return out, forward, h0, v0, h, v, modify


def _sculpted_rows(dense):
    """Azimuths that ``area_match`` leaves alone: their deformation reaches 1 % of the deepest deformation
    (below that they are effectively unsculpted, so they can carry the area budget)."""
    peak = max(float(np.max(np.abs(d))) for _, _, d in dense)
    tol = max(1e-9, 0.01 * peak)
    return [bool(np.any(np.abs(delta) > tol)) for _, _, delta in dense]


def _refine_area_match(forward, parent_rows, sculpted, psi, iters=3):
    """The scaled rows are re-sampled at the row's own stations, so close the area budget on the realised rows."""
    zc = np.linspace(0.0, min(float(zz[-1]) for zz, _ in parent_rows), _AREA_N)
    Ap = _section_area(zc, psi, _radii_at(parent_rows, zc))
    dpsi = float(psi[1] - psi[0])
    w = np.full(psi.size, dpsi)
    w[0] = w[-1] = 0.5 * dpsi
    sel = ~np.asarray(sculpted, dtype=bool)
    forward = list(forward)
    for _ in range(iters):
        R = _radii_at(forward, zc)
        A = _section_area(zc, psi, R)
        free = 0.5 * (w[sel][:, None] * R[sel] ** 2).sum(axis=0)
        corr = np.sqrt(1.0 + (Ap - A) / free)
        if float(np.max(np.abs(corr - 1.0))) < 1e-14:
            break
        for i, (z, r) in enumerate(forward):
            if sculpted[i]:
                continue
            c = _scale_at(z, zc, corr)
            forward[i] = (z, np.where(c != 1.0, r * c, r))
    residual = float(np.max(np.abs(_section_area(zc, psi, _radii_at(forward, zc)) / Ap - 1.0)))
    return forward, residual


def v_waist_absent(terms: dict) -> bool:
    return _as_mapping("v_waist", terms.get("v_waist")) is None


def _require_monotone_area(forward, psi, depth):
    z = np.linspace(0.0, min(float(zz[-1]) for zz, _ in forward), 1201)
    A = _section_area(z, psi, _radii_at(forward, z))
    a0 = A[0]
    if not np.all(np.diff(A) >= -1e-6 * a0):
        k = int(np.argmin(np.diff(A)))
        raise ValueError(f"v_waist reverses the section area at z={z[k]:.1f} mm (enable area_match for an "
                         "area-preserving study arm)")


# ----------------------------------------------------------------------------- realized descriptors
def _row_at(rows, z):
    return np.array([float(np.interp(z, zz, rr)) for zz, rr in rows])


def _parent_section(zw, psi_fine, parent_rows, psi):
    """Parent radius r(psi) at z = zw, smooth in psi (cubic through the row samples)."""
    return CubicSpline(psi, _row_at(parent_rows, zw), bc_type="clamped")(np.asarray(psi_fine, dtype=float))


def _modify_section(zw, r, psi_vals, modify):
    """``modify`` is a scalar-psi kernel (the v1 API); evaluate it row by row over a psi array."""
    r = np.asarray(r, dtype=float)
    psi_vals = np.asarray(psi_vals, dtype=float)
    out = np.zeros(psi_vals.size)
    for i, p in enumerate(psi_vals):
        out[i] = modify(np.array([float(zw)]), r[i:i + 1], float(p))[0]
    return out


def _section(zw, psi_fine, parent_rows, psi, modify):
    """Realized radius r(psi) at the waist z: the parent section plus the modifier."""
    psi_fine = np.asarray(psi_fine, dtype=float)
    rp = _parent_section(zw, psi_fine, parent_rows, psi)
    return rp + _modify_section(zw, rp, psi_fine, modify)


def _polar_curvature(r, r1, r2):
    return abs(r * r + 2.0 * r1 * r1 - r * r2) / (r * r + r1 * r1) ** 1.5


def _angular_descriptor(zw, parent_rows, psi, modify, w_deg):
    """Realized angular extent of the waist deformation: the outermost azimuth still at >= 50 % of the deepest
    deformation of that section, plus the circumferential (plan-form) curvature there."""
    psi_fine = np.linspace(0.0, 0.5 * math.pi, 3001)
    rp = _parent_section(zw, psi_fine, parent_rows, psi)
    delta = _modify_section(zw, rp, psi_fine, modify)
    depth = float(np.max(np.abs(delta)))
    out = {"target_width_deg": float(w_deg), "weight_half_angle_deg": 0.5 * float(w_deg),
           "half_depth_angle_deg": None, "depth_mm": depth}
    if depth > 1e-12:
        hit = np.where(np.abs(delta) >= 0.5 * depth)[0]
        if hit.size:
            i = int(hit[-1])
            half = float(np.degrees(psi_fine[i]))
            if i + 1 < psi_fine.size:                    # refine the threshold crossing
                y0, y1 = abs(float(delta[i])), abs(float(delta[i + 1]))
                if y1 != y0:
                    half = float(np.degrees(psi_fine[i] + (0.5 * depth - y0) / (y1 - y0)
                                            * (psi_fine[i + 1] - psi_fine[i])))
            out["half_depth_angle_deg"] = half
            h = 1e-4
            probe = np.array([math.radians(half) - h, math.radians(half), math.radians(half) + h])
            rr = _section(zw, probe, parent_rows, psi, modify)
            d1 = (rr[2] - rr[0]) / (2.0 * h)
            d2 = (rr[2] - 2.0 * rr[1] + rr[0]) / h ** 2
            out["circumferential_curvature_1_per_mm"] = float(_polar_curvature(rr[1], d1, d2))
            out["r_at_half_depth_mm"] = float(rr[1])
    return out


def describe(forward, parent_forward, psi, r0, terms, modify):
    """Realized descriptors of the v2 vocabulary. ``modify`` is the kernel modifier from :func:`apply`
    (needed to separate the sculpting from an ``area_match`` rescale)."""
    depth = float(min(float(z[-1]) for z, _ in forward))
    hp = _as_mapping("h_waist", terms.get("h_waist"))
    vwp = _v_waist_params(terms)
    if hp is not None:
        zw = float(hp["knots_mm"][1])
    else:
        zs = np.linspace(0.0, depth, 801)
        zw = float(zs[int(np.argmin(np.nanmin(_radii_at(parent_forward, zs), axis=0)))])
    out = {"core_depth_mm": depth, "waist_z_mm": zw, "waist_z_over_depth": zw / depth}
    if hp is not None:
        out["h_waist"] = _angular_descriptor(zw, parent_forward, psi, modify,
                                             float(hp.get("angular_width_deg", 45.0)))
    if vwp is not None:
        out["v_waist"] = {"min_r_over_r0": float(np.min(forward[-1][1]) / r0),
                          "waist_r_over_r0": float(np.interp(zw, forward[-1][0], forward[-1][1]) / r0),
                          "angular_width_deg": float(vwp.get("angular_width_deg", 45.0))}
    ff = _as_mapping("fourfold", terms.get("fourfold"))
    if ff is not None:
        phi = np.linspace(0.0, 2.0 * math.pi, 4097)[:-1]
        fold = np.abs(np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi))))
        r_sec = _section(zw, fold, parent_forward, psi, modify)
        r_par = _parent_section(zw, fold, parent_forward, psi)
        a4 = float(np.trapezoid(r_sec * np.cos(4.0 * phi), phi) / math.pi)
        a4p = float(np.trapezoid(r_par * np.cos(4.0 * phi), phi) / math.pi)
        # the fourfold component is additive in r, so its a4 is a purely angular integral (fine and cheap)
        phi_f = np.linspace(0.0, 2.0 * math.pi, 16385)[:-1]
        fold_f = np.abs(np.arctan2(np.abs(np.sin(phi_f)), np.abs(np.cos(phi_f))))
        mech = float(ff["amp_mm"]) * _fourfold_weight(fold_f, ff["rot_deg"], ff["width_deg"]) * \
            bump(np.full(fold_f.size, float(zw)), ff["on_mm"], ff["peak_mm"], ff["end_mm"])
        out["fourfold"] = {"a4_mm": a4, "a4_mechanism_mm": float(np.trapezoid(mech * np.cos(4.0 * phi_f),
                                                                              phi_f) / math.pi),
                           "a4_parent_mm": a4p, "rot_deg": float(ff["rot_deg"]),
                           "width_deg": float(ff["width_deg"]), "amp_mm": float(ff["amp_mm"])}
    ex = _as_mapping("extent", terms.get("extent"))
    if ex is not None:
        z = np.linspace(0.0, depth, 20001)
        delta = modify(z, np.zeros_like(z), 0.0)
        # isolate the extension component (the other terms are not what ``extent`` describes)
        eff = _effective_terms(terms, depth)
        e = eff["h_extension"]
        comp = np.abs(e["amp_mm"] * bump(z, e["on_mm"], e["peak_mm"], e["end_mm"]))
        hit = np.where(comp >= 0.25)[0]
        last = float(z[hit[-1]]) if hit.size else None
        out["extent"] = {"class": ex["class"], "target_end_mm": float(e["end_mm"]),
                         "target_over_depth": float(EXTENT_FRACTION[ex["class"]]),
                         "threshold_mm": 0.25,
                         "measured_last_z_over_depth": None if last is None else last / depth,
                         "h_row_max_abs_delta_mm": float(np.max(np.abs(delta)))}
    am = _as_mapping("area_match", terms.get("area_match"))
    if am is not None:
        z = np.linspace(0.0, min(depth, min(float(zz[-1]) for zz, _ in parent_forward)), _AREA_N)
        A = _section_area(z, psi, _radii_at(forward, z))
        Ap = _section_area(z, psi, _radii_at(parent_forward, z))
        out["area_match"] = {"max_rel_area_error": float(np.max(np.abs(A / Ap - 1.0)))}
    crest = _as_mapping("crest", terms.get("crest"))
    if crest:
        # The cap is even across the H plane. Estimate its limiting second
        # derivative with symmetric samples and extrapolate the O(h) error
        # of the mirrored quintic's cubic term.
        h = 0.0001
        p = np.array([0.0, h, 2*h])
        rr = _section(zw, p, parent_forward, psi, modify)
        rpp = 2*(2*(rr[1]-rr[0])/h**2 - (rr[2]-rr[0])/(2*h)**2)
        kappa = (rpp-rr[0])/rr[0]**2
        out["crest"] = {"target_radius_mm": float(crest["radius_mm"]),
                        "width_deg": float(crest["width_deg"]),
                        "estimated_signed_radius_mm": float(1/kappa) if abs(kappa)>1e-10 else None,
                        "axis_radius_mm": float(rr[0]), "station_mm": zw,
                        "note": "analytic near-axis finite-difference estimate; validate mesh convergence"}
    return out
