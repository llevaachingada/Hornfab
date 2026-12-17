"""One row per distinct solved design: family, size, pinch, H/V mean and RMS over 1.6-8 kHz, throat exit, to pick parents by family."""
import json, numpy as np, pandas as pd; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
ROOT = Path(__file__).resolve().parents[4]; D0 = Path(__file__).resolve().parents[1]/"data/hourglass"
def one(a):
    run, h, w, hh, ch, pin, dep = a; d = ROOT/"runs"/run/"designs"/h
    try:
        g = json.load(open(d/"design.json", encoding="utf8")); p = g.get("params", {}); fam = g.get("family"); q = p.get("grid") if isinstance(p.get("grid"), dict) else None; r = (q or {}).get("rows"); t = (r.get("type") if isinstance(r, dict) else None); j = json.load(open(d/"metrics.json")); f = np.array(j.get("freqs_hz") or [], float)
        if not len(f): f = np.load(d/"response.npz")["freqs_hz"]
        m = (f >= 1600) & (f <= 8000); o = dict(run=run, hash=h, family=fam, type=t or "-", w=w, h=hh, centre_h=ch, pinch=pin, depth=dep, fmax=f.max())
        for k in "hv": v = np.array(j[f"bw_{k}_deg"], float)[m]; o["bw_"+k] = np.nanmean(v); o["rms_"+k] = np.nanstd(v)
        return o
    except Exception: return None
if __name__ == "__main__":
    S = pd.read_csv(D0/"scan.csv"); J = S[["run", "hash", "w", "h", "centre_h", "pinch", "depth"]].values.tolist()
    with ProcessPoolExecutor(12) as ex: T = pd.DataFrame([r for r in ex.map(one, J, chunksize=200) if r])
    T.to_csv(D0/"family_table.csv", index=False); T["err"] = abs(T.bw_h-80)+abs(T.bw_v-50)+T.rms_h+T.rms_v; pd.set_option("display.width", 220)
    print(T.groupby(["family", "type"]).agg(n=("hash", "size"), best=("err", "min"), wmin=("w", "min")).sort_values("n", ascending=False).round(1).to_string())
