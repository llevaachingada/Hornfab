"""P0 field-evaluation proof for trace-based field reconstruction (CPU only; reads archived traces, no solve).

Brief: docs/research/typologies/rx_freestanding_2026-11-28/03_FIELD_DIAGNOSTICS_AND_EXPERIMENT_MATRIX.md s1 P0.
Uses hornlab_search.solve.traces.field_from_traces (exact boundary-integral evaluation) on an archived traced verify
solve and checks, with expected answers written before running:

1. far-field parity: reconstructed H/V cuts at the solve distance vs the stored Response.p_h / p_v
   (expect < 0.1 dB and < 1 deg away from nulls; tests/test_solve_traces.py asserts the dB part);
2. extinction inside the solid: the closed boundary's representation formula must give ~0 pressure INSIDE the shell
   (between the air-facing wall and the outer shell) and O(1) pressure just outside it in the air. Points are offset
   +/- d along each sampled face normal (d = 0.4 / 0.8 / 1.2 / 1.5 mm, mid-wall at 1.5 mm for a 3 mm shell); the side
   with ~0 field is the solid. Reported as the median |p_solid| / |p_air| per offset (expect << 1, worsening as d -> 0
   where near-singular quadrature fails);
3. interior axis: pressure along z from just in front of the source to 3 x depth outside the mouth (expect finite,
   continuous through the mouth plane, no spikes), magnitude and unwrapped phase.

    .venv\\Scripts\\python.exe tools/analysis/field_trace_validation.py runs/m3_wp5a/hv/traces.npz --response runs/m3_wp5a/hv/run/designs/fed761193da7/response.npz --out docs/evidence/directional_sculpt_v2_2026-11-28/field_validation.json
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from hornlab_search.solve import traces as T  # noqa: E402

FREQS_PICK = (1000.0, 4000.0, 8000.0, 12000.0)


def db(x):
    return 20 * np.log10(np.maximum(np.abs(x), 1e-30))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("traces")
    ap.add_argument("--response", required=True)
    ap.add_argument("--distance-m", type=float, default=10.0)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    tr = dict(np.load(a.traces, allow_pickle=True))
    tr = {k: (v.item() if v.ndim == 0 else v) for k, v in tr.items()}
    resp = np.load(a.response, allow_pickle=True)
    have = np.asarray(tr["freqs_hz"])
    freqs = np.array([have[int(np.argmin(np.abs(have - f)))] for f in FREQS_PICK])
    out = {"traces": a.traces, "mesh_path": tr["mesh_path"], "symmetry_plane": tr["symmetry_plane"],
           "freqs_hz": freqs.tolist(), "convention": "unit normal acceleration, exp(-i omega t); metres"}
    # 1. far-field parity
    ang = np.asarray(resp["h_angles_deg"])
    pts = np.vstack([T.cut_points(ang, a.distance_m, "horizontal"), T.cut_points(np.asarray(resp["v_angles_deg"]),
                                                                                 a.distance_m, "vertical")])
    rec = T.field_from_traces(tr, pts, freqs)
    rows = []
    for i, f in enumerate(freqs):
        k = int(np.argmin(np.abs(np.asarray(resp["freqs_hz"]) - f)))
        ref = np.concatenate([resp["p_h"][k], resp["p_v"][k]])
        good = db(ref) > db(ref).max() - 30.0
        ddb = np.abs(db(rec[i]) - db(ref))
        dph = np.degrees(np.abs(np.angle(rec[i] / ref)))
        rows.append({"f_hz": float(f), "max_ddb": float(ddb.max()), "max_dphase_deg_away_from_nulls": float(dph[good].max())})
    out["far_field_parity"] = rows
    # 2. extinction inside the solid shell
    P, F, N = tr["points"], tr["face_centroids"], tr["face_normals"]
    rng = np.random.default_rng(0)
    z = F[:, 2]
    sel = np.where((z > np.percentile(z, 30)) & (z < np.percentile(z, 70)))[0]
    sel = rng.choice(sel, size=min(60, sel.size), replace=False)
    ext = []
    for dmm in (0.4, 0.8, 1.2, 1.5):
        d = dmm * 1e-3
        plus = F[sel] + d * N[sel]
        minus = F[sel] - d * N[sel]
        pp = T.field_from_traces(tr, plus, freqs[:2])
        pm = T.field_from_traces(tr, minus, freqs[:2])
        for i, f in enumerate(freqs[:2]):
            a_p, a_m = np.abs(pp[i]), np.abs(pm[i])
            solid_is_minus = np.median(a_m) < np.median(a_p)
            s, air = (a_m, a_p) if solid_is_minus else (a_p, a_m)
            ext.append({"offset_mm": dmm, "f_hz": float(f), "solid_side": "-normal" if solid_is_minus else "+normal",
                        "median_ratio_solid_over_air": float(np.median(s / air)),
                        "p90_ratio": float(np.percentile(s / air, 90))})
    out["extinction_inside_solid"] = ext
    # 3. interior axis
    zmax = float(P[:, 2].max())
    zs = np.linspace(0.002, 3.0 * zmax, 240)
    axis = np.column_stack([np.zeros_like(zs) + 1e-4, np.zeros_like(zs) + 1e-4, zs])
    pa = T.field_from_traces(tr, axis, freqs)
    jumps = []
    for i, f in enumerate(freqs):
        L = db(pa[i])
        jumps.append({"f_hz": float(f), "max_step_db_between_samples": float(np.max(np.abs(np.diff(L)))),
                      "finite": bool(np.isfinite(pa[i]).all()), "mouth_z_m": zmax,
                      "level_db_at_mouth_minus_inside_10mm": float(L[np.argmin(np.abs(zs - zmax))] -
                                                                   L[np.argmin(np.abs(zs - (zmax - 0.01)))])})
    out["interior_axis"] = jumps
    np.savez_compressed(Path(a.out).with_suffix(".npz"), z_axis_m=zs, p_axis=pa, freqs_hz=freqs)
    Path(a.out).write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
