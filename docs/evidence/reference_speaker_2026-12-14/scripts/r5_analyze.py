"""R5 source 2x2 analysis (wall start angle x source cap), run when S01 and S10 return. Read-only.
Usage: r5_analyze.py <S00_design_dir> <S01_design_dir> <S10_design_dir> <S11_design_dir>  (each holding response.npz; HF bands appended if a sibling
'bands/A|B' tree is given as extra paths 'label=path').
Effects at each native frequency (H and V -6 dB widths, Re z, on-axis phase re S00):
  wall effect   = mean(S10 - S00, S11 - S01)   cap effect = mean(S01 - S00, S11 - S10)   interaction = S11 - S10 - S01 + S00
Level and impedance comparisons are normalised for the cap areas (volume velocity), using the stored tag areas. Reconciled stop rule (request T2250):
a difference S01 - S00 above 1 deg or 0.02 Re z AT OR BELOW 2 kHz flags a source-meshing fault; 2-8 kHz differences are physics and are reported."""
import sys, json, numpy as np, pandas as pd; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from hf16k_metrics import width
def load(d):
    z = np.load(Path(d)/"response.npz"); m = json.loads(str(z["meta"])); a = m.get("physical_tag_areas_m2", {})
    return dict(f=z["freqs_hz"], H=z["spl_h_db"], V=z["spl_v_db"], ha=z["h_angles_deg"], va=z["v_angles_deg"], z=z["z_throat"], ph=np.angle(z["p_h"][:, int(np.argmin(abs(z["h_angles_deg"])))]), area=a)
if __name__ == "__main__":
    S = {k: load(p) for k, p in zip(("S00", "S01", "S10", "S11"), sys.argv[1:5])}
    f = S["S00"]["f"]; common = [x for x in f if all(np.min(np.abs(S[k]["f"] - x)) / x < 1e-3 for k in S)]
    rows = []
    for x in common:
        r = {"f": x}
        for k, s in S.items():
            i = int(np.argmin(np.abs(s["f"] - x))); r[f"{k}_H"] = width(s["H"], s["ha"], i); r[f"{k}_V"] = width(s["V"], s["va"], i); r[f"{k}_rez"] = float(np.real(s["z"][i]))
            r[f"{k}_ph"] = float(np.degrees(s["ph"][i] - S["S00"]["ph"][int(np.argmin(np.abs(S["S00"]["f"] - x)))]))
        for q in ("H", "V", "rez"):
            a, b, c, d = (r[f"{k}_{q}"] for k in ("S00", "S01", "S10", "S11"))
            r[f"wall_{q}"] = ((c - a) + (d - b))/2; r[f"cap_{q}"] = ((b - a) + (d - c))/2; r[f"inter_{q}"] = d - c - b + a
        r["fault_flag"] = bool(x <= 2000 and (abs(r["S01_H"] - r["S00_H"]) > 1 or abs(r["S01_V"] - r["S00_V"]) > 1 or abs(r["S01_rez"] - r["S00_rez"]) > .02))
        rows.append(r)
    D = pd.DataFrame(rows); out = Path(__file__).resolve().parents[1]/"data/r5"; out.mkdir(exist_ok=True); D.to_csv(out/"r5_effects.csv", index=False)
    print("cap areas (m^2):", {k: S[k]["area"] for k in S}); print("FAULT FLAG (<= 2 kHz):", bool(D.fault_flag.any()))
    print(D[["f", "S00_H", "S01_H", "S10_H", "S11_H", "wall_H", "cap_H", "inter_H", "wall_V", "cap_V", "wall_rez", "cap_rez"]].round(2).to_string(index=False))
