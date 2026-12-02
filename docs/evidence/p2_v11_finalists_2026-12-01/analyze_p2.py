r"""P2 analysis (CPU): mesh convergence at 8 kHz and the 4-16 kHz extended-band pairs, per the predeclared README.

Reuses ``tools/analysis/mesh_acoustic_ab.compare_arm`` (the frozen-criteria comparison behind W7.1 /
dt_calibration_compare) and ``objective.replay.replay_run_dir`` for V11 J per tier. Adds band-limited maxima, lobe
topology and the 4-8 kHz overlap with the stored native screen solve. Read-only on runs/.

    .venv\Scripts\python.exe -B docs/evidence/p2_v11_finalists_2026-12-01/analyze_p2.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools" / "analysis"))
HERE = Path(__file__).resolve().parent
P2 = ROOT / "runs" / "p2_v11_finalists_2026-12-01"
CANON = ROOT / "examples/briefs/cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml"
CRIT = {"on_axis_max_abs_db": 0.20, "di_max_abs_db": 0.15, "bw_h_max_abs_deg": 1.0, "bw_v_max_abs_deg": 1.0,
        "z_real_max_abs": 0.03}
NATIVE = {"q10": ("runs/20261201T024748Z-screen-89897f", "884b10da3d16"),
          "v04": ("runs/20261201T025228Z-screen-b86d37", "5c54310f27b4"),
          "v03": ("runs/20261201T025145Z-screen-7b62a0", "4e895c84c00b")}
CONV = {"q10": ["e8", "e10", "e12"], "v04": ["e8", "e12"], "v03": ["e8", "e12"]}
HF = {"q10": ("hf16_e5", "hf16_e6"), "v04": ("hf16_e6", "hf16_e8"), "v03": ("hf16_e6", "hf16_e8")}
BANDS_HF = ((4000, 8000), (8000, 12000), (12000, 16000.5))


def load_arm(run: Path, h: str) -> dict:
    from hornlab_search.search.evaluate import metrics_from_json
    from hornlab_search.solve.cache import load_response
    d = run / "designs" / h
    if not (d / "response.npz").exists():
        return {"run": run.relative_to(ROOT).as_posix(), "status": "missing"}
    st = json.loads((d / "status.json").read_text())
    mm = json.loads((d / "mesh_meta.json").read_text())
    return {"run": run.relative_to(ROOT).as_posix(), "status": "ok", "J_native_identity": st.get("objective"),
            "terms": st.get("terms"), "response": load_response(d / "response.npz"),
            "metrics": metrics_from_json(json.loads((d / "metrics.json").read_text())),
            "n_triangles": mm["result"]["n_triangles"], "res_mm": mm["result"]["res_mm"],
            "seconds": st.get("seconds")}


def p2_runs() -> dict:
    """config name -> (run dir, design hash) for every P2 run that produced a row."""
    out = {}
    # The first two jobs ran with a private --runs-dir (which relocated the GPU lock); the rest run under runs/.
    for run in sorted((P2 / "runs").glob("*")) + sorted((ROOT / "runs").glob("2026120*-screen-*")):
        if not (run / "config.yaml").exists():
            continue
        name = yaml.safe_load((run / "config.yaml").read_text(encoding="utf-8"))["name"]
        if not str(name).startswith("p2_"):
            continue
        ds = [d.name for d in (run / "designs").glob("*") if (d / "response.npz").exists()]
        out[name] = (run, ds[0] if len(ds) == 1 else None, ds)
    return out


def band_max(freqs, a, b, lo, hi):
    f = np.asarray(freqs, float)
    m = (f >= lo) & (f <= hi)
    if not m.any():
        return None
    d = np.abs(np.asarray(a, float)[m] - np.asarray(b, float)[m])
    return float(np.nanmax(d)) if d.size else None


def lobes(spl_db, angles):
    """Local maxima of |p| over 0..90 deg per frequency (main lobe counts as 1; >1 = side lobes)."""
    ang = np.asarray(angles, float)
    sel = (ang >= -1e-9) & (ang <= 90 + 1e-9)
    out = []
    for row in np.asarray(spl_db, float)[:, sel]:
        x = row - row.max()
        peaks = [i for i in range(len(x)) if (i == 0 or x[i] > x[i - 1]) and (i == len(x) - 1 or x[i] >= x[i + 1])
                 and x[i] > -20.0]
        out.append(len(peaks))
    return out


def compare(a: dict, ref: dict, label: str, ref_label: str, bands=None) -> dict:
    import mesh_acoustic_ab as mab
    row = mab.compare_arm({"arm": label, "response": a["response"], "metrics": a["metrics"], "rear_res_factor": 1.5,
                           "epw_multiplier": None, "n_triangles": a["n_triangles"], "n_vertices": None,
                           "dof_estimate": None, "n_dof_solved": None, "mesh_seconds": None, "solve_seconds": None},
                          {"arm": ref_label, "response": ref["response"], "metrics": ref["metrics"]})
    fails = [k for k, lim in CRIT.items() if row.get(k) is not None and row[k] > lim]
    row["criteria_full_grid"] = "PASS" if not fails else "FAIL:" + ",".join(fails)
    f = a["response"].freqs_hz
    am, rm = a["metrics"], ref["metrics"]
    for lo, hi in (bands or ((500, 8000.5),)):
        tag = f"{lo / 1000:g}-{round(min(hi, 16000) / 1000):g}k"
        sub = {"on_axis": band_max(f, am.on_axis_db, rm.on_axis_db, lo, hi), "di": band_max(f, am.di_db, rm.di_db, lo, hi),
               "bw_h": band_max(f, am.bw_h_deg, rm.bw_h_deg, lo, hi), "bw_v": band_max(f, am.bw_v_deg, rm.bw_v_deg, lo, hi),
               "z_real": band_max(f, am.z_throat_real, rm.z_throat_real, lo, hi)}
        lim = dict(zip(sub, CRIT.values()))
        bad = [k for k, v in sub.items() if v is not None and v > lim[k]]
        sub["criteria"] = "PASS" if not bad else "FAIL:" + ",".join(bad)
        row[f"band_{tag}"] = sub
    return row


def v11_replay(run_rel: str, h: str):
    from hornlab_search.objective.replay import replay_run_dir
    r = replay_run_dir(ROOT / run_rel, h, brief=str(CANON)).to_dict()
    return (r["terms"] or {}).get("J_acoustic", r["j"]) if r["status"] == "exact_complete" else r["status"]


def main() -> int:
    runs = p2_runs()
    res = {"conv_8k": {}, "hf_16k": {}, "identity": {}}
    for case, (nrun, h) in NATIVE.items():
        arms = {"e8": load_arm(ROOT / nrun, h) | {"run": nrun}}
        for arm in CONV[case][1:] + list(HF[case]):
            name = f"p2_{case}__{arm}"
            if name not in runs:
                arms[arm] = {"status": "not_run"}
                continue
            run, dh, ds = runs[name]
            res["identity"][name] = {"design_hashes": ds, "matches_native": ds == [h]}
            arms[arm] = load_arm(run, h) if dh == h else {"status": f"hash_mismatch {ds}"}
        # A: 8 kHz convergence, reference = finest solved tier
        solved = [k for k in CONV[case] if arms[k].get("status") == "ok"]
        conv = {"tiers": {}}
        for k in solved:
            conv["tiers"][k] = {"n_triangles": arms[k]["n_triangles"], "res_mm": arms[k]["res_mm"],
                                "J_native_identity": arms[k]["J_native_identity"],
                                "J_v11_canonical": v11_replay(arms[k]["run"], h),
                                "solve_s": (arms[k]["seconds"] or {}).get("solve")}
        if len(solved) >= 2:
            ref = solved[-1]
            conv["reference"] = ref
            conv["vs_ref"] = {k: compare(arms[k], arms[ref], k, ref) for k in solved[:-1]}
        res["conv_8k"][case] = conv
        # B: HF pair, reference = finer arm
        lo_arm, hi_arm = HF[case]
        hf = {"arms": {}}
        for k in (lo_arm, hi_arm):
            a = arms.get(k, {})
            if a.get("status") != "ok":
                hf["arms"][k] = {"status": a.get("status")}
                continue
            r, m = a["response"], a["metrics"]
            hf["arms"][k] = {"n_triangles": a["n_triangles"], "res_mm": a["res_mm"], "solve_s": (a["seconds"] or {}).get("solve"),
                             "freqs_hz": [round(float(x)) for x in r.freqs_hz],
                             "bw_h_deg": np.round(m.bw_h_deg, 1).tolist(), "bw_v_deg": np.round(m.bw_v_deg, 1).tolist(),
                             "di_db": np.round(m.di_db, 2).tolist(), "on_axis_db": np.round(m.on_axis_db, 2).tolist(),
                             "lobes_h": lobes(r.spl_h_db, r.h_angles_deg), "lobes_v": lobes(r.spl_v_db, r.v_angles_deg)}
            # 4-8 kHz overlap with the stored native 8 kHz screen solve (different mesh; interpolated, informative)
            nat = arms["e8"]["metrics"]
            f = np.asarray(r.freqs_hz, float)
            mk = f <= 8000.5
            hf["arms"][k]["overlap_4_8k_vs_native_screen"] = {
                q: float(np.nanmax(np.abs(np.interp(f[mk], nat.freqs_hz, getattr(nat, q)) - getattr(m, q)[mk])))
                for q in ("bw_h_deg", "bw_v_deg", "di_db")}
        if all(hf["arms"][k].get("res_mm") for k in (lo_arm, hi_arm)):
            hf["pair"] = compare(arms[lo_arm], arms[hi_arm], lo_arm, hi_arm, bands=BANDS_HF)
        res["hf_16k"][case] = hf
        # Rear-shell coarsening (owner direction 00:20): rear 4.0 vs rear 1.5 at the SAME EPW.
        for epw_tag in ("e8", "e12"):
            name = f"p2_{case}__{epw_tag}_r4"
            ref = arms.get(epw_tag)
            if name not in runs or not ref or ref.get("status") != "ok":
                continue
            run, dh, ds = runs[name]
            res["identity"][name] = {"design_hashes": ds, "matches_native": ds == [h]}
            r4 = load_arm(run, h) if dh == h else {"status": "hash_mismatch"}
            if r4.get("status") != "ok":
                continue
            row = compare(r4, ref, f"{epw_tag}_r4", f"{epw_tag}_r1.5")
            row["n_triangles_r4"], row["n_triangles_r1.5"] = r4["n_triangles"], ref["n_triangles"]
            row["solve_s_r4"], row["solve_s_r1.5"] = (r4["seconds"] or {}).get("solve"), (ref["seconds"] or {}).get("solve")
            row["J_v11_r4"], row["J_v11_r1.5"] = v11_replay(r4["run"], h), v11_replay(ref["run"], h)
            res.setdefault("rear4", {})[f"{case}_{epw_tag}"] = row
    (HERE / "RESULTS.json").write_text(json.dumps(res, indent=1, default=float))
    # console summary
    for case, c in res["conv_8k"].items():
        print(f"[{case}] 8k tiers: " + ", ".join(f"{k} J_v11={v['J_v11_canonical'] if isinstance(v['J_v11_canonical'], str) else round(v['J_v11_canonical'], 4)} tri={v['n_triangles']}" for k, v in c["tiers"].items()))
        for k, row in (c.get("vs_ref") or {}).items():
            b = row["band_0.5-8k"]
            print(f"   {k} vs {c['reference']}: 0.5-8k ax {b['on_axis']:.3f} di {b['di']:.3f} bwH {b['bw_h']:.2f} bwV {b['bw_v']:.2f} "
                  f"z {b['z_real']:.4f} -> {b['criteria']} (full grid {row['criteria_full_grid']})")
    for case, hf in res["hf_16k"].items():
        print(f"[{case}] HF arms: " + ", ".join(f"{k}:{v.get('status', 'ok')}" for k, v in hf["arms"].items()))
        if "pair" in hf:
            for tag in ("4-8k", "8-12k", "12-16k"):
                b = hf["pair"][f"band_{tag}"]
                print(f"   {tag}: ax {b['on_axis']:.3f} di {b['di']:.3f} bwH {b['bw_h']:.2f} bwV {b['bw_v']:.2f} z {b['z_real']:.4f} -> {b['criteria']}")
    for k, row in (res.get("rear4") or {}).items():
        b = row["band_0.5-8k"]
        print(f"[rear4 {k}] tri {row['n_triangles_r1.5']} -> {row['n_triangles_r4']}, solve {row['solve_s_r1.5']} -> "
              f"{row['solve_s_r4']} s, J_v11 {row['J_v11_r1.5']:.4f} -> {row['J_v11_r4']:.4f}; ax {b['on_axis']:.3f} di "
              f"{b['di']:.3f} bwH {b['bw_h']:.2f} bwV {b['bw_v']:.2f} z {b['z_real']:.4f} -> {b['criteria']}")
    print("identity:", {k: v["matches_native"] for k, v in res["identity"].items()})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
