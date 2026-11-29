"""Directional-sculpt v2 kernel: continuous per-azimuth R-OSSE meridians + an independent rounded return.

LABELED HYPOTHESIS-SHAPE EXPERIMENT (owner brief 2026-11-28, `docs/research/typologies/rx_freestanding_2026-11-28/`).
No published name is claimed; AudioHorn RX/X and ATH ST260-BLD are references, not reproduced products.

Construction order (brief s4 Track A, "physical interface -> continuous forward wall -> return -> shell"):

1. **Angular laws.** Every R-OSSE parameter P in {R, a, a0, k, q, r, m, b} is a smooth, mirror-symmetric
   function of the row azimuth psi (0 = H, 90 deg = V)::

       P(psi) = cos-series through 5 independent anchors at psi = 0, 22.5, 45, 67.5, 90 deg
                (exact interpolation by sum_{k=0..4} c_k cos(2 k psi); so H, V and both diagonals are set
                 independently)
              | superellipse radius (R only): (|cos psi / A|^n + |sin psi / B|^n)^(-1/n)
              - pinch * cos(psi)^pow  (axis "h")  or  - pinch * sin(psi)^pow  (axis "v")   [BLD form]
              + sum of mirrored Gaussian lobes  amp * exp(-d^2 / 2 w^2)   [longitudinal crests/valleys]

   Because a(psi), a0(psi), k(psi), q(psi) shape the WHOLE meridian, a lobe or pinch acts through the body to
   the mouth: there is no compact window and no fixed downstream parent.
2. **Forward wall.** Each row is the pinned mesher's own R-OSSE main curve
   (``hornlab_mesher.profile_formulas.calculate_rosse_curve``), truncated where its wall angle first reaches
   ``join_deg`` (the roll-on station). All rows share the parameter ``u = t / t_join(psi)``.
3. **Optional driver match** (``entry``): a C2 quintic Hermite in z on [0, z_m] from the round source
   (r0, tan(entry_deg), zero curvature) to the native row's (r, r', r'') at z_m. The native signed tangent is
   kept downstream of z_m; ``entry: null`` keeps the native tangent (reference lane).
4. **Optional corrected slot** (``slot``): flare-onset delay r = cone(z) + e(m(z)) with the corrected monotone
   map :func:`slot_map_v2` (tends to the identity as D -> 0; D below 1e-9 mm snaps to exactly 0).
5. **Optional front plane** (``front_plane``): a smooth per-row axial stretch (quintic in z / z_join, zero at the
   throat) so every row's roll-on station lands at the same z: a planar front face like a free-standing product.
6. **Return**: from each row's roll-on point a G2 curvature blend (core curvature -> 1/rho over ``blend_mm``)
   then a circular arc of radius rho(psi) until the wall tangent reaches ``end_deg`` (180 = pointing straight
   back). This is the free-standing rounded termination; it is built independently of the core so matched
   termination tests keep the pre-return wall identical.

Shell, symmetry-plane cleanup and the mesh are the repo's existing ``grid._build_rows_grid`` /
``grid.grid_outer_points`` / ``mesh.grid_build`` path. This module is NOT registered in any dispatch list
(digest policy blocker, see the evidence README); it has its own schema string and digest.
"""
from __future__ import annotations

import hashlib
import math
from pathlib import Path

import numpy as np

SCHEMA = "directional-sculpt-v2"
ANCHORS_DEG = (0.0, 22.5, 45.0, 67.5, 90.0)
ROSSE_KEYS = ("R", "a", "a0", "k", "q", "r", "m", "b")
_DENSE = 6001
_SLOT_EPS_MM = 1e-9


def implementation_digest() -> str:
    return hashlib.sha256(Path(__file__).read_bytes()).hexdigest()


# ----------------------------------------------------------------------------- angular laws
_A = np.array([[math.cos(2 * k * math.radians(p)) for k in range(5)] for p in ANCHORS_DEG])


def _mirror_dist(psi, c):
    """Angular distance from psi to the lobe centre c and its mirror images about 0 and 90 deg."""
    cands = np.stack([psi - c, psi + c, psi - (math.pi - c), psi + (math.pi - c) - 2 * math.pi,
                      psi - (math.pi + c)])
    return np.min(np.abs(cands), axis=0)


