"""Fill outer sizes from the stored mesh, then list the loading / size / coverage frontier at 1-inch scale."""
import sys, json; from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[4]; sys.path.insert(0, str(ROOT))
W = ROOT/"runs/analysis/crowex_1in_2026-12-14"
d = pd.read_csv(W/"sim1in.csv", low_memory=False); d = d[~d.path.str.contains("b2e150|bccf9f|6d66af|03ede0|335571|5f5b94")]
print("all", len(d)); d["worst"] = d[["hr","vr"]].max(axis=1)
d["miss"] = np.maximum.reduce([75-d.hm, d.hm-85, 45-d.vm, d.vm-55, 0*d.hm])
k = d[(d.worst <= 5) & (d.miss <= 3)].copy(); print("worst<=5 and angle miss<=3:", len(k))
def bbox(p):
    try:
        import meshio; m = meshio.read(ROOT/p/"mesh.msh").points
    except Exception:
        t = open(ROOT/p/"mesh.msh", encoding="utf8", errors="ignore").read().split("$Nodes")[1].split("$EndNodes")[0].split("\n")[2:]
        m = np.array([list(map(float, x.split()[1:4])) for x in t if len(x.split()) == 4])
    lo, hi = m.min(0), m.max(0); return lo, hi
def dims(p):
    lo, hi = bbox(p); u = 1000. if max(hi-lo) < 5 else 1.
    full = lambda a: 2*max(abs(lo[a]), abs(hi[a]))*u          # x = width, y = height about the axis; z = depth
    return full(0), full(1), (hi[2]-lo[2])*u
import contextlib, io
for i, r in k[k.w.isna()].iterrows():
    try:
        with contextlib.redirect_stdout(io.StringIO()): a = dims(r.path)
        for c, v in zip("whd", a): k.loc[i, c] = v*r.s
    except Exception as e: pass
k["dims_ok"] = k.w.notna(); k.to_csv(W/"frontier.csv", index=False); print("dims known", k.dims_ok.mean())
