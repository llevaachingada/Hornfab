"""V5d: the V5 true-waist kernel with SHAPE guards turned into DIAGNOSTICS (senior direction 2026-12-01).

Byte-for-byte the V5 construction (``_directional_throat_v5``) except: intentional X-shaped, hourglass and
non-convex sections are allowed. The V5 shape refusals (second neck, transition crest, non-monotone recovery,
parent neck deeper than the commanded waist, crest/shoulder section reversal, lobe entering the shoulder) are
recorded in ``TrueWaist.diagnostics`` instead of raised, and the crest window is no longer truncated at the
parent's lobe station (``z_wend = z_rec``; the lobe station is reported). Physical-validity refusals are kept:
knob set/finiteness/ranges, axial station order, waist inside the source or past the mouth join, crest arc
outside its polar domain, insufficient shoulder span for the finite arc, non-positive radius. Separate identity
from V5/V5g; the V5 file and digests are untouched. Original V5 docstring follows.

Experimental V5 directional throat: true axial waist, parent-relative depth, per-station crest.

Original hypothesis (2026-11-30), not a Bezzola/ATH reproduction. Motivation, derivation and
evidence: docs/research/typologies/rx_freestanding_2026-11-28/12_TRUE_WAIST_V5_2026-11-30.md.

V4 transported ONE reference-station displacement along z onto a parent that already has its own
H neck, so the commanded waist was not the realized minimum (E6 s56: commanded 14.1 @ 58 mm,
realized 10.69 @ 40.1 mm). V5 designs the H meridian and the crest section per station:

    r(z, phi) = r_p + D(z) S0(phi) + w(z) [T(z, phi) - r_p - D(z) S0(phi)] + w(z) (diag Q + v V)
    D(z) = L(z) - r_p(z, 0),   S0(phi) = 1 - smootherstep(phi / phi_s),   T(z, 0) = L(z)

- ``L(z)``: the new H meridian: C2 quintic Hermite descent from the parent at ``z_on`` to the
  waist value ``a = (1 - depth) * r_ctrl`` (r_ctrl = the parent's own upstream H neck radius if it
  has one, else r_p(z_w, 0)) with r' = r'' = 0 at ``z_w``, a flat hold to
  ``z_h`` and a C2 quintic recovery to the parent at ``z_rec`` (parent-relative depth).
- At phi = 0 the bracket vanishes (T = L, S0 = 1), so the realized H meridian is EXACTLY L(z) for
  any w: the realized minimum IS the commanded waist. L is checked monotone into/out of the waist
  and its global minimum must be ``a`` (a parent neck deeper than ``a`` is a refusal). The H
  displacement D may be outward upstream of the waist (it fills a parent neck that sits upstream
  of a downstream waist); that is a deliberate, recorded property, not a V-side change.
- ``w(z)``: C2 smootherstep rise on [z_on, z_w], 1 on [z_w, z_h], fall on [z_h, z_wend]
  (z_wend = min(z_rec, first station where the parent section stops rising on [0, phi_s])); it only
  controls how much of the rounded crest section develops (w = 1: the section IS T).
- ``T(z, phi)``: at EVERY station, the exact circle of radius ``R(z) = R (L(z) / a) ** gamma``
  (variable fillet; exactly ``R`` on the waist hold; gamma 0 = constant radius, 1 = self-similar
  with constant polar arc support, > 1 = crest softens faster than the bore opens) tangent at L(z)
  (35 deg in circle coordinates, as V4) joined by a C2 quintic to the parent section *at that
  station* at the shoulder ``phi_s``. Measured 2026-11-30: the E6 parent ridge is near-cusp
  (transverse radius ~0.4 mm at z 43), so rounding needs flank fill; a separable
  ``D(z) * S(phi)`` with monotone S cannot express it (the first V5 draft refused at its seed).
- Diagonal and V relief as V4 (diagonal gated beyond the waist arc; V outward only, owner D-1).
- Axial coordinates are fractions of the core depth (source end -> shortest forward meridian), so
  the same knob means the same relative station on another parent.
"""
from __future__ import annotations

import math

import numpy as np
from scipy.interpolate import CubicSpline

