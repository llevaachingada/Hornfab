r"""Read the v04 H-only throat-waist arms against v04 (CPU, read-only).

Screen: J and terms under the 80x50 H-priority brief (replay, so v04 itself is scored the same way), H/V -6 dB width per
solved frequency. HF (4-16 kHz, EPW8): H/V width, DI, lobe count, on-axis notches vs v04's own P2 EPW8 HF run.

    .venv\Scripts\python.exe -B docs/evidence/v04_hthroat_2026-12-01/analyze_arms.py
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
NB = ROOT / "examples/briefs/cd_v11_2026-11-20/room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml"
V04_RUN, V04 = ROOT / "runs/20261201T025228Z-screen-b86d37", "5c54310f27b4"
V04_HF = "p2_v04__hf16_e8"


def find_runs(prefix):
    out = {}
    for cfg in sorted((ROOT / "runs").glob("2026120*-screen-*/config.yaml")):
        name = yaml.safe_load(cfg.read_text(encoding="utf-8"))["name"]
        if str(name).startswith(prefix):
            ds = [d for d in (cfg.parent / "designs").glob("*") if (d / "metrics.json").exists()]
            if ds:
                out[name] = (cfg.parent, ds[0].name)
    return out


def metrics(run, h):
    return json.loads((Path(run) / "designs" / h / "metrics.json").read_text())


def lobes(run, h):
    from hornlab_search.solve.cache import load_response
    r = load_response(Path(run) / "designs" / h / "response.npz")
    out = []
    for spl, ang in ((r.spl_h_db, r.h_angles_deg), (r.spl_v_db, r.v_angles_deg)):
        sel = (np.asarray(ang) >= 0) & (np.asarray(ang) <= 90)
        n = []
        for row in np.asarray(spl)[:, sel]:
            x = row - row.max()
            n.append(sum(1 for i in range(len(x)) if (i == 0 or x[i] > x[i - 1]) and (i == len(x) - 1 or x[i] >= x[i + 1])
                         and x[i] > -20))
        out.append(max(n))
    return out


def notches(m):
    """Deepest on-axis local minimum relative to its neighbours (dB) - a neck-mode signature."""
    a = np.asarray(m["on_axis_db"], float)
    d = [min(a[i - 1], a[i + 1]) - a[i] for i in range(1, len(a) - 1) if a[i] < a[i - 1] and a[i] < a[i + 1]]
    return round(max(d), 2) if d else 0.0


def main() -> int:
    from hornlab_search.objective.replay import load_brief_context, replay_run_dir
    nb = load_brief_context(NB)
    rows = {}
    screens = find_runs("v04_hthroat__")
    screens = {k: v for k, v in screens.items() if "hf16" not in k}
    hfs = {k: v for k, v in find_runs("v04_hthroat__").items() if "hf16" in k}
    hfs["v04 (parent)"] = find_runs(V04_HF).get(V04_HF)
    cases = {"v04 (parent)": (V04_RUN, V04), **screens}
    for name, (run, h) in cases.items():
        d = replay_run_dir(run, h, brief=nb).to_dict()
        t = d["terms"] or {}
        m = metrics(run, h)
        f = np.asarray(m["freqs_hz"])
        sel = f >= 900
        rows[name] = {"J_hconst": t.get("J_acoustic", d["j"]), "status": d["status"],
                      "terms": {k: round(t[k], 3) for k in ("cov_profile", "constancy", "load", "dislope", "flat",
                                                            "cd_di_std", "offaxis_smooth") if t.get(k) is not None},
                      "f": f[sel].round().tolist(), "bw_h": np.round(np.asarray(m["bw_h_deg"])[sel]).tolist(),
                      "bw_v": np.round(np.asarray(m["bw_v_deg"])[sel]).tolist()}
    hf = {}
    for name, rh in hfs.items():
        if not rh:
            continue
        run, h = rh
        m = metrics(run, h)
        f = np.asarray(m["freqs_hz"])
        pick = [int(np.argmin(np.abs(f - x))) for x in (5000, 6300, 8000, 10000, 12500, 16000)]
        lh, lv = lobes(run, h)
        hf[name.replace("__hf16_e8", "")] = {
            "f": [int(f[i]) for i in pick], "bw_h": [round(m["bw_h_deg"][i], 1) for i in pick],
            "bw_v": [round(m["bw_v_deg"][i], 1) for i in pick], "di": [round(m["di_db"][i], 2) for i in pick],
            "mean_bw_h_8_16k": round(float(np.mean(np.asarray(m["bw_h_deg"])[f >= 8000])), 1),
            "min_bw_h_4_16k": round(float(np.min(m["bw_h_deg"])), 1), "max_lobes_h": lh, "max_lobes_v": lv,
            "deepest_on_axis_notch_db": notches(m)}
    (HERE / "RESULTS.json").write_text(json.dumps({"screen": rows, "hf": hf}, indent=1), encoding="utf-8")
    print("SCREEN under 80x50 H-priority brief (lower J better)")
    for name, r in sorted(rows.items(), key=lambda kv: kv[1]["J_hconst"]):
        print(f"  {name:26s} J {r['J_hconst']:.3f} {r['terms']}\n     H {r['bw_h']}\n     V {r['bw_v']}")
    print("HF 4-16 kHz (EPW8): f", next(iter(hf.values()))["f"] if hf else "")
    for name, r in hf.items():
        print(f"  {name:22s} H {r['bw_h']} V {r['bw_v']} DI {r['di']} meanH8-16k {r['mean_bw_h_8_16k']} "
              f"lobes H/V {r['max_lobes_h']}/{r['max_lobes_v']} notch {r['deepest_on_axis_notch_db']} dB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
