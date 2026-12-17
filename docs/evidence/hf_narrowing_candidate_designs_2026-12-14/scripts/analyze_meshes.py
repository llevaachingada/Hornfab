"""Read the saved CPU meshes for the 12 candidate configs, report size, realised wall profile
and stacked-vertical spacing impact. Pure CPU: meshio/numpy, no solver."""
from __future__ import annotations

import json
from pathlib import Path

import meshio
import numpy as np

HERE = Path(__file__).resolve().parents[1]
MESHES = HERE / "meshes"
CONFIGS = HERE / "configs"
OUT = HERE / "data"
OUT.mkdir(parents=True, exist_ok=True)

Z = [5, 10, 20, 30, 40, 55, 70, 90, 120, 160, 200]
ORDER = [
    "cx36_ctl", "cx25_ctl", "c_slot00", "c_slot05", "c_slot10", "c_slot20",
    "d_straight", "b_cx36_angles", "e_cx25_hv2", "e_cx25_hv3",
    "e_cx36_hv3", "be_cx36_hv3_angles",
]


def halfwidth_profile(mesh_path: Path):
    m = meshio.read(str(mesh_path))
    p = m.points * 1000.0
    bmax = p.max(0)
    bmin = p.min(0)
    size = (float(2 * bmax[0]), float(2 * bmax[1]), float(bmax[2] - bmin[2]))
    # Same selection as docs/evidence/hf_narrowing_review_2026-12-14/wall_profiles.py
    out = {}
    for c, (a, o) in {"H": (0, 1), "V": (1, 0)}.items():
        q = p[np.abs(p[:, o]) < 0.05]
        vals = []
        for z in Z:
            s = q[(np.abs(q[:, 2] - z) < 3.0) & (q[:, a] > 5)]
            if len(s) == 0:
                vals.append(float("nan"))
                continue
            i = s[:, a].min()
            s = s[s[:, a] < i + 2.2 + 0.6 * 1]
            k = np.argsort(np.abs(s[:, 2] - z))[:3]
            vals.append(float(s[k, a].mean()))
        vals = np.asarray(vals, float)
        ang = np.degrees(np.arctan(np.diff(vals) / np.diff(Z))) if len(vals) > 1 else []
        out[c] = {"r_mm": [None if np.isnan(v) else round(float(v), 2) for v in vals],
                  "local_half_angle_deg": [None if np.isnan(v) else round(float(v), 1) for v in ang]}
    return size, out


def main() -> None:
    rows = []
    profiles = []
    for tag in ORDER:
        mp = MESHES / tag / "mesh.msh"
        if not mp.exists():
            print("MISSING", mp)
            continue
        size, prof = halfwidth_profile(mp)
        # vertical spacing proxy: stacked separate_above changes the required centre spacing by
        # half the horn height change relative to the unchanged 36 mm control (same cabinet/clearance).
        rows.append((tag, size, prof))
        profiles.append(f"## {tag}  size {size[0]:.1f} x {size[1]:.1f} x {size[2]:.1f} mm (W x H x D)")
        for c in ("H", "V"):
            profiles.append(f"  {c} r_mm {prof[c]['r_mm']}")
            profiles.append(f"  {c} local_half_angle_deg (between z stations {Z}) {prof[c]['local_half_angle_deg']}")
    ctrl_h = next(s for t, s, _ in rows if t == "cx36_ctl")
    lines = []
    lines.append("| config | W x H x D (mm) | max box util (500x390x300) | H half-extent (mm) | stacked dY vs 36 ctl (mm) | H wall 10-30 / 30-120 / 120-200 deg | V wall 10-30 / 30-120 / 120-200 deg |")
    lines.append("|---|---|---:|---:|---:|---|---|")
    for tag, size, prof in rows:
        w, h, d = size
        util = max(w / 500.0, h / 390.0, d / 300.0)
        hhalf = h / 2.0
        dY = hhalf - ctrl_h[1] / 2.0
        def rng(c, a, b):
            # mean local half-angle over intervals in Z; use segment indices from Z list
            vals = []
            for i in range(len(Z) - 1):
                if Z[i] >= a and Z[i + 1] <= b:
                    v = prof[c]["local_half_angle_deg"][i]
                    if v is not None:
                        vals.append(v)
            if not vals:
                return "n/a"
            return f"{np.mean(vals):.0f}"
        lines.append(f"| {tag} | {w:.1f} x {h:.1f} x {d:.1f} | {util:.3f} | {hhalf:.1f} | {dY:+.1f} | "
                     f"{rng('H',10,30)}/{rng('H',30,120)}/{rng('H',120,200)} | "
                     f"{rng('V',10,30)}/{rng('V',30,120)}/{rng('V',120,200)} |")
    (OUT / "mesh_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (OUT / "wall_profiles.txt").write_text("\n".join(profiles) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("\nprofiles ->", OUT / "wall_profiles.txt")


if __name__ == "__main__":
    main()