KEYS = ("g_dt5_depth_frac", "g_dt5_waist_u", "g_dt5_onset_frac", "g_dt5_hold_u",
        "g_dt5_recovery_frac", "g_dt5_crest_radius_mm", "g_dt5_shoulder_deg",
        "g_dt5_diagonal_mm", "g_dt5_v_relief_mm", "g_dt5_crest_growth")
BETA = math.radians(35.0)          # circle-coordinate half arc, as V4


def smooth(t):
    t = np.clip(t, 0.0, 1.0)
    return t ** 3 * (10.0 - 15.0 * t + 6.0 * t * t)


def _quintic_coeffs(h, y0, d0, dd0, y1, d1, dd1):
    """Bernstein control values of the quintic Hermite on [0, 1] with physical span ``h``."""
    p0 = y0
    p1 = y0 + h * d0 / 5.0
    p2 = y0 + 2 * h * d0 / 5.0 + h * h * dd0 / 20.0
    p5 = y1
    p4 = y1 - h * d1 / 5.0
    p3 = y1 - 2 * h * d1 / 5.0 + h * h * dd1 / 20.0
    return np.array([p0, p1, p2, p3, p4, p5], dtype=float)


def _bern(c, t, nu=0):
    """Value / derivative (w.r.t. t) of a Bernstein polynomial."""
    c = np.asarray(c, dtype=float)
    for _ in range(nu):
        c = (c.size - 1) * np.diff(c)
    n = c.size - 1
    t = np.asarray(t, dtype=float)
    u = 1.0 - t
    out = np.zeros_like(t, dtype=float)
    for k in range(n + 1):
        out = out + math.comb(n, k) * c[k] * u ** (n - k) * t ** k
    return out


class _Hermite:
    """C2 quintic between (x0, y0, y0', y0'') and (x1, y1, y1', y1'')."""

    def __init__(self, x0, x1, a0, a1):
        self.x0, self.h = float(x0), float(x1) - float(x0)
        if not self.h > 0:
            raise ValueError("empty Hermite span")
        self.c = _quintic_coeffs(self.h, *a0, *a1)

    def __call__(self, x, nu=0):
        t = (np.asarray(x, dtype=float) - self.x0) / self.h
        return _bern(self.c, t, nu) / self.h ** nu


def circle(phi, a, R):
    """Polar radius (and phi-derivatives) of the circle of radius R tangent to r = a at phi = 0."""
    c = a + R
    p = np.asarray(phi, dtype=float)
    q = R * R - c * c * np.sin(p) ** 2
    if np.any(q <= 0):
        raise ValueError("crest arc outside its visible polar domain")
    r = (c * c - R * R) / (c * np.cos(p) + np.sqrt(q))
    den = r - c * np.cos(p)
    d = -c * r * np.sin(p) / den
    dd = -(d * d + 2 * c * np.sin(p) * d + c * np.cos(p) * r) / den
    return r, d, dd


def arc_phi(a, R):
    return np.arctan2(R * math.sin(BETA), np.asarray(a, dtype=float) + R * (1.0 - math.cos(BETA)))


