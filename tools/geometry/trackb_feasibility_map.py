"""Track B feasibility map (plan 05 sec. 2 "First CPU work", items ii-iv). CPU only, forward walls only, no mesh.

Track B = native continuous signed-a0 R-OSSE (directional-sculpt v2 kernel ``forward_row``): the pinch lives in the
profile law ``a0(psi) = a0_c - A_pinch * |cos psi|^n`` (psi 0 = H; equivalently the owner's ``sin^n(phi)`` with
phi measured from V) and develops into the mouth; there is no parent to rejoin. The physical interface layer is the
kernel's existing ``entry`` C2 match (round source, tangent theta_d, blend length L_i). Coordinated-area mode does NOT
exist yet (plan step 4) - this map covers ``free`` mode only.

Body: a v2-kernel ANALOG of the v04 body (v2p FAV-010 lineage) - same per-plane coverage angles (H 37.5, D 28,
V 20 deg), k 2.48, q 3.0, mouth half-axes from body width/height. It is an analog, not the v04 mesh: the v2p kernel
is a different construction. Every number below is a realised descriptor of the built forward wall.

    .venv\\Scripts\\python.exe tools/geometry/trackb_feasibility_map.py --out docs/evidence/hf16k_trackb_feasibility_2026-12-01
"""
from __future__ import annotations

import argparse
import copy
import itertools
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hornlab_search.design.generators import _directional_sculpt_v2 as K  # noqa: E402

R0 = 18.0
D = 2 * R0
N_PHI = 13
ZG = np.linspace(0.0, 120.0, 241)            # common z grid (mm) for sections; the throat region is what matters

BASE = {
    "join_deg": 72.0,
    "entry": None,
    "laws": {
        "R": {"superellipse": {"a": 287.7, "b": 221.5, "n": 2.0}},
        "a": {"anchors": [37.5, 34.0, 28.0, 23.0, 20.0]},
        "a0": {"value": 8.0},
        "k": 2.48, "q": 3.0, "r": 0.25, "m": 0.82, "b": 0.29,
    },
}


def make_spec(amp, pw, a_h, k, li, theta_d=2.0):
    s = copy.deepcopy(BASE)
    # scale the H->V coverage fall-off so a(psi) stays monotone for every a_H (V fixed at 20)
    s["laws"]["a"]["anchors"] = [20.0 + (a_h - 20.0) * f for f in (1.0, 0.8, 0.4571, 0.1714, 0.0)]
    s["laws"]["k"] = k
    if amp > 0:
        s["laws"]["a0"]["pinch"] = {"amp": amp, "pow": pw, "axis": "h"}
    s["entry"] = {"length_mm": li, "angle_deg": theta_d} if li > 0 else None
    return s


def build(spec):
    psis = np.linspace(0.0, 0.5 * math.pi, N_PHI)
    out = []
    for psi in psis:
        p = K.row_params(spec["laws"], float(psi), R0)
        z, r, info = K.forward_row(p, spec["join_deg"], spec.get("entry"), None, float(psi))
        out.append((z, r, info))
    return psis, out


