"""Plot the axial line-of-sight mask on each directional-sculpt source disk."""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch


def projected_source(rows_file: Path):
    with np.load(rows_file, allow_pickle=False) as saved:
        wall = saved["inner"]
    if wall.ndim != 3 or wall.shape[-1] != 3 or not np.isfinite(wall).all():
        raise ValueError(f"{rows_file}: expected finite azimuth-by-station inner xyz rows")
    radius = np.hypot(wall[:, :, 0], wall[:, :, 1])
    source_radius = float(radius[:, 0].mean())
    if np.any(radius <= 0) or not np.allclose(radius[:, 0], source_radius, rtol=0, atol=1e-8):
        raise ValueError(f"{rows_file}: source must be round and wall radii positive")
    azimuth = np.arctan2(wall[:, :, 1], wall[:, :, 0])
    quadrant = azimuth[:, 0]
    if (not np.allclose(azimuth, quadrant[:, None], rtol=0, atol=1e-8)
            or not np.allclose(quadrant[[0, -1]], [0, np.pi / 2], rtol=0, atol=1e-8)
            or np.any(np.diff(quadrant) <= 0)):
        raise ValueError(f"{rows_file}: expected fixed-angle meridians spanning the first quadrant")
    phi = np.linspace(0, 2 * np.pi, 1441)
    folded = np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi)))
    visible_radius = np.interp(folded, quadrant, radius.min(axis=1))
    hidden = 1 - np.trapezoid(visible_radius ** 2, phi) / (2 * np.pi * source_radius ** 2)
    return phi, source_radius, visible_radius, float(np.clip(hidden, 0, 1))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("bank", type=Path)
    ap.add_argument("case", nargs="+")
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    profiles = [projected_source(args.bank / case / "rows.npz") for case in args.case]
    radius_max = max(source for _, source, _, _ in profiles)
    fig, panels = plt.subplots(1, len(profiles), figsize=(max(7.6, 3.7 * len(profiles)), 4.5),
                               dpi=170, squeeze=False)
    fig.patch.set_facecolor("#f8fafb")
    fig.suptitle("How much of the round source is visible from the mouth?", x=0.06, y=0.96,
                 ha="left", fontsize=17, fontweight="bold", color="#172a37")
    for ax, case, (phi, source, visible, hidden) in zip(panels[0], args.case, profiles, strict=True):
        c, s = np.cos(phi), np.sin(phi)
        ax.set_facecolor("#f8fafb")
        ax.fill(source * c, source * s, facecolor="#eddbcc", edgecolor="#985338", hatch="////",
                linewidth=1.1, zorder=2)
        ax.fill(visible * c, visible * s, facecolor="#bcdce7", edgecolor="#236984", linewidth=1.4,
                zorder=3)
        ax.plot(source * c, source * s, color="#354451", linewidth=1.1, linestyle="--", zorder=4)
        ax.set(xlim=(-radius_max * 1.14, radius_max * 1.14), ylim=(-radius_max * 1.14, radius_max * 1.14),
               aspect="equal", xlabel="Horizontal (mm)", ylabel="Vertical (mm)")
        ax.grid(color="#e2e8ec", linewidth=0.65, zorder=0)
        for spine in ax.spines.values():
            spine.set_color("#b5c3cb")
        ax.set_title(f"{case}  |  {100 * hidden:.1f}% of disk hidden", loc="left", fontsize=11,
                     fontweight="bold", color="#172a37")
        print(f"{case}  source diameter {2 * source:.3f} mm  "
              f"projected H chord {2 * visible[0]:.3f} mm  axial mask {100 * hidden:.4f}%")
    fig.legend(
        handles=[
            Patch(facecolor="none", edgecolor="#354451", linestyle="--", label="Full source disk"),
            Patch(facecolor="#bcdce7", edgecolor="#236984", label="Visible along the axis"),
            Patch(facecolor="#eddbcc", edgecolor="#985338", hatch="////", label="Hidden by the downstream wall"),
        ], loc="lower center", ncol=3, frameon=False,
        bbox_to_anchor=(0.5, 0.072), fontsize=10,
    )
    fig.text(0.5, 0.047, "Orthographic projection from sampled inner-wall rows. "
             "The source remains round at the driver plane.",
             ha="center", fontsize=9, color="#475b67")
    fig.subplots_adjust(left=0.075, right=0.975, bottom=0.25, top=0.83, wspace=0.34)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("xb") as output:
        fig.savefig(output, format="png", facecolor=fig.get_facecolor())
    plt.close(fig)


if __name__ == "__main__":
    main()