def angular_law(spec, psi):
    """Evaluate one parameter's law at azimuths ``psi`` (rad). ``spec`` is a number or a mapping."""
    psi = np.asarray(psi, dtype=float)
    if isinstance(spec, (int, float)) and not isinstance(spec, bool):
        return np.full_like(psi, float(spec))
    if not isinstance(spec, dict):
        raise ValueError(f"angular law must be a number or a mapping, got {spec!r}")
    unknown = set(spec) - {"anchors", "superellipse", "pinch", "lobes", "value"}
    if unknown:
        raise ValueError(f"unknown angular-law keys {sorted(unknown)}")
    if "anchors" in spec:
        v = np.asarray(spec["anchors"], dtype=float)
        if v.shape != (5,):
            raise ValueError("anchors need 5 values at psi = 0, 22.5, 45, 67.5, 90 deg")
        c = np.linalg.solve(_A, v)
        out = sum(c[k] * np.cos(2 * k * psi) for k in range(5))
    elif "superellipse" in spec:
        se = spec["superellipse"]
        A, B, n = float(se["a"]), float(se["b"]), float(se["n"])
        out = (np.abs(np.cos(psi) / A) ** n + np.abs(np.sin(psi) / B) ** n) ** (-1.0 / n)
    elif "value" in spec:
        out = np.full_like(psi, float(spec["value"]))
    else:
        raise ValueError("angular law needs anchors, superellipse or value")
    pin = spec.get("pinch")
    if pin:
        amp, pw, axis = float(pin["amp"]), float(pin.get("pow", 4.0)), pin.get("axis", "h")
        base = np.abs(np.cos(psi)) if axis == "h" else np.abs(np.sin(psi))
        out = out - amp * base ** pw
    for lobe in spec.get("lobes") or []:
        c = math.radians(float(lobe["psi_deg"]))
        w = math.radians(float(lobe["width_deg"]))
        out = out + float(lobe["amp"]) * np.exp(-0.5 * (_mirror_dist(psi, c) / w) ** 2)
    return out


def row_params(laws: dict, psi: float, r0: float) -> dict:
    p = {"r0": float(r0)}
    for key in ROSSE_KEYS:
        if key not in laws:
            raise ValueError(f"missing R-OSSE law {key}")
        p[key] = float(angular_law(laws[key], np.array([psi]))[0])
    return p


# ----------------------------------------------------------------------------- corrected slot (v2)
def _S(t):
    t = np.clip(t, 0.0, 1.0)
    return t ** 3 * (10.0 - 15.0 * t + 6.0 * t * t)


def _G(t):
    """Integral of S from 0 to t on [0, 1]."""
    t = np.clip(t, 0.0, 1.0)
    return t ** 4 * (2.5 - 3.0 * t + t * t)


def canonical_depth(d: float) -> float:
    d = float(d)
    if not math.isfinite(d) or d < 0.0:
        raise ValueError(f"slot depth must be finite and >= 0, got {d!r}")
    return 0.0 if d < _SLOT_EPS_MM else d


def slot_map_v2(z, D: float, R: float, k: float = 1.0):
    """Monotone C1 (C2 at the onset) delayed coordinate; identity when D == 0 and -> identity as D -> 0.

    a = min(k D, (R - D) / 2); m = 0 (z <= D); m = a G((z-D)/a) on the onset ramp (m' = S rises 0 -> 1);
    m = x - a/2 + (D + a/2) S((x - a)/(R - D - a)) after it (x = z - D); m = z from R on.
    """
    z = np.asarray(z, dtype=float)
    D = canonical_depth(D)
    if D == 0.0:
        return z.copy()
    if not R > D:
        raise ValueError(f"slot recovery {R} must exceed depth {D}")
    a = min(k * D, 0.5 * (R - D))
    x = z - D
    ramp = a * _G(x / a)
    tail = x - 0.5 * a + (D + 0.5 * a) * _S((x - a) / (R - D - a))
    m = np.where(x <= 0.0, 0.0, np.where(x < a, ramp, tail))
    return np.where(z >= R, z, m)


# ----------------------------------------------------------------------------- one meridian
def _rosse_dense(params: dict, n: int = _DENSE):
    from hornlab_mesher.profile_formulas import calculate_rosse_curve
    t = np.linspace(0.0, 1.0, n)
    z, r = calculate_rosse_curve(t, 0.0, dict(params, type="R-OSSE"))
    return t, np.asarray(z, float), np.asarray(r, float)


def _wall_angle(z, r):
    return np.degrees(np.arctan2(np.gradient(r), np.gradient(z)))


