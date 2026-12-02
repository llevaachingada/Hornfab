"""Directional-sculpt v4 - v2 plus an explicit downstream V-plane / area construction (senior Q2, 2026-12-01).

The v2 kernel is frozen and imported, never edited: every historical v2 digest stays valid. With no ``downstream``
block and the legacy diagonal policy this module reproduces v2 **exactly** (array-identical rows; tested).

Additions (all optional, geometry only):
* ``downstream``: a C2 radial window on the forward wall, applied with an angular split
  ``r += (v_amp_mm * |sin psi|^pow + h_amp_mm * |cos psi|^pow) * 64 s^3 (1-s)^3``
  with ``s`` the normalised position inside ``[z_centre - width/2, z_centre + width/2]``. The window value and its
  first two derivatives vanish at both ends, so the source plane and the join/return are untouched and the row stays
  single-valued. ``v_amp_mm`` opens the V plane downstream; ``h_amp_mm`` (normally negative) compensates area.
* ``area compensation``: ``solve_h_amp`` finds ``h_amp_mm`` so that the *constant-z section area* at the window centre
  equals ``A_v + cv * (A_unpinned - A_v)``: ``cv = 0`` free (no compensation), ``1`` full. The equation is quadratic in
  h (the window is additive at fixed z), so the root is solved exactly and **bracketed**: no root inside the declared
  interval raises ``AreaTargetUnreachable`` with the attainable range - a requested waist/area target is never silently
  substituted.

Not in this kernel: waist depth/position/passage (those stay the native a0 pinch + slot controls of v2, whose realised
descriptors are computed on constant-z sections by the caller), diagonal policy (that is the family's validation
switch), any acoustic model.
"""
from __future__ import annotations

import copy
import hashlib
import math
from pathlib import Path

import numpy as np

from . import _directional_sculpt_v2 as prior

SCHEMA = "directional-sculpt-v4-downstream"
DOWNSTREAM_KEYS = ("v_amp_mm", "h_amp_mm", "z_centre_mm", "width_mm", "pow", "cv")


class AreaTargetUnreachable(ValueError):
    """Raised when a requested area-compensation ratio has no root inside the declared interval."""


def implementation_digest() -> str:
    h = hashlib.sha256(SCHEMA.encode())
    for m in (__file__, prior.__file__):
        b = Path(m).read_bytes().replace(b"\r\n", b"\n")
        h.update(len(b).to_bytes(8, "big"))
        h.update(b)
    return h.hexdigest()


def _bump(s):
    """C2 window on [0, 1]: value 0 and first two derivatives 0 at both ends, exactly 1 at s = 0.5."""
    s = np.clip(np.asarray(s, dtype=float), 0.0, 1.0)
    return 64.0 * s ** 3 * (1.0 - s) ** 3


def downstream_block(spec):
    """Return a validated copy of the ``downstream`` block, or None when the construction is inactive."""
    d = (spec or {}).get("downstream")
    if d in (None, {}, ()):
        return None
    if not isinstance(d, dict) or set(d) - set(DOWNSTREAM_KEYS):
        raise ValueError(f"invalid downstream keys: {sorted(set(d) - set(DOWNSTREAM_KEYS))}")
    out = {"v_amp_mm": float(d.get("v_amp_mm", 0.0)), "h_amp_mm": float(d.get("h_amp_mm", 0.0)),
           "z_centre_mm": float(d["z_centre_mm"]), "width_mm": float(d["width_mm"]),
           "pow": float(d.get("pow", 2.0)), "cv": float(d.get("cv", 0.0))}
    for key in ("v_amp_mm", "h_amp_mm", "z_centre_mm", "width_mm", "pow", "cv"):
        if not math.isfinite(out[key]):
            raise ValueError(f"downstream.{key} must be finite")
    if out["width_mm"] <= 0.0:
        raise ValueError("downstream.width_mm must be positive")
    if out["pow"] <= 0.0:
        raise ValueError("downstream.pow must be positive")
    if not 0.0 <= out["cv"] <= 1.0:
        raise ValueError("downstream.cv must lie in [0, 1]")
    if out["v_amp_mm"] == 0.0 and out["h_amp_mm"] == 0.0:
        return None
    return out


def _window_span(d, z_max, entry_end):
    lo = d["z_centre_mm"] - 0.5 * d["width_mm"]
    hi = d["z_centre_mm"] + 0.5 * d["width_mm"]
    if lo <= max(entry_end, 1.0) + 1.0:
        raise ValueError("downstream window starts inside the source/entry region")
    if hi >= z_max - 2.0:
        raise ValueError("downstream window reaches the join/return region")
    return lo, hi


