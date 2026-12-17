"""Beam widths, loading and score terms of solved designs: read_set.py N01 N02 ... (prefixes)"""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import json, numpy as np, wall_night as Q, handoff_cma as HC
S = json.loads((Q.W/"state.json").read_text()); g = np.array([900, 1200, 1500, 2000, 2500, 3150, 4000, 5000, 6300, 8000, 10000, 11300, 12700, 14250, 16000.]); print("Hz".ljust(17), g.astype(int))
def show(n, d, v):
    (s, t), _ = HC.rescore(d, f"home_handoff_16k_r4v{v}_x18"); z = np.load(Path(d)/"response.npz"); f = z["freqs_hz"]/HC.SX; print(n[:11].ljust(11), f"{s:5.2f}", "H", np.interp(g, f, HC.width(f, np.asarray(z["h_angles_deg"], float), z["spl_h_db"])).round().astype(int)); print(" "*17, "V", np.interp(g, f, HC.width(f, np.asarray(z["v_angles_deg"], float), z["spl_v_db"])).round().astype(int), {a: round(float(t[b]), 2) for a, b in (("steady", "fit_A1"), ("angle", "fit_angle_miss"), ("load", "fit_load"), ("woofer", "fit_handoff"), ("top", "fit_top"), ("ring", "fit_resonance"))}, "Re z 830", round(t.get("rez_830", 0), 2))
for a in sys.argv[1:]:
    for k, r in S["archive"].items():
        if k.startswith(a) and r.get("hash"): show(k, Path(r["run"])/"designs"/r["hash"], Q.LV.PAR[k][1])
    for k, r in S["runs"].items():
        if k.startswith(a) and r.get("run") and Q.N.rows(r["run"]): show(k, Path(r["run"])/"designs"/Q.best(S, k)["design_hash"], Q.V.V[k][1])
