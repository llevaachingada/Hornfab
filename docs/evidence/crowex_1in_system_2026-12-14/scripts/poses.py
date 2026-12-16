"""Lowest legal horn height versus forward offset on the campaign box (420 W x 620 H x 420 D mm). CPU geometry on real meshes.
Solids: horn shell vertices + compression-driver cylinder, against the cabinet box and the woofer sweep. 10 mm clearance."""
import sys, json; from pathlib import Path
import numpy as np, meshio, pandas as pd
ROOT = Path(__file__).resolve().parents[4]; H = Path(__file__).resolve().parents[1]
F = pd.read_csv(ROOT/"runs/analysis/senior_review_2026-12-14/full.csv", low_memory=False); F["id"] = F.path.str[-12:]
M = ROOT/"runs/analysis/crowex_1in_2026-12-14/mesh"; S = 12.7/18
old = lambda h: ROOT/F[(F.id == h)&(F.fmin < 600)].iloc[-1].path
HORNS = {"7432 (36 mm)": (old("7432736f593c"), 1, 125, 60), "dd78 (36 mm)": (Path(json.load(open(ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases/dd78be3866b6__10in/case.json"))["horn_mesh_path"]).parent, 1, 125, 60), "X01 ctrl": (M/"X01_ctrl_r12p7", 1, 123, 52), "X04 kV3": (M/"X04_kv3", 1, 123, 52),
         "X05 bracket": (M/"X05_kh2_kv4_ah42", 1, 123, 52), "X06 compact": (M/"X06_compact_L185", 1, 123, 52), "4f95 x0.706": (old("4f9521493af3"), S, 123, 52), "ddef x0.706": (old("ddef6e303c05"), S, 123, 52)}
CL = 10.; HW, HH = 210., 310.; BOX = {"12in": (140., 157.6, 130.25), "10in": (179., 131., 105.1)}; SWEEP = 15.   # centre y, frame radius (assumed), cone radius
def points(p, s, dia, dep):
    X = meshio.read(next(Path(p).rglob("*.msh"))).points.copy(); X *= (1000. if np.ptp(X, 0).max() < 5 else 1.)*s; X = np.concatenate([X*[a, b, 1] for a in (1,-1) for b in (1,-1)])
    t = np.linspace(0, 2*np.pi, 73); D = np.concatenate([np.c_[dia/2*np.cos(t), dia/2*np.sin(t), np.full(73, z)] for z in np.linspace(-dep, 0, 12)]); return X, D
def lowest(X, D, fwd, box):
    """Smallest horn-axis height above the cabinet centre when the mouth front is fwd mm ahead of the baffle."""
    cy, rf, rc = BOX[box]; P = np.concatenate([X, D]); z = P[:, 2]-X[:, 2].max()+fwd; need = [cy]   # never below the woofer centre
    a = (z < CL)&(abs(P[:, 0]) < HW+CL)&(z > -420-CL); need += [(HH+CL-P[a, 1]).max()] if a.any() else []
    b = (z >= CL)&(z < SWEEP+CL)&(abs(P[:, 0]) < rf+CL); need += [(cy+np.sqrt((rf+CL)**2-P[b, 0]**2)-P[b, 1]).max()] if b.any() else []
    return max(need)
def overlap(X, yc, box):
    cy, rf, rc = BOX[box]; g = np.linspace(-rc, rc, 121); x, y = np.meshgrid(g, g); k = x**2+y**2 <= rc**2; b = np.array([X[abs(X[:, 0]-q) < 6][:, 1].min() if (abs(X[:, 0]-q) < 6).any() else 1e9 for q in g]); return float(np.mean((y+cy > yc+b[None, :])[k]))
if __name__ == "__main__":
    out = []
    for n, (p, s, dia, dep) in HORNS.items():
        X, D = points(p, s, dia, dep); dm = np.ptp(X, 0)
        for box in BOX:
            for f in (0, 20, 40, 60, 80, 120, 160, 200):
                y = lowest(X, D, f, box); out.append(dict(horn=n, box=box, fwd=f, spacing=round(y-BOX[box][0]), throat_back=round(dm[2]-f), cone_cover=round(overlap(X, y, box), 2), size="x".join(f"{v:.0f}" for v in dm), top=round(y+dm[1]/2+HH)))
    d = pd.DataFrame(out); d.to_csv(H/"data/poses.csv", index=False)
    for b in BOX: print(b, "centre spacing mm (share of cone covered, front view) by mouth offset ahead of baffle"); t = d[d.box == b]; print(t.assign(v=t.spacing.astype(str)+" ("+(t.cone_cover*100).round().astype(int).astype(str)+"%)").pivot(index="horn", columns="fwd", values="v").reindex(HORNS).to_string())
