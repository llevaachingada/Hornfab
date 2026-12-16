"""X06 (X04 + g_a_h 42, 25.4 mm exit) against X04 / X05 / 310ddd / 36 mm S00 at native screen points. Plane mean and RMS about the own mean over 1.2-12.7 kHz (H) and
2-12.7 kHz (V), log-frequency weighted; frozen prediction in REQUESTS/ACOUSTICS_2026-12-15T0055. Standalone [solved], 28-pt screen, ideal source."""
import sys, json, glob, numpy as np, pandas as pd; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from hf16k_metrics import width
ROOT = Path(__file__).resolve().parents[4]
A = {"36mm S00": "20261214T174608Z-screen-e27674", "1in 310ddd": "20261214T175112Z-screen-310ddd", "1in X04 kv3": "20261215T050239Z-screen-5b5995", "1in X05 kh2 kv4 ah42": "20261215T050407Z-screen-585c3b", "1in X06 kv3 ah42": "20261215T132440Z-screen-dd01b1"}
rows, W = [], []
for n, r in A.items():
    p = Path(glob.glob(str(ROOT/"runs"/r/"designs/*/response.npz"))[0]); z = np.load(p); f = z["freqs_hz"]; H = np.array([width(z["spl_h_db"], z["h_angles_deg"], k) for k in range(len(f))]); V = np.array([width(z["spl_v_db"], z["v_angles_deg"], k) for k in range(len(f))])
    rz = np.real(z["z_throat"]); d = dict(arm=n, hash=p.parent.name)
    for lab, X, lo in (("H", H, 1200), ("V", V, 2000)):
        x = np.log2(np.geomspace(lo, 12699, 400)); y = np.interp(x, np.log2(f), X); d |= {lab+"mean": y.mean(), lab+"rms": y.std(), lab+"min": y.min(), lab+"max": y.max(), lab+"12k7": X[-1]}
    d |= {"rez900": np.interp(900, f, rz), "rez1200": np.interp(1200, f, rz), "H900": np.interp(900, f, H), "V900": np.interp(900, f, V)}; rows.append(d)
    W += [dict(arm=n, f=a, H=b, V=c, rez=e) for a, b, c, e in zip(f, H, V, rz)]
D = pd.DataFrame(rows); o = Path(__file__).resolve().parents[1]/"data/hf_results"; D.to_csv(o/"x06_compare.csv", index=False); pd.DataFrame(W).to_csv(o/"x06_widths.csv", index=False)
print(D.drop(columns="hash").set_index("arm").T.round(2).to_string()); print(D[["arm", "hash"]].to_string())
