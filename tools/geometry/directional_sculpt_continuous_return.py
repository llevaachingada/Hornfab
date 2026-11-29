"""CPU-only independent-return seam trial on a frozen directional-sculpt recipe."""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.geometry import directional_sculpt_v3 as preview
from tools.geometry.directional_sculpt_v3_compare import seam

previous = preview.prior.K


def mirrored_law(law, psi):
    """Smooth pi-periodic sum across both principal symmetry planes."""
    if not isinstance(law, dict) or not law.get("lobes"):
        return previous.angular_law(law, psi)
    value = previous.angular_law({k: v for k, v in law.items() if k != "lobes"}, psi)
    for lobe in law["lobes"]:
        centre = math.radians(lobe["psi_deg"])
        width = math.radians(lobe["width_deg"])
        copies = math.ceil(9 * width / np.pi) + 2
        offsets = np.arange(-copies, copies + 1) * np.pi

        def window(p):
            p = np.remainder(p, np.pi)[..., None]
            return sum(np.sum(np.exp(-0.5 * ((p - offset - offsets) / width) ** 2), axis=-1)
                       for offset in (-centre, centre))

        value = value + lobe["amp"] * window(psi) / window(centre)
    return value


def forward(params, angle, entry):
    t, z, r = previous._rosse_dense(params)
    curve = CubicSpline(t, np.column_stack([z, r]), axis=0)

    def event(u):
        tangent = curve(u, 1)
        return np.arctan2(tangent[..., 1], tangent[..., 0]) - angle

    hits = np.flatnonzero(event(t) >= 0)
    if hits.size == 0 or hits[0] < 20:
        raise ValueError("no resolved independent roll-on crossing")
    j = int(hits[0])
    tj = brentq(event, t[j - 1], t[j], xtol=1e-14)
    z, r = curve(np.r_[t[t < tj], tj]).T
    if not np.all(np.diff(z) > 0):
        raise ValueError("forward branch must advance to independent roll-on")
    if entry:
        length = float(entry["length_mm"])
        if length >= 0.5 * z[-1]:
            raise ValueError("driver transition extends beyond half the forward branch")
        transform = preview.native.native_entry(z, r, params["r0"], length, float(entry.get("angle_deg", 2.0)))
        mask = z < length
        r[mask] = transform(z[mask])
    if np.any(r <= 0):
        raise ValueError("nonpositive forward radius")
    return z, r, tj, curve(tj, 1), curve(tj, 2)


def rounded_return(z, r, theta, k0, rho, end, requested_blend):
    """Preserve signed seam curvature and integrate smoothstep curvature analytically for tangent."""
    k1 = 1 / rho
    turn = end - theta
    if turn <= 0:
        raise ValueError("end angle must exceed the actual post-stretch roll-on angle")
    rate = (k0 + k1) / 2
    blend = min(requested_blend, 0.5 * turn / rate) if rate > 0 else requested_blend
    blend_turn = blend * rate
    total = blend + (turn - blend_turn) / k1
    s = np.linspace(0, total, 4001)
    theta_s = theta + np.where(s < blend,
                              k0 * s + (k1 - k0) * blend * previous._G(s / blend),
                              blend_turn + k1 * (s - blend))
    if np.any(theta_s <= 0):
        raise ValueError("signed return reverses radial advance near the seam")
    return (z + cumulative_trapezoid(np.cos(theta_s), s, initial=0),
            r + cumulative_trapezoid(np.sin(theta_s), s, initial=0), blend)