def _hermite5(z, z1, f0, d0, s0, f1, d1, s1):
    """Quintic on [0, z1] with value/slope/second derivative at both ends."""
    h = z1
    M = np.array([[1, 0, 0, 0, 0, 0], [0, 1, 0, 0, 0, 0], [0, 0, 2, 0, 0, 0],
                  [1, h, h ** 2, h ** 3, h ** 4, h ** 5],
                  [0, 1, 2 * h, 3 * h ** 2, 4 * h ** 3, 5 * h ** 4],
                  [0, 0, 2, 6 * h, 12 * h ** 2, 20 * h ** 3]], dtype=float)
    c = np.linalg.solve(M, np.array([f0, d0, s0, f1, d1, s1], dtype=float))
    return sum(c[i] * z ** i for i in range(6))


def forward_row(params: dict, join_deg: float, entry: dict | None, slot: dict | None, psi: float):
    """Dense forward wall (z, r) from the source plane to the roll-on station, plus info."""
    t, z, r = _rosse_dense(params)
    if not (np.isfinite(z).all() and np.isfinite(r).all()):
        raise ValueError("non-finite R-OSSE meridian")
    th = _wall_angle(z, r)
    hit = np.where(th >= join_deg)[0]
    if hit.size == 0:
        raise ValueError(f"row psi {math.degrees(psi):.1f}: wall never reaches the join angle {join_deg} deg")
    j = int(hit[0])
    if j < 20 or not np.all(np.diff(z[: j + 1]) > 0.0):
        raise ValueError(f"row psi {math.degrees(psi):.1f}: forward wall is not single-valued before the join")
    z, r = z[: j + 1].copy(), r[: j + 1].copy()
    r0 = float(params["r0"])
    info = {"native_entry_deg": float(math.degrees(math.atan2(r[1] - r[0], z[1] - z[0])))}
    if entry:
        zm = float(entry["length_mm"])
        a_in = math.tan(math.radians(float(entry.get("angle_deg", 2.0))))
        if not 0.0 < zm < 0.5 * z[-1]:
            raise ValueError("entry length must be inside the first half of the forward wall")
        dr = np.gradient(r, z)
        d2 = np.gradient(dr, z)
        f1, d1, s1 = (float(np.interp(zm, z, v)) for v in (r, dr, d2))
        sel = z < zm
        r[sel] = _hermite5(z[sel], zm, r0, a_in, 0.0, f1, d1, s1)
        info["entry_match"] = {"z_mm": zm, "angle_deg": float(entry.get("angle_deg", 2.0))}
    if slot:
        D = canonical_depth(float(slot["depth_h_mm"]) * abs(math.cos(psi)) ** (2 * float(slot.get("pow", 2.0)))
                            + float(slot.get("depth_v_mm", 0.0)) * abs(math.sin(psi)) ** (2 * float(slot.get("pow", 2.0))))
        R = float(slot["recover_mm"])
        if R >= 0.8 * z[-1]:
            raise ValueError("slot recovery reaches the roll-on region")
        a_in = math.tan(math.radians(float((entry or {}).get("angle_deg", 2.0))))
        cone = r0 + z * a_in
        excess = r - cone
        core = z <= R
        m = slot_map_v2(z[core], D, R, float(slot.get("k", 1.0)))
        r[core] = cone[core] + np.interp(m, z, excess)
        info["slot_depth_mm"] = D
    if np.any(r <= 0.0):
        raise ValueError(f"row psi {math.degrees(psi):.1f}: non-positive radius")
    return z, r, info


def return_arc(z0, r0, theta0_deg, kappa0, rho, end_deg, blend_mm, n=4000):
    """G2 return: curvature kappa0 -> 1/rho over blend_mm (quintic in arc length), then the circle,
    until the tangent reaches end_deg. Returns dense (z, r, theta_deg)."""
    k1 = 1.0 / float(rho)
    kappa0 = max(0.0, float(kappa0))
    th0 = math.radians(theta0_deg)
    th_end = math.radians(end_deg)
    turn_blend = blend_mm * (kappa0 + k1) / 2.0
    if turn_blend >= 0.5 * (th_end - th0):
        # a sharply bending core (rapid transition) would let the blend eat the wrap: cap it at half the turn
        blend_mm = 0.5 * (th_end - th0) / ((kappa0 + k1) / 2.0)
        turn_blend = blend_mm * (kappa0 + k1) / 2.0
    s_total = blend_mm + (th_end - th0 - turn_blend) / k1
    s = np.linspace(0.0, s_total, n)
    kap = np.where(s < blend_mm, kappa0 + (k1 - kappa0) * _S(s / blend_mm), k1)
    th = th0 + np.concatenate(([0.0], np.cumsum(0.5 * (kap[1:] + kap[:-1]) * np.diff(s))))
    th = np.minimum(th, th_end)
    dz, dr = np.cos(th), np.sin(th)
    ds = np.diff(s)
    zz = z0 + np.concatenate(([0.0], np.cumsum(0.5 * (dz[1:] + dz[:-1]) * ds)))
    rr = r0 + np.concatenate(([0.0], np.cumsum(0.5 * (dr[1:] + dr[:-1]) * ds)))
    return zz, rr, np.degrees(th)