def apply_downstream(z, r, psi, d):
    """Add the window to one meridian. Exact inverse of the additive model used by solve_h_amp."""
    wv = math.sin(psi) ** d["pow"]
    wh = math.cos(psi) ** d["pow"]
    amp = d["v_amp_mm"] * wv + d["h_amp_mm"] * wh
    if amp == 0.0:
        return r
    lo = d["z_centre_mm"] - 0.5 * d["width_mm"]
    s = (np.asarray(z, dtype=float) - lo) / d["width_mm"]
    return r + amp * _bump(s)


def forward_row(params: dict, join_deg: float, entry: dict | None, slot: dict | None, psi: float,
                downstream: dict | None = None):
    z, r, info = prior.forward_row(params, join_deg, entry, slot, psi)
    if downstream:
        entry_end = float((entry or {}).get("length_mm", 0.0))
        _window_span(downstream, float(z[-1]), entry_end)
        r = apply_downstream(z, r, psi, downstream)
        if not np.isfinite(r).all() or np.any(r <= 0.0):
            raise ValueError("downstream window produced a non-positive radius")
        info["downstream"] = {k: downstream[k] for k in DOWNSTREAM_KEYS}
    return z, r, info


def build_rows(spec: dict, r0: float):
    """Resolve every row (forward + explicit return), v2-identical when ``downstream`` is inactive."""
    d = downstream_block(spec)
    if d is None:
        return prior.build_rows(spec, r0)
    if (spec.get("return") or {}).get("native"):
        raise ValueError("v4 downstream construction requires an explicit return join")
    n_phi = int(spec.get("n_phi", 49))
    n_core = int(spec.get("n_core", 140))
    n_ret = int(spec.get("n_ret", 40))
    gamma = float(spec.get("station_gamma", 1.35))
    join_deg = float(spec.get("join_deg", 72.0))
    laws = spec["laws"]
    ret = spec.get("return") or {}
    psis = np.linspace(0.0, 0.5 * math.pi, n_phi)
    fw = []
    for psi in psis:
        p = prior.row_params(laws, float(psi), r0)
        z, r, info = forward_row(p, join_deg, spec.get("entry"), spec.get("slot"), float(psi), d)
        fw.append((z, r, info, p))
    if spec.get("front_plane"):
        zt = float(np.max([f[0][-1] for f in fw])) if spec["front_plane"] == "max" else float(spec["front_plane"])
        new = []
        for z, r, info, p in fw:
            lam = zt / z[-1]
            s = z / z[-1]
            z2 = z * (1.0 + (lam - 1.0) * prior._S(s))
            if not np.all(np.diff(z2) > 0):
                raise ValueError("front-plane stretch reverses the axial order")
            info["front_plane_stretch"] = float(lam)
            new.append((z2, r, info, p))
        fw = new
    rows, info_rows = [], []
    u_core = np.linspace(0.0, 1.0, n_core + 1) ** gamma
    for psi, (z, r, info, p) in zip(psis, fw):
        a = prior._arc(z, r)
        zc = np.interp(u_core * a[-1], a, z)
        rc = np.interp(u_core * a[-1], a, r)
        th = prior._wall_angle(z, r)
        dth = np.gradient(np.radians(th), a)
        kap0 = float(np.mean(dth[-15:]))
        rho = float(prior.angular_law(ret.get("rho_mm", 30.0), np.array([psi]))[0])
        end = float(ret.get("end_deg", 200.0))
        zr, rr, thr = prior.return_arc(z[-1], r[-1], float(th[-1]), kap0, rho, end, float(ret.get("blend_mm", 12.0)))
        ar = prior._arc(zr, rr)
        u_ret = np.linspace(0.0, 1.0, n_ret + 1)[1:]
        x = np.concatenate((zc, np.interp(u_ret * ar[-1], ar, zr)))
        y = np.concatenate((rc, np.interp(u_ret * ar[-1], ar, rr)))
        rows.append((x, y))
        info_rows.append(dict(info, psi_deg=float(math.degrees(psi)), join_z_mm=float(z[-1]),
                              join_r_mm=float(r[-1]), rho_mm=rho, rosse={k: round(v, 6) for k, v in p.items()},
                              lip_depth_mm=float(np.max(zr) - zr[-1]),
                              dense_forward=(z, r)))
    return rows, psis, info_rows, n_core + n_ret


def section_radii(rows, psis, z_mm):
    """Constant-z section: interpolated radius of every meridian at ``z_mm``; NaN where a row does not reach it."""
    out = np.full(len(rows), np.nan)
    for i, (z, r) in enumerate(rows):
        if z[0] <= z_mm <= z[-1]:
            out[i] = float(np.interp(z_mm, z, r))
    return out


def section_area(psis, radii):
    """Section area of a quarter row set (0..90 deg), 4 x trapezoid in mmm^2.

    Same convention as the program builder (``4 * 0.5 * trapz(r^2, psi)``), so realised descriptors agree.
    """
    if not np.all(np.isfinite(radii)):
        raise ValueError("incomplete section")
    return float(4.0 * 0.5 * np.trapezoid(np.asarray(radii, dtype=float) ** 2, np.asarray(psis, dtype=float)))


