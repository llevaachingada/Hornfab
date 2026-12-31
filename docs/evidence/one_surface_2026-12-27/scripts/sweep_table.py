"""Write a finished sweep as one table, one row per shape. sweep_table.py SWEEPDIR LIST.json OUT.csv
Mismatch = rms difference between woofer and horn pattern within 40 degrees left and right, from 0.73 to 1.45 x crossover (600-1200 Hz at 825 Hz). A list with its own crossovers (fc) gets columns named after the ratio to the crossover instead of the frequency."""
import sys, json, csv; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, polar_tools as pt
D = Path(sys.argv[1]); L = json.load(open(sys.argv[2])); W = csv.writer(open(sys.argv[3], "w", newline=""), lineterminator="\n"); F = None; many = any("fc" in p for p in L.values())
for k in L:
    f = D/k/"fields.npz"; p = L[k]; fc = p.get("fc", 825.)
    if not f.exists(): W.writerow([k, "not built: guide reaches the port"]+[""]*8); continue
    z = pt.load(f); b = json.loads((D/k/"body.json").read_text()); q = b["p"]; w = pt.widths(z, 1, 0); h = pt.widths(z, 0, 0); v = pt.widths(z, 1, 1)
    if F is None:
        F = [f"x{x/fc:.2f}" if many else f"{x:.0f}" for x in z["f"]]
        W.writerow(["shape"]+(["horn", "woofer", "crossover_hz"] if many else [])+["box_width_mm", "spacing_mm", "cone_back_mm", "guide_width_mm", "guide_up_mm", "guide_down_mm", "lip_radius_mm", "squareness", "side_wall_deg"]+(["mismatch_H_dB", "mismatch_V_dB"] if many else ["mismatch_H_dB_600_1200", "mismatch_V_dB_600_1200"])+[f"{n}_{x}" for n in ("woofer_H", "horn_H", "woofer_V") for x in F])
    g = b["facts"]["guide_wall_deg"]; m = [round(pt.match(z, fc*600/825, fc*1200/825, j, 40.), 2) for j in (0, 1)]; W.writerow([k]+([b["horn"], q["woofer"], round(fc)] if many else [])+[round(q[x], 1) if isinstance(q[x], float) else q[x] for x in ("W", "S", "d")]+[round(2*q["gx"], 1), round(q["gt"], 1), round(q["gb"], 1), q["rm"] if q["d"] else 0, q["gn"] if q["d"] else 0, g["side"] if g else ""]+m+[round(float(x), 1) for x in np.r_[w, h, v]])
