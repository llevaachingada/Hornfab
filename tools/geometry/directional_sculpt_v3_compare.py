"""Compare emitted directional walls at common physical depths and their actual core joins."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

PAIRS = (("E6_short", "E6_replay"), ("E6_no_lobes", "E6_replay"), ("E6_no_pinch", "E6_replay"),
         ("RX7", "RX4"), ("RX8", "RX4"), ("RX9", "RX4"), ("RX5", "RX4"),
         ("RX2_q_only", "RX1"), ("RX12_diag_only", "RX12"), ("RX12_slot_only", "RX1"))


def load(root, case):
    folder = root / case
    with np.load(folder / "rows.npz") as data:
        points = data["inner"]
    manifest = json.loads((folder / "case.json").read_text(encoding="utf-8"))
    join = manifest.get("core_join_station", manifest["resolved_spec"]["n_core"])
    if join is None:
        raise ValueError("native returns have no independent core join")
    psi = np.arctan2(points[:, 0, 1], points[:, 0, 0])
    return points, join, psi


def sections(points, join, psi, angles, z):
    r = np.stack([np.interp(z, row[:join + 1, 2], np.hypot(*row[:join + 1, :2].T)) for row in points])
    return np.stack([np.interp(angles, psi, radii) for radii in r.T]).T


def area(r, angles):
    return 2 * np.trapezoid(r ** 2, angles, axis=0)


def seam(points, join, count):
    """One-sided fits on emitted meridians. This does not measure fitted mesh normals."""
    def side(row, index):
        p = np.column_stack([row[index, 2], np.hypot(*row[index, :2].T)])
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
        s -= s[-1] if index[-1] == join else 0
        coeff = np.polynomial.polynomial.polyfit(s, p, 3)
        tangent, derivative = coeff[1:3]
        curvature = 2 * (tangent[0] * derivative[1] - tangent[1] * derivative[0]) / np.linalg.norm(tangent) ** 3
        return np.degrees(np.arctan2(tangent[1], tangent[0])), curvature

    left = np.arange(join - count + 1, join + 1)
    right = np.arange(join, join + count)
    jump = np.array([np.subtract(side(row, right), side(row, left)) for row in points])
    return {"fit_stations_per_side": count, "max_abs_tangent_jump_deg": float(np.max(np.abs(jump[:, 0]))),
            "max_abs_curvature_jump_per_mm": float(np.max(np.abs(jump[:, 1])))}


def compare(a, b):
    ap, aj, aa = a
    bp, bj, ba = b
    if not np.isclose(np.hypot(*ap[0, 0, :2]), np.hypot(*bp[0, 0, :2])):
        raise ValueError("incommensurate source radii")
    depth = float(min(ap[:, aj, 2].min(), bp[:, bj, 2].min()))
    angles = np.linspace(0, np.pi / 2, 181)
    z = np.linspace(0, depth, 801)
    r, ref = sections(*a, angles, z), sections(*b, angles, z)
    ar, br = area(r, angles), area(ref, angles)
    delta = r - ref
    normalized = r * np.sqrt(br / ar) - ref
    area_fraction = ar / br - 1
    result = {"matched_core_depth_mm": depth, "max_abs_radial_mm": float(np.max(np.abs(delta))),
              "max_abs_area_fraction_change": float(np.max(np.abs(area_fraction))),
              "area_fraction_change_at_join": float(area_fraction[-1]),
              "core_shape_equal": bool(aj == bj and np.array_equal(ap[:, :aj + 1], bp[:, :bj + 1])),
              "projected_apex_width_height_mm": [
                  [float(2 * np.linalg.norm(p[i, p[i, :, 2].argmax(), :2])) for i in (0, -1)]
                  for p in (ap, bp)],
              "max_abs_area_normalized_radial_mm": float(np.max(np.abs(normalized))),
              "azimuths": {}}
    for j in (0, 45, 90, 135, 180):
        d = delta[j]
        marked = np.flatnonzero(np.abs(d) >= 1)
        intervals = np.split(marked, np.flatnonzero(np.diff(marked) > 1) + 1)
        last = intervals[-1]
        result["azimuths"][str(np.degrees(angles[j]))] = {
            "signed_at_0_4_0_6_0_8L_mm": np.interp(depth * np.array([0.4, 0.6, 0.8]), z, d).tolist(),
            "rms_mm": float(np.sqrt(np.mean(d ** 2))), "signed_integral_mm2": float(np.trapezoid(d, z)),
            "last_contiguous_interval_abs_ge_1mm": z[last[[0, -1]]].tolist() if last.size else None}
    result["angular_width_at_0_6L_abs_ge_1mm_deg_in_quadrant"] = float(
        np.degrees(np.trapezoid((np.abs(delta[:, 480]) >= 1).astype(float), angles)))
    return result, (z, angles, r, ref, delta, normalized)


def plot(path, selected):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(len(selected), 3, figsize=(14, 3.6 * len(selected)), layout="constrained")
    for axes_row, (title, data) in zip(axes, selected.items()):
        z, angles, r, ref, delta, normalized = data
        for ax, d, label in zip(axes_row[:2], (delta, normalized), ("Radius difference", "Area-matched radius difference")):
            span = max(1.0, np.max(np.abs(d)))
            view = ax.pcolormesh(z, np.degrees(angles), d, shading="auto", cmap="coolwarm", vmin=-span, vmax=span)
            ax.set(xlabel="Axial depth (mm)", ylabel="Azimuth (deg)", title=f"{title}\n{label}")
            fig.colorbar(view, ax=ax, label="mm")
        ax = axes_row[-1]
        phi = np.linspace(0, 2 * np.pi, 721)
        folded = np.arctan2(np.abs(np.sin(phi)), np.abs(np.cos(phi)))
        for section, color in zip((120, 400, 720), ("#d98f2b", "#23796c", "#434492")):
            for radii, style in ((r, "-"), (ref, "--")):
                s = np.interp(folded, angles, radii[:, section])
                ax.plot(s * np.cos(phi), s * np.sin(phi), style, color=color,
                        label=f"z = {z[section]:.0f} mm" if style == "-" else None)
        ax.set(xlabel="H (mm)", ylabel="V (mm)", title="Sections (dashed = reference)", aspect="equal")
        ax.legend()
    fig.savefig(path, dpi=135)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("controls", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    data, plots, joins = {}, {}, {}
    for cid, control in PAIRS:
        pair = f"{cid} vs {control}"
        a, b = [load(args.controls if (args.controls / name).exists() else args.archive, name)
                for name in (cid, control)]
        data[pair], raw = compare(a, b)
        for name, (pts, index, _) in ((cid, a), (control, b)):
            if name not in joins:
                joins[name] = [seam(pts, index, n) for n in (4, 7)]
        if cid in {"E6_short", "E6_no_lobes", "RX5"}:
            plots[pair] = raw
    historical = json.loads((args.archive / "manifest.json").read_text(encoding="utf-8"))
    hashes = {cid: hashlib.sha256((args.archive / cid / "mesh/mesh.msh").read_bytes()).hexdigest()[:16]
              for cid in historical}
    result = {"historical_case_count": len(historical),
              "historical_mesh_hash_mismatches": [cid for cid, sha in hashes.items() if sha != historical[cid]["mesh_sha16"]],
              "historical_native_duplicate_R3_R5": hashes["R3"] == hashes["R5"],
              "e6_replay_mesh_hash_equal": hashes["E6"] == json.loads(
                  (args.controls / "E6_replay" / "case.json").read_text(encoding="utf-8"))["mesh_sha16"],
              "pairs": data, "emitted_seam_estimates": joins}
    (args.out / "comparison.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    plot(args.out / "sections_residuals.png", plots)
    for pair, row in data.items():
        print(f"{pair}: core_equal={row['core_shape_equal']} max_radial={row['max_abs_radial_mm']:.4f} mm "
              f"join_area_change={100 * row['area_fraction_change_at_join']:.3f}%")


if __name__ == "__main__":
    main()