def _arc(z, r):
    return np.concatenate(([0.0], np.cumsum(np.hypot(np.diff(z), np.diff(r)))))


def build_rows(spec: dict, r0: float):
    """Resolve every row. Returns (rows [(x=z, y=r)] with n_s + 1 shared stations, psis, info)."""
    n_phi = int(spec.get("n_phi", 49))
    n_core = int(spec.get("n_core", 140))
    n_ret = int(spec.get("n_ret", 40))
    gamma = float(spec.get("station_gamma", 1.35))
    join_deg = float(spec.get("join_deg", 72.0))
    laws = spec["laws"]
    ret = spec.get("return") or {}
    psis = np.linspace(0.0, 0.5 * math.pi, n_phi)
    if ret.get("native"):
        # Reference lane: the R-OSSE curve's OWN rollback (ATH free-standing termination), shared t stations.
        rows, info_rows = [], []
        u = np.linspace(0.0, 1.0, n_core + n_ret + 1) ** gamma
        for psi in psis:
            p = row_params(laws, float(psi), r0)
            t, z, r = _rosse_dense(p)
            x, y = np.interp(u, t, z), np.interp(u, t, r)
            f = int(np.argmax(z))
            info_rows.append({"psi_deg": float(math.degrees(psi)), "join_z_mm": float(z[f]), "join_r_mm": float(r[f]),
                              "native_entry_deg": float(math.degrees(math.atan2(r[1] - r[0], z[1] - z[0]))),
                              "rho_mm": None, "rosse": {k: round(v, 6) for k, v in p.items()},
                              "lip_depth_mm": float(z[f] - z[-1]), "dense_forward": (z[: f + 1], r[: f + 1])})
            rows.append((x, y))
        return rows, psis, info_rows, n_core + n_ret
    fw = []
    for psi in psis:
        p = row_params(laws, float(psi), r0)
        z, r, info = forward_row(p, join_deg, spec.get("entry"), spec.get("slot"), float(psi))
        fw.append((z, r, info, p))
    if spec.get("front_plane"):
        zt = float(np.max([f[0][-1] for f in fw])) if spec["front_plane"] == "max" else float(spec["front_plane"])
        new = []
        for z, r, info, p in fw:
            lam = zt / z[-1]
            s = z / z[-1]
            z2 = z * (1.0 + (lam - 1.0) * _S(s))
            if not np.all(np.diff(z2) > 0):
                raise ValueError("front-plane stretch reverses the axial order")
            info["front_plane_stretch"] = float(lam)
            new.append((z2, r, info, p))
        fw = new
    rows, info_rows = [], []
    u_core = np.linspace(0.0, 1.0, n_core + 1) ** gamma
    for psi, (z, r, info, p) in zip(psis, fw):
        a = _arc(z, r)
        zc = np.interp(u_core * a[-1], a, z)
        rc = np.interp(u_core * a[-1], a, r)
        th = _wall_angle(z, r)
        dth = np.gradient(np.radians(th), a)
        kap0 = float(np.mean(dth[-15:]))
        rho = float(angular_law(ret.get("rho_mm", 30.0), np.array([psi]))[0])
        end = float(ret.get("end_deg", 200.0))
        zr, rr, thr = return_arc(z[-1], r[-1], float(th[-1]), kap0, rho, end, float(ret.get("blend_mm", 12.0)))
        ar = _arc(zr, rr)
        u_ret = np.linspace(0.0, 1.0, n_ret + 1)[1:]
        x = np.concatenate((zc, np.interp(u_ret * ar[-1], ar, zr)))
        y = np.concatenate((rc, np.interp(u_ret * ar[-1], ar, rr)))
        rows.append((x, y))
        info_rows.append(dict(info, psi_deg=float(math.degrees(psi)), join_z_mm=float(z[-1]),
                              join_r_mm=float(r[-1]), rho_mm=rho, rosse={k: round(v, 6) for k, v in p.items()},
                              lip_depth_mm=float(np.max(zr) - zr[-1]),
                              dense_forward=(z, r)))
    return rows, psis, info_rows, n_core + n_ret
