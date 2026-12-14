"""Compose the neutral-vs-variant plan sheet and the measured mouth-crest plan curves.

Project venv (matplotlib + numpy).  Inputs are the pyvista renders of the saved solver meshes and
measurements.json from measure.py.  Geometry only; no acoustic claim.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
import matplotlib.image as mpimg
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
RENDERS = HERE / "renders"
CASES = ("rho_h30", "rho_h70", "rect6", "wrap220", "hangle70", "mouth330")
COLORS = {"neutral": "#111111", "rho_h30": "#1f77b4", "rho_h70": "#d62728", "rect6": "#2ca02c",
          "wrap220": "#9467bd", "hangle70": "#ff7f0e", "mouth330": "#17becf"}


def trim(img: np.ndarray, pad: int = 10) -> np.ndarray:
    body = img[80:, :, :3]                       # drop the in-image view label
    mask = body.max(axis=2) > 0.14
    ys, xs = np.nonzero(mask)
    if ys.size == 0:
        return body
    y0, y1 = max(ys.min() - pad, 0), min(ys.max() + pad, body.shape[0])
    x0, x1 = max(xs.min() - pad, 0), min(xs.max() + pad, body.shape[1])
    return body[y0:y1, x0:x1]


def pair_sheet() -> None:
    fig, axes = plt.subplots(len(CASES), 2, figsize=(11, 3.0 * len(CASES)), dpi=120, facecolor="white")
    for row, case in enumerate(CASES):
        for col, label in enumerate(("neutral", case)):
            ax = axes[row, col]
            ax.imshow(trim(mpimg.imread(RENDERS / f"{label}_top.png")))
            ax.set_axis_off()
            ax.set_title(("neutral (v2 parent)" if label == "neutral" else label) + " - top plan (x-z)",
                         fontsize=10)
    fig.suptitle("fav008_roll_v4: neutral vs one-knob variants, actual epw-6 solver meshes, top plan\n"
                 "neutral left, variant right; equal scale and camera", fontsize=13)
    fig.tight_layout(rect=(0, 0, 1, 0.965))
    fig.savefig(HERE / "neutral_vs_variants.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", (HERE / "neutral_vs_variants.png"))


def crest_plan() -> None:
    data = json.loads((HERE / "measurements.json").read_text(encoding="utf-8"))
    cases = data["cases"]
    fig, (ax0, ax1) = plt.subplots(1, 2, figsize=(13.5, 5.2), dpi=130, facecolor="white")
    for label, c in cases.items():
        phi = np.asarray(c["terminal"]["phi_deg"])
        z = np.asarray(c["terminal"]["z_profile_mm"])
        res = np.asarray(c["terminal"]["z_plane_residual_mm"])
        kw = dict(color=COLORS[label], lw=2.4 if label == "neutral" else 1.5,
                  label=f"{label} (dev {c['terminal']['plan']['max_abs_mm']:.1f})")
        ax0.plot(phi, z, **kw)
        ax1.plot(phi, res, **kw)
    for ax in (ax0, ax1):
        for x in (0, 45, 90):
            ax.axvline(x, color="#bbbbbb", lw=0.8, ls="--", zorder=0)
        ax.set_xlabel("azimuth phi (deg)   [0 = H, 45 = diagonal, 90 = V]")
        ax.grid(alpha=0.2)
    ax0.set_ylabel("terminal rim z (mm)")
    ax0.set_title("terminal mouth-edge axial position")
    ax1.set_ylabel("terminal rim z - fitted plane (mm)")
    ax1.set_title("plan residual (peak-to-peak and local axis structure)")
    ax0.legend(fontsize=7, loc="upper left")
    fig.suptitle("fav008_roll_v4 mouth-crest plan: terminal inner rim on the generator surface "
                 "(the mesher's input), 73 meridians", fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    fig.savefig(HERE / "crest_plan.png", bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", (HERE / "crest_plan.png"))


if __name__ == "__main__":
    pair_sheet()
    crest_plan()
