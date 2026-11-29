"""Directional-throat overlay kernel (``directional-throat-v1``): named C2 deformations of a directional-sculpt
parent's forward core. LABELED HYPOTHESIS (RX lane, docs/research/typologies/rx_freestanding_2026-11-28/).

Single source for the lane bank tool (tools/geometry/directional_sculpt_throat_bank.py) and the registered
optimizer family (directional_throat_family.py). Terms (all lengths mm; psi 0 = H, 90 deg = V):

  v_channel   outward V relief through breaks_mm [start, entry, shoulder, end]; slope; lift_mm at the shoulder
  h_waist     rounded H pinch through knots_mm [start, waist, end]; radius_mm; curvature_per_mm; end_offset_mm
  h_soften    legacy angular softening of H-adjacent rows (with h_waist)
  h_tail      legacy "long" tail (amp_mm, hold_mm, end_mm)
  h_extension clean C2 downstream H narrowing (amp_mm, on_mm, peak_mm, end_mm)
  diagonal    signed C2 radial change around 45 deg (amp_mm, width_deg, on/peak/end_mm)

The arithmetic is byte-for-byte the 2026-11-29 lane builder's (tests/test_directional_sculpt_throat_bank.py
reproduces the legacy photo bank and E6 meshes exactly through this module).
"""
from __future__ import annotations

import copy
import hashlib
import json

import numpy as np
from scipy.interpolate import BPoly, CubicSpline

from . import _directional_sculpt_v2 as K

KINDS = ("v_channel", "h_waist", "h_soften", "h_tail", "h_extension", "diagonal")
LEGACY_DEFAULTS = {
    "v_channel": {"breaks_mm": [4.0, 18.0, 28.0, 36.0], "slope": 0.035, "lift_mm": 0.8},
    "h_waist": {"knots_mm": [8.0, 32.0, 68.0], "radius_mm": 10.5, "curvature_per_mm": 0.008, "end_offset_mm": 0.0},
    "h_soften": {"amp": 0.48, "on_mm": 8.0, "rise_mm": 21.0, "off_mm": 43.0, "fall_mm": 25.0},
    "h_tail": None,
    "h_extension": None,
    "diagonal": None,
}
blend = K._S


def merge_terms(base: dict | None, body: dict) -> dict:
    """Defaults (``base`` or LEGACY_DEFAULTS) + per-variant overrides: None disables a term; a mapping merges
    shallowly over the default mapping. Unknown keys raise."""
    terms = copy.deepcopy(LEGACY_DEFAULTS if base is None else base)
    for k, v in body.items():
        if k not in KINDS:
            raise ValueError(f"unknown term {k!r} (allowed {KINDS})")
        terms[k] = None if v is None else {**(terms.get(k) or {}), **v}
    return terms


def variant_sha(terms: dict) -> str:
    body = {k: terms[k] for k in KINDS}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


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


def axes_and_modifier(info, terms):
    h0 = CubicSpline(*info[0]["dense_forward"])
    v0 = CubicSpline(*info[-1]["dense_forward"])
    vp, hp = terms.get("v_channel"), terms.get("h_waist")
    v = channel(v0, vp) if vp else None
    if v is not None:
        check_v = np.linspace(vp["breaks_mm"][0], vp["breaks_mm"][-1], 3001)
        if (v(check_v) - v0(check_v)).min() < -1e-8 or v(check_v, nu=1).min() <= 0:
            raise ValueError("the V channel moved inward or reversed the axial flare")
    h = waist(h0, hp) if hp else None
    tail, soft, ext, diag = terms.get("h_tail"), terms.get("h_soften"), terms.get("h_extension"), terms.get("diagonal")
    if ext is not None and not (ext["on_mm"] < ext["peak_mm"] < ext["end_mm"]):
        raise ValueError("h_extension needs on_mm < peak_mm < end_mm")
    if diag is not None and not (diag["on_mm"] < diag["peak_mm"] < diag["end_mm"] and 0 < diag["width_deg"] <= 45):
        raise ValueError("diagonal needs on_mm < peak_mm < end_mm and 0 < width_deg <= 45")

    def base(z, r, psi):
        if psi > np.pi / 4:
            if v is None:
                return np.zeros_like(z)
            weight = blend((psi - np.pi / 4) / (np.pi / 4))
            return weight * difference(z, v0, v)
        if h is None or psi == np.pi / 4:
            return np.zeros_like(z)
        weight = 1.0 - blend(psi / (np.pi / 4))
        delta = difference(z, h0, h)
        if tail:
            end_knot = hp["knots_mm"][-1]
            t = (z >= end_knot) & (z < tail["end_mm"])
            delta[t] = -tail["amp_mm"] * (1.0 - blend((z[t] - tail["hold_mm"]) / (tail["end_mm"] - tail["hold_mm"])))
        if soft:
            soften = soft["amp"] * blend((z - soft["on_mm"]) / soft["rise_mm"]) * \
                (1.0 - blend((z - soft["off_mm"]) / soft["fall_mm"]))
            active = soften > 0
            delta[active] -= soften[active] * (r[active] - h0(z[active]))
        if ext:
            delta = delta - ext["amp_mm"] * bump(z, ext["on_mm"], ext["peak_mm"], ext["end_mm"])
        return weight * delta

    def modify(z, r, psi):
        out = base(z, r, psi)
        if diag:
            d = abs(np.degrees(psi) - 45.0)
            if d < diag["width_deg"]:
                g = 1.0 - blend(d / diag["width_deg"])
                out = out + diag["amp_mm"] * g * bump(z, diag["on_mm"], diag["peak_mm"], diag["end_mm"])
        return out

    return h0, v0, h, v, modify



def apply(inner: np.ndarray, info, psi, join: int | None, terms: dict):
    """Deform a parent quarter grid. ``inner`` (n_phi, n_s, 3) is copied; ``info[i]['dense_forward']`` = (z, r)
    of row i. Returns (new_inner, forward_rows, h0, v0, h, v, modify). Raises ValueError on a guard."""
    h0, v0, h, v, modify = axes_and_modifier(info, terms)
    out = inner.copy()
    stop = (join + 1) if join is not None else out.shape[1]
    forward = []
    for i, (row, p) in enumerate(zip(info, psi)):
        z, r = row["dense_forward"]
        new = r + modify(z, r, p)
        if np.min(new) <= 0 or (p >= np.pi / 4 and np.min(np.diff(new)) < -1e-8):
            raise ValueError("the variant creates a nonpositive radius or a reverse V-side flare")
        forward.append((z, new))
        inner_row = out[i, :stop]
        r_grid = np.hypot(inner_row[:, 0], inner_row[:, 1])
        delta = modify(inner_row[:, 2], r_grid, p)
        changed = delta != 0
        inner_row[changed, :2] *= (1.0 + delta[changed] / r_grid[changed])[:, None]
    return out, forward, h0, v0, h, v, modify
