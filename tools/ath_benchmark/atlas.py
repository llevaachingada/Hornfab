"""Matched-scale geometry atlas for Ath references and native meshes.

Every case is reduced to wall triangles in millimetres in the Ath frame (throat z=0, +z out),
then drawn on common axes:

  A  meridian radii r(z) at H (0 deg), diagonal (45 deg) and V (90 deg)
  B  transverse sections at matched z/L stations
  C  cross-section area A(z)/A(0) and aspect ratio
  D  absolute dimensions table

Inputs are `kind=path` with kind in {ath, msh}; `ath` reads surface.npz (auto wall tags),
`msh` reads a HornFab mesh in metres. No fitting and no rescaling of the data itself: the
normalised panels divide by each case's own throat area, and the absolute panels stay in mm.

Usage:
  python tools/ath_benchmark/atlas.py --case core:ath:.../surface.npz --case tritonia:msh:.../tritonia.msh \
      --out DIR
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from tools.ath_benchmark import surface_compare as sc  # noqa: E402
from tools.geometry.throat_sections import polygon_area  # noqa: E402

PHIS = np.linspace(0.0, 2.0 * np.pi, 720, endpoint=False)
STATIONS_NORM = (0.02, 0.10, 0.30, 0.60, 0.90, 0.99)


def load_case(kind: str, path: Path) -> tuple[np.ndarray, np.ndarray]:
    """All referenced wall+rim vertices of a case, in mm, Ath frame.

    The envelope must include the mouth aperture rim and (for free-standing devices) the rear
    shell, so this deliberately keeps every physical surface, not only the horn-wall tag.
    The frame is the corrected source-cap rim frame (never an end-plane radius).
    """
    if kind == "ath":
        surf = sc.load_ath(path)
    elif kind == "msh":
        surf = sc.load_native(path)
    else:
        raise ValueError(kind)
    src = sc.select_tags(surf["phys"], surf["names"], "SD*D*")
    surf, _ = sc.to_frame(surf, src)
    return surf["xyz"], surf["tri"]


def envelope_at(xyz: np.ndarray, tri: np.ndarray, z: float, dz: float) -> float | None:
    """Outer envelope radius at z: max wall-vertex radius in a thin slab.

    For a plain horn this is the wall (Tritonia). For a free-standing device with a rear
    shell (ATH CORE) it is the device envelope, which is why the atlas labels such cases.
    """
    verts = xyz[np.unique(tri)]
    m = np.abs(verts[:, 2] - z) <= dz + 1e-6
    if not m.any():
        return None
    return float(np.linalg.norm(verts[m, :2], axis=1).max())


def area_of(r: np.ndarray) -> float:
    ok = np.isfinite(r)
    if ok.sum() < 4:
        return float("nan")
    ph = PHIS[ok]
    rr = r[ok]
    px = np.r_[rr * np.cos(ph), (rr * np.cos(ph))[::-1][1:-1]]
    py = np.r_[rr * np.sin(ph), (-rr * np.sin(ph))[::-1][1:-1]]
    return polygon_area(px, py)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", action="append", required=True, metavar="LABEL:KIND:PATH")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--title", default="ATH reference geometry atlas")
    args = ap.parse_args()

    cases = []
    for spec in args.case:
        label, kind, raw = spec.split(":", 2)
        length_override = None
        if "@" in raw:
            raw, _, tail = raw.rpartition("@")
            length_override = float(tail)
        xyz, tri = load_case(kind, Path(raw))
        # Ath frame: throat plane at z = 0. The horn length is the author's declared L when
        # given (a free-standing rear shell can extend past the mouth and inflate a bbox
        # guess); otherwise use the bounding-box extent as a labelled fallback.
        z0 = 0.0
        L = length_override if length_override else float(xyz[:, 2].max())
        cases.append(
            {
                "label": label,
                "kind": kind,
                "path": raw,
                "xyz": xyz,
                "tri": tri,
                "L": L,
                "z0": z0,
            }
        )

    args.out.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(13, 10))
    ax_m, ax_s, ax_a, ax_t = axes.ravel()

    table = []
    for case in cases:
        xyz, tri, L, label = case["xyz"], case["tri"], case["L"], case["label"]
        verts = xyz[np.unique(tri)]
        dz = max(0.5, 0.01 * L)
        zs = np.linspace(0.5, 0.99 * L, 160)
        rh, rv, area = [], [], []
        for z in zs:
            m = np.abs(verts[:, 2] - z) <= dz + 1e-6
            if not m.any():
                rh.append(np.nan)
                rv.append(np.nan)
                area.append(np.nan)
                continue
            a = np.abs(verts[m, 0]).max()
            b = np.abs(verts[m, 1]).max()
            rh.append(a)
            rv.append(b)
            area.append(np.pi * a * b)
        rh, rv, area = np.asarray(rh), np.asarray(rv), np.asarray(area)
        a0 = area[0] if area.size and np.isfinite(area[0]) else np.nan
        col = plt.rcParams["axes.prop_cycle"].by_key()["color"][len(table) % 10]
        ax_m.plot(zs / L, rh, color=col, lw=1.8, label=f"{label} H")
        ax_m.plot(zs / L, rv, color=col, lw=1.0, ls="--")
        ax_a.plot(zs / L, area / a0, color=col, lw=1.4, label=label)
        ax_t.plot(zs / L, rh / rv, color=col, lw=1.2, ls="--")

        table.append(
            {
                "label": label,
                "kind": case["kind"],
                "length_mm": L,
                "throat_r_h_mm": float(rh[0]),
                "throat_r_v_mm": float(rv[0]),
                "mouth_r_h_mm": float(rh[-1]),
                "mouth_r_v_mm": float(rv[-1]),
                "envelope_area_mouth_mm2": float(area[-1]),
                "envelope_area_throat_mm2": float(a0),
                "note": "envelope (max |x|,|y| in a slab); includes shell/roundover if present",
            }
        )

        for s in STATIONS_NORM:
            z = s * L
            m = np.abs(verts[:, 2] - z) <= dz + 1e-6
            if not m.any():
                continue
            p = verts[m]
            ax_s.plot(p[:, 0], p[:, 1], ".", color=col, ms=1.5, alpha=0.6)

    ax_m.set_xlabel("z / L  (0 = throat)")
    ax_m.set_ylabel("envelope radius  [mm]")
    ax_m.set_title("A  envelope: solid r_H (max |x|), dashed r_V (max |y|)")
    ax_m.legend(fontsize=7, ncol=2)
    ax_m.grid(alpha=0.25)

    ax_s.set_aspect("equal")
    ax_s.set_title("B  wall vertices at z/L = 2,10,30,60,90,99 % (envelope for shells)")
    ax_s.grid(alpha=0.25)
    ax_s.set_xlabel("x [mm]")
    ax_s.set_ylabel("y [mm]")

    ax_a.set_title("C  envelope area / throat envelope area")
    ax_a.set_xlabel("z / L")
    ax_a.set_ylabel("A_env(z)/A_env(0)")
    ax_a.grid(alpha=0.25)
    ax_a.legend(fontsize=7)

    ax_t.set_title("D  envelope aspect r_H / r_V")
    ax_t.set_xlabel("z / L")
    ax_t.set_ylabel("r_H / r_V")
    ax_t.grid(alpha=0.25)

    fig.suptitle(args.title)
    fig.tight_layout()
    png = args.out / "atlas.png"
    fig.savefig(png, dpi=150)
    (args.out / "atlas_table.json").write_text(json.dumps(table, indent=2), encoding="utf-8")
    print(json.dumps({"png": str(png), "cases": table}, indent=2))


if __name__ == "__main__":
    main()

