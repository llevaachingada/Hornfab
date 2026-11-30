"""Azimuthal crease sharpness of the inner wall, control vs candidate (analytic rows; CPU; outside every digest).

At each fixed z on the pre-roll body, the axial section is the polyline through every row's r(z); the turn angle
at a row is the change of tangent direction there. A smooth section turns a few degrees per row (65 rows / 90 deg);
a crease shows as a spike. Reports the worst turn, where (z, psi), and the per-row offset (candidate - control r).
    .venv\\Scripts\python.exe docs/evidence/cd_backbone_geometry_check_2026-11-28/crease_check.py
"""
import json, math, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import geometry_check as G  # noqa: E402

CASES = [("rolled_bb_h065_th025", G.BB + "rolled_bb_h065_th025.yaml"),
         ("rolled2_bb_h065_th025", G.BB + "rolled2_bb_h065_th025.yaml"),
         ("lame_bb_h100_m040_t25_r20", G.BB + "lame_bb_h100_m040_t25_r20.yaml"),
         ("lcl_bb_h100_v000_t25_r30", G.VAR + "lcl_bb_h100_v000_t25_r30.yaml")]


def section_turns(inner, z):
    pts = []
    for row in inner:
        f = int(np.argmax(row[:, 2]))
        if z > row[f, 2]:
            return None
        pts.append([np.interp(z, row[:f + 1, 2], row[:f + 1, 0]), np.interp(z, row[:f + 1, 2], row[:f + 1, 1])])
    P = np.array(pts)
    d = np.diff(P, axis=0)
    a = np.unwrap(np.arctan2(d[:, 1], d[:, 0]))
    return np.degrees(np.abs(np.diff(a))), P


def main():
    out = {}
    fig, axs = plt.subplots(len(CASES), 2, figsize=(14, 3.6 * len(CASES)), dpi=100)
    for k, (name, cfg) in enumerate(CASES):
        res = G.analytic(cfg)
        ci, ni = res["ctrl"]["inner_points"], res["cand"]["inner_points"]
        zf = min(float(ni[j, int(np.argmax(ni[j, :, 2])), 2]) for j in range(len(ni)))
        zs = np.linspace(3.0, zf - 2.0, 120)
        T = {}
        for lab, inner in (("ctrl", ci), ("cand", ni)):
            rows = [section_turns(inner, z) for z in zs]
            T[lab] = np.array([r[0] for r in rows])          # (nz, nrows-2)
        psi_mid = np.degrees(np.arctan2(ci[1:-1, 0, 1], ci[1:-1, 0, 0]))
        for c, lab in enumerate(("ctrl", "cand")):
            ax = axs[k, c]
            im = ax.pcolormesh(psi_mid, zs, T[lab], vmin=0, vmax=40, cmap="magma", shading="nearest")
            ax.set_title(f"{name} {'neutral control' if lab == 'ctrl' else 'candidate'}: section turn per row (deg)", fontsize=9)
            ax.set_xlabel("row azimuth psi (deg, 0 = H)"); ax.set_ylabel("z (mm)")
            fig.colorbar(im, ax=ax)
        iz, ip = np.unravel_index(np.argmax(T["cand"]), T["cand"].shape)
        jz, jp = np.unravel_index(np.argmax(T["ctrl"]), T["ctrl"].shape)
        out[name] = {"rows": int(len(ci)), "max_turn_ctrl_deg": float(T["ctrl"].max()),
                     "at_ctrl_z_psi": [float(zs[jz]), float(psi_mid[jp])],
                     "max_turn_cand_deg": float(T["cand"].max()), "at_cand_z_psi": [float(zs[iz]), float(psi_mid[ip])],
                     "p99_turn_ctrl_deg": float(np.percentile(T["ctrl"], 99)), "p99_turn_cand_deg": float(np.percentile(T["cand"], 99))}
        print(name, json.dumps({a: (round(b, 2) if isinstance(b, float) else b) for a, b in out[name].items()}))
    fig.tight_layout(); fig.savefig(HERE / "crease_map.png")
    (HERE / "crease_check.json").write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__" and "--zigzag" not in sys.argv:
    main()


def zigzag_mm(inner, z):
    """Max |r_j - (r_{j-1} + r_{j+1}) / 2| across rows at fixed z (mm): row-to-row zig-zag amplitude."""
    r = []
    for row in inner:
        f = int(np.argmax(row[:, 2]))
        r.append(np.interp(z, row[:f + 1, 2], np.hypot(row[:f + 1, 0], row[:f + 1, 1])))
    r = np.array(r)
    return float(np.abs(r[1:-1] - 0.5 * (r[:-2] + r[2:])).max())


def zigzag_report():
    rep = {}
    for name, cfg in CASES:
        res = G.analytic(cfg)
        ci, ni = res["ctrl"]["inner_points"], res["cand"]["inner_points"]
        f = [int(np.argmax(ci[j, :, 2])) for j in range(len(ci))]
        rep[name] = {"forward_index_by_row": f,
                     "zigzag_mm_at_z": {str(z): [round(zigzag_mm(ci, z), 3), round(zigzag_mm(ni, z), 3)]
                                        for z in (50.0, 100.0, 150.0)}}
        print(name, rep[name]["zigzag_mm_at_z"], "forward idx", f[:20])
    (HERE / "zigzag.json").write_text(json.dumps(rep, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__" and "--zigzag" in sys.argv:
    zigzag_report()