def solve_h_amp(spec: dict, r0: float, h_bounds=(-80.0, 0.0)):
    """Resolve ``h_amp_mm`` for the commanded ``cv`` by the exact quadratic; returns (h, audit dict).

    A(h) = 2 * integral (r_i + h c_i)^2 dpsi with c_i = |cos psi_i|^pow * bump(z_c). The function is quadratic in h,
    so the requested area is reached exactly when a root lies in ``h_bounds``; otherwise AreaTargetUnreachable.
    """
    d = downstream_block(spec)
    if d is None or d["v_amp_mm"] <= 0.0:
        raise ValueError("area compensation requires an active downstream block with v_amp_mm > 0")
    zc = d["z_centre_mm"]
    zero = copy.deepcopy(spec)
    zero.pop("downstream", None)  # no window at all: the unpinned body
    prow_v, psis, _, _ = build_rows(copy.deepcopy(spec), r0)
    prow_0, _, _, _ = build_rows(zero, r0)
    r_v = section_radii(prow_v, psis, zc)
    r_0 = section_radii(prow_0, psis, zc)
    a_v = section_area(psis, r_v)
    a_0 = section_area(psis, r_0)
    target = a_v + d["cv"] * (a_0 - a_v)
    c = np.abs(np.cos(psis)) ** d["pow"]  # bump(zc) = 1 by construction
    qa = 2.0 * float(np.trapezoid(c ** 2, psis))
    qb = 2.0 * float(np.trapezoid(2.0 * r_v * c, psis))
    qc = a_v - target
    lo, hi = float(h_bounds[0]), float(h_bounds[1])

    def A(h):
        return qa * h * h + qb * h + qc

    roots = []
    if abs(qa) < 1e-15:
        if abs(qb) > 1e-15:
            roots = [-qc / qb]
    else:
        disc = qb * qb - 4.0 * qa * qc
        if disc >= 0.0:
            sq = math.sqrt(disc)
            roots = [(-qb + sq) / (2.0 * qa), (-qb - sq) / (2.0 * qa)]
    feasible = [x for x in roots if lo - 1e-12 <= x <= hi + 1e-12]
    audit = {"cv": d["cv"], "area_v_only_mm2": a_v, "area_unpinned_mm2": a_0, "area_target_mm2": target,
             "quadratic": {"a": qa, "b": qb, "c": qc}, "bracket": [lo, hi], "roots": roots}
    if not feasible:
        raise AreaTargetUnreachable(
            f"no h_amp root in [{lo}, {hi}] reaches the requested area ratio; attainable "
            f"A(h) range [{min(A(lo), A(hi)), max(A(lo), A(hi))}] mm^2, target {target} mm^2")
    h = min(feasible, key=abs)
    # one Newton refinement on the REALISED section (absorbs arc-length resampling interpolation error)
    probe = copy.deepcopy(spec)
    probe["downstream"] = dict(d, h_amp_mm=float(h))
    try:
        rows_p, _, _, _ = build_rows(copy.deepcopy(probe), r0)
        a_p = section_area(psis, section_radii(rows_p, psis, zc))
        slope = 2.0 * qa * h + qb
        if abs(slope) > 1e-9:
            h_new = h + (target - a_p) / slope
            if lo - 1e-12 <= h_new <= hi + 1e-12 and abs(h_new - h) <= 1.0:
                h = float(h_new)
                audit["newton_step_mm"] = float(h_new - float(min(feasible, key=abs)))
    except ValueError:
        pass
    audit["h_amp_mm"] = float(h)
    audit["area_ratio_vs_unpinned"] = float(target / a_0)
    return float(h), audit


def verify_compensation(spec: dict, r0: float, tol: float = 1e-6):
    """Rebuild with the stored h_amp and check the realised section area against the commanded target."""
    d = downstream_block(spec)
    if d is None:
        raise ValueError("no downstream block")
    rows, psis, _, _ = build_rows(copy.deepcopy(spec), r0)
    area = section_area(psis, section_radii(rows, psis, d["z_centre_mm"]))
    zero = copy.deepcopy(spec)
    zero.pop("downstream", None)
    rows0, _, _, _ = build_rows(zero, r0)
    area0 = section_area(psis, section_radii(rows0, psis, d["z_centre_mm"]))
    free = copy.deepcopy(spec)
    free["downstream"] = dict(d, h_amp_mm=0.0)
    rowsf, _, _, _ = build_rows(free, r0)
    areaf = section_area(psis, section_radii(rowsf, psis, d["z_centre_mm"]))
    target = areaf + d["cv"] * (area0 - areaf)
    ok = abs(area - target) <= tol * max(1.0, target)
    return {"area_mm2": area, "area_unpinned_mm2": area0, "area_v_only_mm2": areaf, "area_target_mm2": target,
            "ratio_vs_unpinned": area / area0, "ok": bool(ok)}
