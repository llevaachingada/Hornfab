"""Replay native R2 against local ST260-BLD sections and the cited STL, CPU only."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

import numpy as np

from directional_sculpt_v3_fidelity import ROOT, distance, plane_segments, points_with_angle, sha, summarize
from hornlab_search.design.generators import _directional_sculpt_v2 as kernel
from throat_sections import ray_radii, section_segments

CAD_DIR = ROOT / "reference" / "ath_st260_bld"
SECTIONS = ROOT / "runs/throat_sculpt_2026-11-25/reference/bld_stl/angular_radii.npz"
R2 = ROOT / "runs/directional_sculpt_v2_2026-11-28/R2/case.json"
STL_SHA = "55515ded5f2ea9bd5a0f2db831fb9bbc7c54e8549019ec4c03cc8c8a5ad5a218"


def raw_stl(archive):
    # Parse the verified binary member in memory. Keep third-party geometry local.
    with ZipFile(archive) as zipped:
        data = zipped.read("ST260-BLD-mres.stl")
    digest = hashlib.sha256(data).hexdigest()
    if digest != STL_SHA:
        raise ValueError(f"STL digest differs from reference manifest: {digest}")
    count = int(np.frombuffer(data, dtype="<u4", offset=80, count=1)[0])
    dt = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])
    return np.frombuffer(data, dtype=dt, offset=84, count=count)["v"].astype(float)


def run():
    record = json.loads(R2.read_text(encoding="utf-8-sig"))
    if not kernel.implementation_digest().startswith(record["implementation_sha256"]):
        raise ValueError("R2 kernel hash mismatch")
    mesh = raw_stl(CAD_DIR / "ST260-BLD-mres.zip")
    with np.load(SECTIONS) as sections:
        z_cad = sections["z_mm"]
        phis = sections["phi_rad"]
        radii = sections["r_mm"]
    z_archive_max = float(z_cad[-1])
    keep = phis <= np.pi / 2 + 1e-8
    phis, radii = phis[keep], radii[:, keep]
    cad_max = float(mesh[..., 2].max())
    extension = np.unique(np.r_[np.arange(z_archive_max + 0.25, cad_max, 0.25), cad_max - 0.01])
    extended_radii = np.stack([ray_radii(section_segments(mesh, z), phis)[0] for z in extension])
    z_cad, radii = np.r_[z_cad, extension], np.vstack([radii, extended_radii])
    laws = record["resolved_spec"]["laws"]
    r0 = record["resolved_spec"]["r0"]
    output = {"source_member_sha256": STL_SHA, "sections_sha256": sha(SECTIONS), "case_sha256": sha(R2),
              "max_cad_axial_mm": cad_max, "archived_sections_max_mm": z_archive_max,
              "new_stl_section_z_minmax_mm": extension[[0, -1]].tolist(), "by_rotation_deg": {}}
    for rot in (0., np.pi/2):
        errors, locations, summary = [], [], {}
        maxima, matched_maxima = [], []
        eligible = 0
        for column, phi in enumerate(phis):
            p = np.arctan2(abs(np.sin(phi + rot)), abs(np.cos(phi + rot)))
            _, z, r = kernel._rosse_dense(kernel.row_params(laws, p, r0))
            j = int(np.argmax(z))
            maxima.append(z[j])
            within_model = z_cad <= z[j]
            eligible += int(within_model.sum())
            valid = within_model & np.isfinite(radii[:, column])
            matched_maxima.append(float(z_cad[valid][-1]))
            rv = np.interp(z_cad[valid], z[:j+1], r[:j+1])
            errors.extend(rv - radii[valid, column])
            locations.extend(points_with_angle(np.c_[rv, z_cad[valid]], phi))
            if any(abs(np.degrees(phi) - a) < 1e-8 for a in (0., 22.5, 45., 67.5, 90.)):
                sec = plane_segments(mesh, phi)
                returned = np.column_stack([r[j:], z[j:]])[::4]
                summary[f"{np.degrees(phi):.1f}"] = {
                    "model_aperture_z_mm": float(z[j]),
                    "model_terminal_z_mm": float(z[-1]),
                    "model_return_to_nearest_CAD_surface_mm": summarize(
                        distance(returned, sec), points_with_angle(returned, phi))}
        values, points = np.asarray(errors), np.asarray(locations)
        near = points[:, 2] <= 50.
        output["by_rotation_deg"][str(int(np.degrees(rot)))] = {
            "model_aperture_z_minmax_mm": [float(min(maxima)), float(max(maxima))],
            "last_matched_z_minmax_mm": [min(matched_maxima), max(matched_maxima)],
            "missing_cad_ray_within_model": eligible - len(values),
            "forward_intersection_only": summarize(values, points, signed=True),
            "forward_z_lte_50_mm": summarize(values[near], points[near], signed=True),
            "forward_z_gt_50_mm": summarize(values[~near], points[~near], signed=True),
            "new_forward_z_gt_archive_mm": summarize(values[points[:, 2] > z_archive_max],
                                                       points[points[:, 2] > z_archive_max], signed=True),
            "return_proximity_only": summary,
        }
    return output


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    result = run()
    with args.out.open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=1, allow_nan=False)
        stream.write("\n")
    print(f"CAD axial max {result['max_cad_axial_mm']:.4f} mm")
    print(f"New STL ray sections {result['new_stl_section_z_minmax_mm']}")
    for rot, d in result["by_rotation_deg"].items():
        f = d["forward_intersection_only"]
        e = d["forward_z_gt_50_mm"]
        print(f"{rot} deg: aperture z {d['model_aperture_z_minmax_mm'][0]:.4f}..{d['model_aperture_z_minmax_mm'][1]:.4f} mm, "
              f"full shared forward RMS {f['rms_mm']:.4f} max {f['max_abs_mm']:.4f} mm, "
              f"z > 50 mm RMS {e['rms_mm']:.4f}, max {e['max_abs_mm']:.4f} mm, n={f['n']}")
        g = d["new_forward_z_gt_archive_mm"]
        print(f"extension: RMS {g['rms_mm']:.4f}, max {g['max_abs_mm']:.4f} mm, n={g['n']}; "
              f"last matched z {d['last_matched_z_minmax_mm']}; missing CAD rays {d['missing_cad_ray_within_model']}")
        if d["return_proximity_only"]:
            print({p: round(x["model_return_to_nearest_CAD_surface_mm"]["max_abs_mm"], 4)
                   for p, x in d["return_proximity_only"].items()})


if __name__ == "__main__":
    main()