def descriptors(psis, rows):
    R = np.array([np.interp(ZG, z, r, right=np.nan) for z, r, _ in rows])   # (n_phi, nz)
    rh, rv = R[0], R[-1]
    i = int(np.nanargmin(rh))
    w_min = 2 * rh[i]
    z_w = ZG[i]
    rec = np.where((ZG > z_w) & (rh >= R0))[0]
    # quarter-section area by trapezoid in psi, x4
    area = 4 * 0.5 * np.trapezoid(R ** 2, psis, axis=0)
    a0 = math.pi * R0 ** 2
    ok = np.isfinite(area)
    da = np.diff(area[ok])
    # diagonal shoulder: r(psi) at fixed z should be monotone between H and V; count z stations where it is not
    shoulder = 0
    for j in range(0, len(ZG), 4):
        c = R[:, j]
        if not np.all(np.isfinite(c)):
            continue
        d = np.diff(c)
        if np.any(d > 1e-6) and np.any(d < -1e-6):
            shoulder += 1
    wall = {}
    for name, idx in (("h", 0), ("d", N_PHI // 2), ("v", N_PHI - 1)):
        z, r, _ = rows[idx]
        th = np.degrees(np.arctan2(np.gradient(r), np.gradient(z)))
        wall[name] = [round(float(np.interp(zz, z, th)), 1) for zz in (5, 20, 40, 80)]
    return {
        "w_min_mm": round(float(w_min), 2),
        "w_min_over_d": round(float(w_min / D), 3),
        "z_wmin_over_d": round(float(z_w / D), 3),
        "recovery_z_mm": None if rec.size == 0 else round(float(ZG[rec[0]]), 1),
        "v_opening_at_waist_mm": round(float(2 * rv[i]), 1),
        "aspect_at_waist": round(float(rv[i] / rh[i]), 2),
        "aspect_z40": round(float(np.interp(40, ZG, rv) / np.interp(40, ZG, rh)), 2),
        "A_min_over_A0": round(float(np.nanmin(area) / a0), 3),
        "z_Amin_mm": round(float(ZG[int(np.nanargmin(area))]), 1),
        "area_monotone": bool(np.all(da >= -1e-6)),
        "diag_shoulder_stations": shoulder,
        "native_entry_deg_h": round(rows[0][2]["native_entry_deg"], 1),
        "wall_angle_deg_z5_20_40_80": wall,
    }


def evaluate(amp, pw, a_h, k, li):
    try:
        psis, rows = build(make_spec(amp, pw, a_h, k, li))
    except Exception as exc:  # noqa: BLE001 - refusals are the result
        return {"ok": False, "error": f"{type(exc).__name__}: {str(exc)[:90]}"}
    d = descriptors(psis, rows)
    d["ok"] = True
    return d


KNOBS = ("amp", "pw", "a_h", "k", "li")


def jacobian(base: dict, steps: dict):
    keys = ("w_min_over_d", "z_wmin_over_d", "aspect_at_waist", "A_min_over_A0", "diag_shoulder_stations")
    b = evaluate(**base)
    if not b["ok"]:
        return {"base": base, "error": b["error"]}
    J = {}
    for kn in KNOBS:
        p = dict(base)
        p[kn] = base[kn] + steps[kn]
        e = evaluate(**p)
        J[kn] = None if not e["ok"] else {k: round((e[k] - b[k]) / steps[kn], 4) for k in keys}
    return {"base": base, "base_desc": {k: b[k] for k in keys}, "dDesc_dKnob": J}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    grid = {"amp": [0, 5, 10, 15, 20, 25, 30, 35], "pw": [2, 4, 8], "a_h": [30.0, 34.0, 37.5], "k": [2.48, 3.5],
            "li": [0, 9, 18]}
    rows = []
    for amp, pw, a_h, k, li in itertools.product(*grid.values()):
        if amp == 0 and pw != 4:
            continue
        rows.append(dict(amp=amp, pw=pw, a_h=a_h, k=k, li=li, **evaluate(amp, pw, a_h, k, li)))
    steps = {"amp": 1.0, "pw": 0.5, "a_h": 1.0, "k": 0.1, "li": 2.0}
    jac = [jacobian(dict(amp=amp, pw=4, a_h=37.5, k=2.48, li=li), steps) for amp in (10, 20) for li in (0, 9)]
    (a.out / "feasibility_map.json").write_text(json.dumps({"grid": grid, "rows": rows, "jacobian": jac}, indent=1),
                                                encoding="utf-8")
    ok = [r for r in rows if r["ok"]]
    print(f"cases {len(rows)}  feasible {len(ok)}")
    band = [r for r in ok if 0.55 <= r["w_min_over_d"] <= 0.95]
    print(f"in 80x50 band w/d 0.55-0.95: {len(band)}")
    hdr = "amp pw  a_H   k   Li | w/d   z/d  recov  asp  Amin/A0 mono shoulder"
    print(hdr)
    for r in rows:
        if r["pw"] != 4 or r["k"] != 2.48:
            continue
        if not r["ok"]:
            print(f"{r['amp']:3} {r['pw']:2} {r['a_h']:5} {r['k']:4} {r['li']:3} | REFUSED {r['error'][:60]}")
            continue
        print(f"{r['amp']:3} {r['pw']:2} {r['a_h']:5} {r['k']:4} {r['li']:3} | {r['w_min_over_d']:.3f} {r['z_wmin_over_d']:.2f}"
              f" {r['recovery_z_mm']!s:>6} {r['aspect_at_waist']:5} {r['A_min_over_A0']:.3f} {r['area_monotone']!s:5}"
              f" {r['diag_shoulder_stations']}")
    print(json.dumps(jac, indent=1))


if __name__ == "__main__":
    main()
