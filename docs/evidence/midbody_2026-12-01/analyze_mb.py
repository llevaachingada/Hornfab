r"""Score the mid-body arms against the owner's experimental acceptance targets (CPU, read-only).

Same dense 1/12-oct grid + rear 4 mesh for every arm and its neutral control. Targets (2026-12-01, experimental, not gates):
H(1.37 kHz) and H(1.76 kHz) in 75-85 deg; H(6.3k), H(8k) preserved; no material V degradation; no material loading
degradation; no new lobes/resonances; no growth. Also reports the minimum H over 1.0-2.5 kHz and its frequency so a dip
that merely moved between samples is caught.

    .venv\Scripts\python.exe -B docs/evidence/midbody_2026-12-01/analyze_mb.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
NB = ROOT / "examples/briefs/cd_v11_2026-11-20/room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml"
TOL = {"v_dev_deg": 3.0, "load_rel": 0.10, "hf_drop_deg": 2.0, "notch_db": 1.0}


def runs():
    out = {}
    for cfg in sorted((ROOT / "runs").glob("2026120*-screen-*/config.yaml")):
        n = yaml.safe_load(cfg.read_text(encoding="utf-8"))["name"]
        if str(n).startswith("mb_"):
            ds = [d for d in (cfg.parent / "designs").glob("*") if (d / "metrics.json").exists()]
            if ds:
                out[n] = (cfg.parent, ds[0].name)
    return out


def lobes_notch(run, h, m):
    from hornlab_search.solve.cache import load_response
    r = load_response(Path(run) / "designs" / h / "response.npz")
    mx = []
    for spl, ang in ((r.spl_h_db, r.h_angles_deg), (r.spl_v_db, r.v_angles_deg)):
        sel = (np.asarray(ang) >= 0) & (np.asarray(ang) <= 90)
        best = 1
        for row in np.asarray(spl)[:, sel]:
            x = row - row.max()
            pk = [i for i in range(len(x)) if (i == 0 or x[i] > x[i - 1]) and (i == len(x) - 1 or x[i] >= x[i + 1])
                  and x[i] > -6.0]
            best = max(best, len(pk))
        mx.append(best)
    a = np.asarray(m["on_axis_db"], float)
    d = [min(a[i - 1], a[i + 1]) - a[i] for i in range(1, len(a) - 1) if a[i] < a[i - 1] and a[i] < a[i + 1]]
    return mx, (max(d) if d else 0.0)


def main() -> int:
    from hornlab_search.objective.replay import load_brief_context, replay_run_dir
    nb = load_brief_context(NB)
    R = runs()
    rows = {}
    for name, (run, h) in R.items():
        m = json.loads((Path(run) / "designs" / h / "metrics.json").read_text())
        st = json.loads((Path(run) / "designs" / h / "status.json").read_text())
        rep = replay_run_dir(run, h, brief=nb).to_dict()
        t = rep["terms"] or {}
        f = np.asarray(m["freqs_hz"], float)
        bh, bv = np.asarray(m["bw_h_deg"], float), np.asarray(m["bw_v_deg"], float)
        band = (f >= 1000) & (f <= 2500)
        (lh, lv), notch = lobes_notch(run, h, m)
        sf = st.get("size_feasibility") or {}
        rows[name] = {"J": t.get("J_acoustic", rep["j"]), "load": t.get("load"), "constancy": t.get("constancy"),
                      "dislope": t.get("dislope"), "H1370": float(np.interp(1370, f, bh)),
                      "H1760": float(np.interp(1760, f, bh)), "Hmin_1_2p5k": float(bh[band].min()),
                      "f_Hmin": float(f[band][np.argmin(bh[band])]), "H6300": float(np.interp(6300, f, bh)),
                      "H8000": float(np.interp(8000, f, bh)), "f": f.tolist(), "bh": bh.tolist(), "bv": bv.tolist(),
                      "z_re": m.get("z_throat_real"), "lobes_h": lh, "lobes_v": lv, "notch_db": round(notch, 2),
                      "dims": [round(sf.get(k, 0), 1) for k in ("width_mm", "height_mm", "depth_mm")]}
    out = {"rows": rows, "verdicts": {}}
    for name, r in rows.items():
        parent = name.split("__")[0]
        ctl = next((v for k, v in rows.items() if k.startswith(parent) and "neutral" in k), None)
        if ctl is None or "neutral" in name:
            continue
        vdev = float(np.max(np.abs(np.asarray(r["bv"]) - np.asarray(ctl["bv"]))[np.asarray(r["f"]) >= 1500]))
        zr, zc = np.asarray(r["z_re"], float), np.asarray(ctl["z_re"], float)
        sel = (np.asarray(r["f"]) >= 500) & (np.asarray(r["f"]) <= 2000)
        load_rel = float(np.mean(zr[sel]) / np.mean(zc[sel]) - 1.0)
        checks = {
            "H1370_in_75_85": 75 <= r["H1370"] <= 85, "H1760_in_75_85": 75 <= r["H1760"] <= 85,
            "Hmin_1_2p5k_ge_75": r["Hmin_1_2p5k"] >= 75,
            "H6300_preserved": r["H6300"] >= ctl["H6300"] - TOL["hf_drop_deg"],
            "H8000_preserved": r["H8000"] >= ctl["H8000"] - TOL["hf_drop_deg"],
            "V_no_material_change": vdev <= TOL["v_dev_deg"],
            "loading_no_material_loss": load_rel >= -TOL["load_rel"],
            "no_new_lobes": r["lobes_h"] <= ctl["lobes_h"] and r["lobes_v"] <= ctl["lobes_v"],
            "no_new_notch": r["notch_db"] <= max(ctl["notch_db"], 0.0) + TOL["notch_db"],
            "no_growth": all(a <= b + 0.5 for a, b in zip(r["dims"], ctl["dims"])),
        }
        checks = {k: bool(v) for k, v in checks.items()}
        out["verdicts"][name] = {"vs": parent, "V_max_dev_deg": round(vdev, 2), "loading_rel_500_2k": round(load_rel, 3),
                                 "checks": checks, "pass_all": all(checks.values())}
    (HERE / "RESULTS.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"{'arm':26s} {'J':>6s} {'H1.37':>6s} {'H1.76':>6s} {'Hmin1-2.5k@f':>14s} {'H6.3':>5s} {'H8':>5s} {'Vdev':>5s} {'load%':>6s} lobes notch")
    for name, r in sorted(rows.items()):
        v = out["verdicts"].get(name, {})
        print(f"{name:26s} {r['J']:6.3f} {r['H1370']:6.1f} {r['H1760']:6.1f} {r['Hmin_1_2p5k']:6.1f}@{r['f_Hmin']:6.0f} "
              f"{r['H6300']:5.1f} {r['H8000']:5.1f} {v.get('V_max_dev_deg', 0):5.1f} {100 * v.get('loading_rel_500_2k', 0):6.1f} "
              f"{r['lobes_h']}/{r['lobes_v']} {r['notch_db']:.2f}  {'PASS' if v.get('pass_all') else ('' if not v else 'fail: ' + ','.join(k for k, ok in v['checks'].items() if not ok))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
