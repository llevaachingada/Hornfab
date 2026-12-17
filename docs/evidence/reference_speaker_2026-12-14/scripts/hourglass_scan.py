"""Archive scan for sideways-hourglass mouths: front silhouette height at the centre (x ~ 0) against the tallest point further out. Quarter or wider meshes in runs/*/designs/*/mesh.msh, one per design hash.
pinch = 1 - centre half-height / max half-height; pinch_mm = the full-height saving at the centre line. Coverage from metrics.json (bw means 1.6-8 kHz), source as stored."""
import numpy as np, json, glob, sys, pandas as pd, meshio, contextlib, io; from pathlib import Path; from concurrent.futures import ProcessPoolExecutor
ROOT = Path(__file__).resolve().parents[4]
def one(p):
    p = Path(p)
    try:
        with contextlib.redirect_stdout(io.StringIO()): P = meshio.read(p).points
        P = P*(1e3 if np.ptp(P[:, 0]) < 5 else 1); x, y = abs(P[:, 0]), abs(P[:, 1]); W, H = x.max(), y.max(); b = np.linspace(0, W, 25); top = np.array([y[(x >= u) & (x < v)].max() if ((x >= u) & (x < v)).any() else np.nan for u, v in zip(b, b[1:])]); c = y[x < max(.02*W, 1.5)].max(); xm = x[y.argmax()]
        d = dict(run=p.parents[2].name, hash=p.parent.name, w=2*W, h=2*H, depth=np.ptp(P[:, 2]), centre_h=2*c, pinch=1-c/H, pinch_mm=2*(H-c), x_peak=xm/W)
        m = p.parent/"metrics.json"
        if d["pinch"] > .03 and m.exists():
            j = json.load(open(m)); f = np.array(j.get("freqs_hz") or j.get("f_hz") or [], float); z = p.parent/"response.npz"
            if not len(f) and z.exists(): f = np.load(z)["freqs_hz"]
            for k in "hv":
                q = np.array(j[f"bw_{k}_deg"], float)[(f >= 1600) & (f <= 8000)]; d[f"bw_{k}"] = np.nanmean(q); d[f"rms_{k}"] = np.nanstd(q)
        return d
    except Exception as e: return None
if __name__ == "__main__":
    S = {}
    for p in glob.glob(str(ROOT/"runs/*/designs/*/mesh.msh")): S.setdefault(Path(p).parent.name, p)
    print("unique designs", len(S), flush=True)
    with ProcessPoolExecutor(12) as ex: D = pd.DataFrame([r for r in ex.map(one, S.values(), chunksize=40) if r])
    D.to_csv(Path(__file__).resolve().parents[1]/"data/hourglass/scan.csv", index=False); print(len(D), (D.pinch > .05).sum(), (D.pinch > .1).sum(), (D.pinch > .2).sum())
