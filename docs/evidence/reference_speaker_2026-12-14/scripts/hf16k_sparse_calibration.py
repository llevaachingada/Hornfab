"""P1 sparse-screening calibration on EXISTING dense HF records (no solves). For each design with >= 12 native points in 8-16.5 kHz (one observation dir,
runtime mirrors excluded), the dense reference is min H and min V width over 8-16 kHz (first-connected -6 dB). Sparse subsets use the nearest native point
within 3 % (never interpolated). Report Spearman of sparse vs dense minima and the miss rate of the dense worst-case: how often the sparse minimum overstates
the dense minimum by > 5 deg (a hidden collapse between samples)."""
import sys, numpy as np, pandas as pd; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import hf16k_metrics as M
D16 = Path(__file__).resolve().parents[1]/"data/hf16k"; inv = pd.read_csv(D16/"hf_inventory.csv", low_memory=False)
SUBS = {"11.3+16": [11314, 16000], "10+12.7+16": [10079, 12699, 16000], "11.3+12.7+16": [11314, 12699, 16000], "ext A+B (8,9,10,11.3,12.7,14.3,16)": [8000, 8980, 10079, 11314, 12699, 14254, 16000]}
rows = []
for h in inv[inv.fmax >= 15900].hash.unique():
    try: d, f, H, V, ha, va = M.load_obs(M.obs_dirs(inv, h))
    except Exception: continue
    m = (f >= 7900) & (f <= 16500)
    if m.sum() < 12: continue
    w = {fi: (M.width(H, ha, k), M.width(V, va, k)) for k, fi in enumerate(f) if m[k]}
    r = dict(hash=h, n=int(m.sum()), dH=min(x[0] for x in w.values()), dV=min(x[1] for x in w.values()))
    for name, pts in SUBS.items():
        sel = [min(w, key=lambda fi: abs(fi - t)) for t in pts if min(abs(np.array(list(w)) - t))/t < .03]
        r[f"{name}|H"] = min(w[s][0] for s in sel) if sel else np.nan; r[f"{name}|V"] = min(w[s][1] for s in sel) if sel else np.nan
    rows.append(r)
D = pd.DataFrame(rows).drop_duplicates(subset=["dH", "dV"]); D.to_csv(D16/"sparse_calibration.csv", index=False)
print(f"dense designs: {len(D)} (>= 12 native points 8-16.5 kHz)")
for name in SUBS:
    for p in "HV":
        s = D[f"{name}|{p}"]; dd = D[f"d{p}"]; ok = s.notna()
        print(f"{name:38s} {p}: Spearman {s[ok].corr(dd[ok], method='spearman'):+.2f}, hidden collapse >5 deg {int(((s - dd) > 5)[ok].sum())}/{int(ok.sum())}, median overstatement {float((s - dd)[ok].median()):.1f} deg")