def continuous_rows(spec):
    r0 = float(spec["r0"])
    preview.native.validate(spec, r0)
    if spec.get("slot") is not None or spec["return"].get("native"):
        raise ValueError("continuous independent-return trial requires independent return and no slot")
    angular = np.linspace(0, np.pi / 2, 1441)
    for key, law in spec["laws"].items():
        value = mirrored_law(law, angular)
        if (not np.isfinite(value).all() or (key in {"a", "a0"} and np.max(np.abs(value)) >= 90)
                or (key in {"R", "q", "k", "b"} and np.min(value) <= 0)):
            raise ValueError(f"periodic law {key} leaves the validated angular range")
    psis = np.linspace(0, np.pi / 2, spec["n_phi"])
    params = [dict({key: float(mirrored_law(value, psi)) for key, value in spec["laws"].items()}, r0=r0)
              for psi in psis]
    angle = math.radians(spec["join_deg"])
    core = [forward(p, angle, spec.get("entry")) for p in params]
    plane = spec.get("front_plane")
    plane = max(z[-1] for z, *_ in core) if plane == "max" else plane
    ret = spec["return"]
    rows, records = [], []
    for psi, (z, r, tj, first, second) in zip(psis, core):
        scale = float(plane) / z[-1] if plane is not None else 1.0
        z = z * (1 + (scale - 1) * previous._S(z / z[-1]))
        if not np.all(np.diff(z) > 0):
            raise ValueError("front-plane stretch is not monotone")
        # The first two endpoint derivatives of smoothstep vanish at u = 1.
        first = first * [scale, 1]
        second = second * [scale, 1]
        theta = math.atan2(first[1], first[0])
        k0 = (first[0] * second[1] - first[1] * second[0]) / np.linalg.norm(first) ** 3
        rho = float(mirrored_law(ret["rho_mm"], psi))
        if not math.isfinite(rho) or rho <= 0:
            raise ValueError("periodic return radius must remain positive")
        rz, rr, blend = rounded_return(z[-1], r[-1], theta, k0, rho, math.radians(ret["end_deg"]), ret["blend_mm"])
        f, g = previous._arc(z, r), previous._arc(rz, rr)
        core_stations = np.linspace(0, 1, spec["n_core"] + 1) ** spec["station_gamma"]
        return_stations = np.linspace(0, 1, spec["n_ret"] + 1)[1:]
        rows.append(tuple(np.r_[np.interp(core_stations * f[-1], f, a),
                                np.interp(return_stations * g[-1], g, b)] for a, b in ((z, rz), (r, rr))))
        records.append({"psi_deg": math.degrees(psi), "join_t": tj, "seam_angle_deg": math.degrees(theta),
                        "seam_curvature_per_mm": float(k0), "return_blend_mm": blend})
    return rows, psis, records


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("bank", type=Path)
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--case", default="E6_replay")
    args = p.parse_args()
    bank = yaml.safe_load(args.bank.read_text(encoding="utf-8"))
    case = next(c for c in bank["cases"] if c["id"] == args.case)
    spec = case["spec"]
    rows, psi, records = continuous_rows(spec)
    join, wall = spec["n_core"], spec["wall_thickness_mm"]
    meta = {"family": "grid", "rows_type": "directional-sculpt-continuous-return-trial",
            "source_auto_angle_deg": float(spec["entry"].get("angle_deg", 2)),
            "wall_thickness_mm": wall}
    grid = preview.prior.grid
    inner, meta = grid._build_rows_grid(rows, psi, join + spec["n_ret"], meta, resample=False)
    outer = grid.grid_outer_points(inner, wall)
    cfg = preview.prior.load_config(preview.prior.ROOT / bank["mesh_config"])
    args.out.mkdir(parents=True, exist_ok=False)
    np.savez_compressed(args.out / "rows.npz", inner=inner, outer=outer, psis=psi)
    descriptors, _ = preview.prior.descriptors(inner, outer, psi, spec["r0"])
    result = {"core_join_station": join, "schema": meta["rows_type"], "seam_rows": records,
              "resolved_spec": spec, "descriptors": descriptors, "code_sha256": preview.digest(__file__),
              "mesh_f_max_hz": 8000, "mesh_epw": 6,
              "emitted_seam_estimates": [seam(inner, join, n) for n in (4, 7)]}
    try:
        result["min_self_approach_grid_proxy_mm"] = float(grid.check_self_approach(inner, outer, wall))
        mesh, _ = preview.prior.mesh_geo({"inner_points": inner, "outer_points": outer,
                                        "meta": meta, "wall_thickness_mm": wall},
                                       cfg, args.out / "mesh", "verify", 6, 0.5, 8000)
        sha = preview.digest(args.out / "mesh/mesh.msh")
        result.update(status="meshed", triangles=mesh.n_triangles, throat_res_scale=0.5,
                      mesh_sha256=sha, mesh_sha16=sha[:16])
    except Exception as exc:
        result.update(status="refused", error=f"{type(exc).__name__}: {exc}")
    (args.out / "case.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print({k: v for k, v in result.items() if k not in ("seam_rows", "resolved_spec", "descriptors")})
    return int(result["status"] != "meshed")


if __name__ == "__main__":
    raise SystemExit(main())