class TrueWaist:
    """Continuous V5 field; no dependence on output grid or BEM mesh."""

    N_TABLE = 801
    #: A parent section that falls by less than this on [0, phi_s] is "near round", not a lobe
    #: (FAV-001 near-round throat: 0.3 mm). Real damage is caught by the realized-section checks.
    LOBE_TOL_MM = 0.25

    def __init__(self, parent_phi, info, knobs, source_end):
        if set(knobs) != set(KEYS):
            raise ValueError("exact V5 scalar knob set required")
        k = {key: float(knobs[key]) for key in KEYS}
        if not all(np.isfinite(list(k.values()))):
            raise ValueError("nonfinite knobs")
        (self.depth_frac, self.waist_u, self.onset_frac, self.hold_u, self.recovery_frac,
         self.R, shoulder_deg, self.diag, self.v, self.gamma) = [k[key] for key in KEYS]
        if not 0.0 <= self.gamma <= 3.0:
            raise ValueError("invalid V5 crest growth exponent")
        if not (0.0 < self.depth_frac < 0.6 and 0.0 < self.waist_u < 0.9 and 0.0 <= self.onset_frac <= 1.0
                and 0.0 <= self.hold_u < 0.5 and 0.0 < self.recovery_frac < 1.0):
            raise ValueError("invalid V5 axial/depth fractions")
        if not (3.175 <= self.R <= 20.0 and 10.0 <= shoulder_deg <= 44.0
                and abs(self.diag) <= 5.0 and 0.0 <= self.v <= 5.0):
            raise ValueError("invalid V5 crest radius, shoulder or relief")
        self.phi_s = math.radians(shoulder_deg)
        self.parent_phi = np.asarray(parent_phi, dtype=float)
        if abs(self.parent_phi[0]) > 1e-12:
            raise ValueError("V5 expects the H crest meridian at phi = 0")
        self.source_end = float(source_end)
        self.core_end = min(float(row["dense_forward"][0][-1]) for row in info)
        span = self.core_end - self.source_end
        zf, rf = (np.asarray(v, dtype=float) for v in info[0]["dense_forward"])
        keep = np.concatenate([[True], np.diff(zf) > 1e-9])
        self.pH = CubicSpline(zf[keep], rf[keep])            # parent H meridian r_p(z, 0)
        # waist_u = CENTRE of the flat waist plateau (decouples location from hold length: the
        # appended-hold form had a 0.96 location/length column correlation, 2026-11-30 audit).
        self.z_c = self.source_end + self.waist_u * span
        self.z_w = self.z_c - 0.5 * self.hold_u * span
        if not self.z_w > self.source_end + 1.0:
            raise ValueError("waist plateau starts inside the source")
        # Onset = fraction of the run-in to the CONTROLLING neck: the parent's own H minimum
        # upstream of the waist if it has an interior one (E6: z ~ 30 mm), else the waist itself.
        # 0 -> onset at the source end, 1 -> onset at the anchor (no run-in beyond it).
        zz = np.linspace(self.source_end, self.z_w, 1201)
        hz = np.asarray(self.pH(zz), dtype=float)
        i_pn = int(np.argmin(hz))
        self.z_anchor = float(zz[i_pn]) if 0 < i_pn < zz.size - 1 else self.z_w
        self.z_on = self.source_end + self.onset_frac * (self.z_anchor - self.source_end) * 0.999
        self.z_h = self.z_c + 0.5 * self.hold_u * span
        if not self.z_h < self.core_end - 1.0:
            raise ValueError("waist hold reaches the mouth join")
        self.z_rec = self.z_h + self.recovery_frac * (self.core_end - self.z_h)
        if not (self.source_end <= self.z_on < self.z_w and self.z_rec < self.core_end):
            raise ValueError("V5 axial stations out of order")
        # Parent-relative depth against the CONTROLLING H radius: the parent's own upstream neck if
        # it has one (otherwise the parent H radius at the waist station).
        self.r_ctrl = float(self.pH(self.z_anchor))
        self.a = (1.0 - self.depth_frac) * self.r_ctrl
        pa = tuple(float(self.pH(self.z_on, i)) for i in range(3))
        pb = tuple(float(self.pH(self.z_rec, i)) for i in range(3))
        self.desc = _Hermite(self.z_on, self.z_w, pa, (self.a, 0.0, 0.0))
        self.rec = _Hermite(self.z_h, self.z_rec, (self.a, 0.0, 0.0), pb)
        self.arc_w = float(arc_phi(self.a, self.R))
        if not self.arc_w + math.radians(3.0) < self.phi_s:
            raise ValueError("insufficient shoulder span for finite crest arc")
        # Parent section value and phi-derivatives at the shoulder, tabulated along z.
        self.zt = np.linspace(self.source_end, self.core_end, self.N_TABLE)
        cols = [np.asarray(r["dense_forward"], dtype=float) for r in info]
        sec = np.array([np.interp(self.zt, c[0], c[1]) for c in cols])      # (n_phi, n_z)
        spl = CubicSpline(self.parent_phi, sec, axis=0, bc_type="clamped")
        self.ptab = np.stack([spl(self.phi_s, nu=i) for i in range(3)], axis=1)
        self._psec = spl
        # Rounding must finish before the first station (downstream of the waist) where the PARENT
        # section stops rising on [0, phi_s] (E6: its +45 deg lobe peaks inside the shoulder past
        # z ~ 110 mm); a C2 shoulder join cannot be monotone there. The H recovery is unaffected.
        ps0 = np.linspace(0.0, self.phi_s, 61)
        pg0 = spl(ps0)                                            # (61, n_table)
        falling = (pg0[-1] < pg0.max(axis=0) - self.LOBE_TOL_MM) & (self.zt > self.z_w)
        self.z_lobe = float(self.zt[np.argmax(falling)]) if falling.any() else self.core_end
        self.z_wend = min(self.z_rec, self.z_lobe)
        self.diagnostics = []
        if self.z_wend - self.z_h < 5.0:
            self.diagnostics.append(f"lobe_enters_shoulder z_lobe={self.z_lobe:.1f}")
        self.z_wend = self.z_rec
        # True-waist checks on the REALIZED H meridian (refusals, never clipping).
        zall = np.linspace(self.source_end, self.core_end, 2401)
        rH = self.r_h(zall)
        dz = np.diff(rH)
        m_desc = (zall[1:] > self.z_on) & (zall[1:] <= self.z_w)
        m_rec = (zall[1:] > self.z_h) & (zall[1:] <= self.z_rec)
        # Into the waist: no interior local MINIMUM (a double neck) and a bounded transition
        # crest where the descent leaves a rising parent (even a flaring parent leaves its 2 deg
        # source cone with positive slope, so strict monotonicity would forbid every parent).
        seg = rH[(zall >= self.z_on) & (zall <= self.z_w)]
        ds = np.diff(seg)
        sign_up = ds > 1e-9
        if np.any(sign_up[1:] & ~sign_up[:-1] & (ds[:-1] < -1e-9)):
            self.diagnostics.append("second_neck_before_waist")
        rise = float(np.max(seg) - seg[0])
        if rise > min(1.0, 0.25 * max(seg[0] - self.a, 0.0)) + 1e-9:
            self.diagnostics.append(f"transition_crest {rise:.2f} mm")
        up = self.source_end <= zall
        pre = rH[up & (zall <= self.z_w)]
        if np.min(pre[:-1]) < self.a - 1e-6:
            self.diagnostics.append("parent_neck_upstream_deeper")
        if np.any(dz[m_rec] < -1e-9):
            self.diagnostics.append("nonmonotone_recovery")
        if np.min(rH) < self.a - 1e-6:
            zmin = float(zall[int(np.argmin(rH))])
            self.diagnostics.append(f"parent_neck_deeper z={zmin:.1f}")
        # REALIZED section validity across the window: positive and non-decreasing from the crest
        # to the shoulder (the raw target may overshoot where w is small; the surface may not).
        ps = np.linspace(0.0, self.phi_s, 121)
        pgrid = self._psec(ps)                                    # (n_ps, n_table)
        for z in np.linspace(self.z_on, self.z_wend, 49):
            rp = np.array([np.interp(z, self.zt, row) for row in pgrid])
            t = self._target(np.full_like(ps, z), ps)
            base = rp + float(self.D(np.array([z]))[0]) * self.S0(ps)
            real = base + float(self.w(z)) * (t - base)
            # A reversal the PARENT already has (E6's diagonal lobe peaks before 36 deg past
            # z ~115 mm) is not introduced by V5; only a new or deeper reversal is refused.
            dp, dr = np.diff(rp), np.diff(real)
            new_rev = np.any((dp >= 0.0) & (dr < -1e-4))          # reversal where parent rises
            deeper = np.sum(np.minimum(dr, 0.0)) < np.sum(np.minimum(dp, 0.0)) - 0.05
            if np.min(real) <= 0:
                raise ValueError(f"non-positive section radius at z={z:.1f} mm")
            if new_rev or deeper:
                self.diagnostics.append(f"section_reversal z={z:.1f} new={bool(new_rev)} deeper={bool(deeper)}")

    # ---- axial
    def L(self, z):
        z = np.asarray(z, dtype=float)
        out = np.asarray(self.pH(z), dtype=float).copy()
        m1 = (z >= self.z_on) & (z < self.z_w)
        m2 = (z >= self.z_w) & (z <= self.z_h)
        m3 = (z > self.z_h) & (z <= self.z_rec)
        out[m1] = self.desc(z[m1])
        out[m2] = self.a
        out[m3] = self.rec(z[m3])
        return out

    def w(self, z):
        z = np.asarray(z, dtype=float)
        return (smooth((z - self.z_on) / (self.z_w - self.z_on))
                * smooth((self.z_wend - z) / (self.z_wend - self.z_h)))

    def r_h(self, z):
        """Realized H meridian of the modified surface (exactly L by construction)."""
        return self.L(z)

    def D(self, z):
        return self.L(z) - np.asarray(self.pH(z), dtype=float)

    def S0(self, phi):
        return 1.0 - smooth(np.abs(np.asarray(phi, dtype=float)) / self.phi_s)

    # ---- section
    def _target(self, z, phi):
        z = np.asarray(z, dtype=float)
        p = np.asarray(phi, dtype=float)
        a = self.L(z)
        Rz = self.R * (a / self.a) ** self.gamma  # variable fillet: exact R on [z_w, z_h]
        ap = arc_phi(a, Rz)
        arc = circle(np.minimum(p, ap), a, Rz)[0]
        e0, e1, e2 = circle(ap, a, Rz)
        s0, s1, s2 = (np.interp(z, self.zt, self.ptab[:, i]) for i in range(3))
        h = self.phi_s - ap
        t = np.clip((p - ap) / h, 0.0, 1.0)
        p0 = e0
        p1 = e0 + h * e1 / 5.0
        p2 = e0 + 2 * h * e1 / 5.0 + h * h * e2 / 20.0
        p5 = s0
        p4 = s0 - h * s1 / 5.0
        p3 = s0 - 2 * h * s1 / 5.0 + h * h * s2 / 20.0
        u = 1.0 - t
        blend = (p0 * u ** 5 + 5 * p1 * u ** 4 * t + 10 * p2 * u ** 3 * t * t + 10 * p3 * u * u * t ** 3
                 + 5 * p4 * u * t ** 4 + p5 * t ** 5)
        return np.where(p <= ap, arc, blend)

    def Q(self, phi):
        p = np.asarray(phi, dtype=float)
        return np.sin(2 * p) ** 4 * smooth((p - self.arc_w) / (self.phi_s - self.arc_w))

    def V(self, phi):
        return smooth((np.asarray(phi, dtype=float) - math.pi / 4) / (math.pi / 4))

    def modify(self, z, r, phi):
        z = np.asarray(z, dtype=float)
        r = np.asarray(r, dtype=float)
        wz = self.w(z)
        rel = self.diag * float(self.Q(phi)) + self.v * float(self.V(phi))
        out = r.copy()
        if float(phi) < self.phi_s:
            base = r + self.D(z) * float(self.S0(phi))
            out = base.copy()
            act = wz > 0
            if np.any(act):
                tz = self._target(z[act], np.full(int(act.sum()), float(phi)))
                out[act] = base[act] + wz[act] * (tz - base[act])
        return out + wz * rel

    def descriptors(self):
        return dict(
            waist_z_mm=self.z_w, waist_center_z_mm=self.z_c, waist_radius_mm=self.a, waist_u=self.waist_u,
            parent_h_radius_at_waist_mm=float(self.pH(self.z_w)), controlling_h_radius_mm=self.r_ctrl,
            controlling_neck_z_mm=self.z_anchor, depth_frac=self.depth_frac,
            constriction_mm=float(self.pH(self.z_w)) - self.a, onset_z_mm=self.z_on,
            hold_end_z_mm=self.z_h, recovery_end_z_mm=self.z_rec, rounding_end_z_mm=self.z_wend,
            parent_lobe_z_mm=self.z_lobe,
            core_span_mm=self.core_end - self.source_end, crest_radius_mm=self.R, crest_growth=self.gamma,
            crest_exact_span_mm=[self.z_w, self.z_h], crest_arc_half_angle_deg=math.degrees(BETA),
            crest_polar_support_deg=math.degrees(self.arc_w), shoulder_deg=math.degrees(self.phi_s),
            shoulder_arc_mm=self.a * self.phi_s, diagonal_mm=self.diag, v_relief_mm=self.v,
            shape_diagnostics=list(self.diagnostics))
