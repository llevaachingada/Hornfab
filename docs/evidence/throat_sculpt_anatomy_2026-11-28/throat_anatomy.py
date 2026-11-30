"""What the throat-sculpt-v1 operators actually do to the FAV-001 throat (CPU only; outside every digest).

Rebuilds each pilot case with the pilot's own builder (tools/geometry/throat_sculpt_pilot.py build(), the same
rows the meshes and the solves used) and plots, for z = 0..80 mm:
  * H / 45 deg / V wall radius r/r0 vs the station control (B0s_station, same stationing, no sculpt);
  * H and V wall angle (deg) vs z: where the wall flares, stalls or turns inward;
  * section area / (pi r0^2) vs the control;
  * full-circle axial sections at fixed z, with the source disk.

    .venv\\Scripts\\python.exe docs/evidence/throat_sculpt_anatomy_2026-11-28/throat_anatomy.py
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(REPO / "tools" / "geometry"))
import throat_sculpt_pilot as P  # noqa: E402

CASES = ["S_h10", "S_h20", "S_four30", "P20_h", "PA20_h", "P20_v", "X_bldlike_h", "X_bldfit_h"]
CTRL = "B0s_station"
Z = np.linspace(0.0, 80.0, 321)
ZSEC = (0.0, 5.0, 10.0, 15.0, 20.0, 30.0, 40.0, 50.0)
R0 = 18.0
C_CTRL, C_H, C_45, C_V = "#7f7f7f", "#1a85ff", "#40b0a6", "#d41159"


def rows_rz(inner):
    """-> psi (rows), r(z) per row on Z (forward core only)."""
    psis = np.arctan2(inner[:, 0, 1], inner[:, 0, 0])
    R = []
    for row in inner:
        f = int(np.argmax(row[:, 2]))
        R.append(np.interp(Z, row[:f + 1, 2], np.hypot(row[:f + 1, 0], row[:f + 1, 1])))
    return psis, np.array(R)


def area(psis, R):
    return 2.0 * np.trapezoid(R ** 2, psis, axis=0) / (math.pi * R0 ** 2)


def angle(r):
    return np.degrees(np.arctan(np.gradient(r, Z)))


def main():
    doc = P.load_cases(REPO / "examples/typologies/throat_sculpt_2026-11-25/pilot_fav001.yaml")
    cfg = P._cfg(doc)
    cases = {c["id"]: c for c in doc["cases"]}
    built = {}
    for cid in [CTRL] + CASES:
        _, geo, ts = P.build(cases[cid], doc, cfg)
        psis, R = rows_rz(np.asarray(geo["inner_points"]))
        built[cid] = (psis, R, ts)
    psis, Rc, _ = built[CTRL]
    j45 = int(np.argmin(np.abs(psis - math.pi / 4)))
    summary = {}
    nC = len(CASES)
    fig, axs = plt.subplots(nC, 5, figsize=(25, 4.1 * nC), dpi=90,
                            gridspec_kw={"width_ratios": [1.25, 1.1, 1.1, 0.9, 1.1]})
    for k, cid in enumerate(CASES):
        ps, R, ts = built[cid]
        assert np.allclose(ps, psis)
        # 1 meridians
        ax = axs[k, 0]
        for j, col, lab in ((0, C_H, "H (psi 0)"), (j45, C_45, "45 deg"), (-1, C_V, "V (psi 90)")):
            ax.plot(Z, Rc[j] / R0, color=col, lw=1.0, ls=":")
            ax.plot(Z, R[j] / R0, color=col, lw=2.0, label=lab)
        ax.axhline(1.0, color="k", lw=0.6, ls="--")
        ax.set_ylim(0.3, 3.2); ax.set_ylabel(f"{cid}\nr / r0"); ax.grid(alpha=0.3)
        ax.set_title("wall radius (dotted = station control)" if k == 0 else "")
        if k == 0:
            ax.legend(fontsize=8, loc="upper left")
        # 2-3 wall angles
        for col_i, (j, col, nm) in enumerate(((0, C_H, "H"), (-1, C_V, "V"))):
            ax = axs[k, 1 + col_i]
            ax.plot(Z, angle(Rc[j]), color=C_CTRL, lw=1.2, label="control")
            ax.plot(Z, angle(R[j]), color=col, lw=2.0, label=cid)
            ax.axhline(0, color="k", lw=0.6)
            ax.set_ylim(-45, 75); ax.grid(alpha=0.3)
            ax.set_title(f"{nm} wall angle (deg) vs z" if k == 0 else "")
        # 4 area
        ax = axs[k, 3]
        ax.plot(Z, area(psis, Rc), color=C_CTRL, lw=1.2)
        ax.plot(Z, area(psis, R), color="#000000", lw=2.0)
        ax.set_ylim(0, 8); ax.grid(alpha=0.3)
        ax.set_title("section area / source area" if k == 0 else "")
        # 5 sections
        ax = axs[k, 4]
        cmap = plt.get_cmap("viridis")
        phi = np.linspace(0, 2 * math.pi, 361)
        fold = np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi)))
        ax.fill(np.cos(phi), np.sin(phi), color="#ffd6d6", zorder=0)
        for i, zz in enumerate(ZSEC):
            iz = int(np.argmin(np.abs(Z - zz)))
            r = np.interp(fold, psis, R[:, iz]) / R0
            ax.plot(r * np.cos(phi), r * np.sin(phi), color=cmap(i / (len(ZSEC) - 1)), lw=1.4,
                    label=f"z {zz:g}")
        ax.set_aspect("equal"); ax.set_xlim(-2.6, 2.6); ax.set_ylim(-2.6, 2.6); ax.grid(alpha=0.2)
        ax.set_title("sections (H across, V up; pink = source disk)" if k == 0 else "")
        if k == 0:
            ax.legend(fontsize=7, loc="upper right", ncol=2)
        if k == nC - 1:
            for a in axs[k, :4]:
                a.set_xlabel("z (mm from source plane)")
        aH, aV, aC_H, aC_V = angle(R[0]), angle(R[-1]), angle(Rc[0]), angle(Rc[-1])
        win = Z <= 60
        summary[cid] = {
            "ts": ts, "H_min_r_over_r0": float(R[0].min() / R0), "V_max_extra_r_over_r0": float(((R[-1] - Rc[-1]) / R0).max()),
            "H_max_extra_r_over_r0": float(((R[0] - Rc[0]) / R0).max()),
            "H_angle_min_deg": float(aH[win].min()), "H_angle_max_deg": float(aH[win].max()),
            "V_angle_min_deg": float(aV[win].min()), "V_angle_max_deg": float(aV[win].max()),
            "ctrl_H_angle_range_deg": [float(aC_H[win].min()), float(aC_H[win].max())],
            "ctrl_V_angle_range_deg": [float(aC_V[win].min()), float(aC_V[win].max())],
            "V_flat_mm_(angle<3deg, z 5-60)": float(((aV < 3.0) & (Z > 5) & (Z < 60)).sum() * (Z[1] - Z[0])),
            "H_flat_mm_(angle<3deg, z 0-60)": float(((aH < 3.0) & (Z < 60)).sum() * (Z[1] - Z[0])),
            "area_min_ratio_vs_ctrl": float((area(psis, R) / area(psis, Rc))[1:].min()),
            "area_max_ratio_vs_ctrl": float((area(psis, R) / area(psis, Rc))[1:].max()),
        }
    fig.suptitle("throat-sculpt-v1 on FAV-001: what each operator does to the first 80 mm "
                 "(emitted rows, same builder as the meshes/solves)", fontsize=15)
    fig.tight_layout(rect=(0, 0, 1, 0.985))
    fig.savefig(HERE / "throat_anatomy.png")
    plt.close(fig)
    (HERE / "throat_anatomy.json").write_text(json.dumps(summary, indent=1) + "\n", encoding="utf-8")
    for cid, s in summary.items():
        print(cid, json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in s.items() if k != "ts"}))


if __name__ == "__main__":
    main()
