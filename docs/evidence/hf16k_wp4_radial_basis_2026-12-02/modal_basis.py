"""WP4 - exact hard-wall circular-duct radial basis for the 36 mm source and the realised waist section.

Eigen-condition J_m'(k R) = 0 (rigid wall). The plane mode is the degenerate n = 0 root (k = 0); the first higher
radial mode is m = 0, n = 1 with J0'(j) = 0 -> j = 3.8317 (a zero of J1).

Computes: eigenvalues and cut-on frequencies, the projection of the WP16 drive profile v(r) = 1 + a J0(2.405 r/R) onto
the unit-norm basis with the disk measure (2/R^2) r dr, the plane and first-HOM shares of the zero-mean part, and the
local cut-ons of the realised waist/mouth sections using their H and V half-widths as circular bounds.

CPU only. Linear acoustics in a rigid circular duct; no solver, no new physics.
"""
import json
import math

import numpy as np
from scipy.special import jnp_zeros, jv

C_AIR = 343.0


def jprime_zero(m, n):
    """n-th zero of J_m'(x) (rigid-wall radial eigenvalue). n >= 1."""
    return float(jnp_zeros(m, n)[-1])


def cuton_hz(j, radius_mm):
    return j * C_AIR / (2.0 * math.pi * radius_mm * 1e-3)


def modes_table(R_mm, m_max=4, n_max=4):
    rows = [{"m": 0, "n": 0, "j": 0.0, "cuton_hz": 0.0, "kind": "plane"}]
    for m in range(0, m_max + 1):
        for n in range(1, n_max + 1):
            j = jprime_zero(m, n)
            rows.append({"m": m, "n": n, "j": j, "cuton_hz": cuton_hz(j, R_mm),
                         "kind": "radial" if m == 0 else "angular"})
    return rows


def basis(R_mm, m_max=4, n_max=4, n_r=4001):
    """Axisymmetric (m = 0) rigid-wall radial eigenfunctions J0(j r/R), plane mode included, unit norm."""
    from scipy.special import jv
    r = np.linspace(0.0, R_mm, n_r)
    phi, keys = [np.ones_like(r)], [(0, 0)]
    for n in range(1, n_max + 1):
        j = jprime_zero(0, n)
        phi.append(jv(0, j * r / R_mm))
        keys.append((0, n))
    phi = np.array(phi)
    w = (2.0 / R_mm ** 2) * r
    norm = np.sqrt(np.array([np.trapezoid(p * p * w, r) for p in phi]))
    phi = phi / norm[:, None]
    G = np.array([[np.trapezoid(a * b * w, r) for b in phi] for a in phi])
    return r, phi, keys, G, w


def project(R_mm, alpha=1.0, n_r=8001):
    r, phi, keys, G, w = basis(R_mm, n_max=10, n_r=n_r)
    v = 1.0 + alpha * jv(0, 2.4048255577 * r / R_mm)   # WP16 drive profile (J0, not cos)
    b = np.array([np.trapezoid(v * p * w, r) for p in phi])
    c = np.linalg.solve(G, b)
    i_plane = keys.index((0, 0))
    i_p1 = keys.index((0, 1))
    # zero-mean part: remove the constant, then project again
    vz = v - float(np.trapezoid(v * w, r) / np.trapezoid(w, r))
    bz = np.array([np.trapezoid(vz * p * w, r) for p in phi])
    cz = np.linalg.solve(G, bz)
    ez = cz ** 2
    share = ez / ez.sum()
    return {"R_mm": R_mm, "alpha": alpha,
            "plane_coeff": float(c[i_plane]),
            "psi01_coeff": float(c[i_p1]),
            "psi01_over_plane": float(c[i_p1] / c[i_plane]),
            "zeromean_psi01_share": float(share[i_p1]),
            "zeromean_plane_share": float(share[i_plane]),
            "zeromean_top_modes": sorted(
                [{"m": keys[i][0], "n": keys[i][1], "share": float(share[i])} for i in range(len(keys))],
                key=lambda x: -x["share"])[:4],
            "reconstruction_error": float(np.max(np.abs(v - c @ phi)))}


def main():
    from scipy.special import j1
    out = {"air_c_m_s": C_AIR, "modes_at_source": modes_table(18.0), "source": project(18.0, 1.0),
           "analytic_plane_normalisation_m": float(2.0 * j1(2.4048255577) / 2.4048255577)}
    # realised waist half-widths (constant-z descriptors): p65 w/d 0.65 -> H 11.7 / V 33.4 mm;
    # p60 w/d 0.60 -> H 10.8 / V 33.5 mm; early waist p55h10 w/d 0.55 -> H 9.9 / V 27.6 mm; mouth ~183.5 / 165
    for name, half in (("waist_H_half_width", 11.7), ("waist_V_half_width", 33.4),
                       ("early_waist_H_half_width", 9.9), ("early_waist_V_half_width", 27.6),
                       ("mouth_H_half_width", 183.5), ("mouth_V_half_width", 165.0)):
        out[name] = {"half_width_mm": half,
                     "cuton_m0n1_hz": cuton_hz(jprime_zero(0, 1), half),
                     "cuton_m0n2_hz": cuton_hz(jprime_zero(0, 2), half),
                     "cuton_m2n1_hz": cuton_hz(jprime_zero(2, 1), half),
                     "cuton_m1n1_hz": cuton_hz(jprime_zero(1, 1), half)}
    print(json.dumps(out, indent=1))
    json.dump(out, open("docs/evidence/hf16k_wp4_radial_basis_2026-12-02/modal_basis.json", "w"), indent=1)


if __name__ == "__main__":
    main()
