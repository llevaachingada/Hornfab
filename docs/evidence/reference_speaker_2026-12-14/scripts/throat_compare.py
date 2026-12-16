"""Measured ST260-BLD throat (STEP, 1-inch) against our native pinch (Track C c5) and the current pinched horn, all at real 1-inch size."""
import sys, glob, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from handoff_cma import *; import gmsh, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from pull_up import quarter
def step_tris(p, size=2.2):
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.model.occ.importShapes(str(p)); gmsh.model.occ.synchronize(); gmsh.option.setNumber("Mesh.MeshSizeMax", size); gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 24); gmsh.model.mesh.generate(2); n, x, _ = gmsh.model.mesh.getNodes(); X = np.zeros((int(n.max())+1, 3)); X[n.astype(int)] = x.reshape(-1, 3); t = np.concatenate([gmsh.model.mesh.getElementsByType(2)[1]]).astype(int).reshape(-1, 3); gmsh.finalize(); return X[t]
def inner(T, z, ang):                      # first wall along rays from the axis at height z
    a, b = T.min(1)[:, 2], T.max(1)[:, 2]; S = []
    for t in T[(a < z) & (b > z)]:
        q = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            if (t[i, 2]-z)*(t[j, 2]-z) < 0: q.append(t[i, :2]+(t[j, :2]-t[i, :2])*(z-t[i, 2])/(t[j, 2]-t[i, 2]))
        if len(q) == 2: S.append(q)
    S = np.array(S); r = []
    for w in ang:
        d = np.array([np.cos(w), np.sin(w)]); p, e = S[:, 0], S[:, 1]-S[:, 0]; D = d[0]*-e[:, 1]+d[1]*e[:, 0]; ok = abs(D) > 1e-9; tt = np.full(len(S), np.inf); u = np.full(len(S), -1.); tt[ok] = (p[ok, 0]*-e[ok, 1]+p[ok, 1]*e[ok, 0])/D[ok]; u[ok] = (d[0]*p[ok, 1]-d[1]*p[ok, 0])/D[ok]; k = ok & (tt > .5) & (u >= -1e-6) & (u <= 1+1e-6); r.append(tt[k].min() if k.any() else np.nan)
    return np.array(r)
A = np.radians(np.linspace(0, 90, 46)); T = step_tris(ROOT/"reference/ath_benchmark_2026-11-30/cad_bank/source/ST260-BLD/ST260-BLD-v1.step"); print("STEP bbox", T.reshape(-1, 3).min(0).round(1), T.reshape(-1, 3).max(0).round(1))
V = T.reshape(-1, 3); c = (V.max(0)+V.min(0))/2; T = T-[c[0], c[1], V[:, 2].min()]; ZB = np.arange(1, 80, 1.5); B = np.array([inner(T, z, A) for z in ZB])
if np.nanmean(B[0]) > np.nanmean(B[-1]): T[..., 2] = T[..., 2].max()-T[..., 2]; B = np.array([inner(T, z, A) for z in ZB])
if np.nanmin(B[:, 0]) > np.nanmin(B[:, -1]): B = B[:, ::-1]                # put the pinched plane on H
def grid_sec(Q, Z): Q = Q[:]; o = np.full((len(Z), len(A)), np.nan); ph = np.arctan2(Q[:, -20, 1], Q[:, -20, 0]); return np.array([[np.interp(a, ph, [np.interp(z, r[:int(r[:, 2].argmax())+1, 2]-r[0, 2], np.hypot(r[:int(r[:, 2].argmax())+1, 0], r[:int(r[:, 2].argmax())+1, 1])) for r in Q]) for a in A] for z in Z])
np.savez(Path(__file__).resolve().parents[1]/"data/handoff/bld_sections.npz", z=ZB, ang=A, r=B)
F = 12.7/18; S = json.loads((ROOT/"runs/pinched_cma_2026-12-16/state.json").read_text()); C = [("ST260-BLD, measured from the CAD file", B, "#111"), ("Ours: native pinch (Track C)", grid_sec(quarter("20261201T222615Z-screen-4e3f3e", "16a81e"+[p for p in glob.glob(str(ROOT/"runs/20261201T222615Z*/designs/16a81e*"))][0].split("16a81e")[-1])[0]*F, ZB), "#d95f02"), ("Current pinched horn (CMA best)", grid_sec(quarter(Path(S["P50_pinched_cma"]["run"]).name, "0c3b7f992827")[0]*F, ZB), "#1f77b4")]
area = lambda r: 2*np.trapezoid(r**2, A, axis=-1)
for n, r, _ in C: i = int(np.nanargmin(r[:, 0])); a = area(r); print(n, "| side wall min", round(float(r[i, 0]), 2), "mm at", ZB[i], "| radii side/45/top at 5,10,20,30,40,60:", [tuple(round(float(np.interp(z, ZB, r[:, j])), 1) for j in (0, 23, 45)) for z in (5, 10, 20, 30, 40, 60)], "| area/A0 min", round(float(np.nanmin(a)/(np.pi*12.7**2)), 2))
fig = plt.figure(figsize=(17, 8.4), dpi=120); Zs = (5, 15, 25, 40, 60)
for i, (n, r, co) in enumerate(C):
    ax = fig.add_subplot(2, 4, i+1); ax.set_title(n, loc="left", fontsize=11, color=co)
    for z, al in zip(Zs, np.linspace(.95, .3, 5)):
        q = np.array([np.interp(z, ZB, r[:, j]) for j in range(len(A))]); x, y = q*np.cos(A), q*np.sin(A); X = np.r_[x, -x[::-1], -x, x[::-1]]; Y = np.r_[y, y[::-1], -y, -y[::-1]]; ax.plot(X, Y, color=co, alpha=al, lw=2); ax.text(0, Y.max()+.6, f"{z} mm", fontsize=8, ha="center", color="#555")
    ax.add_patch(plt.Circle((0, 0), 12.7, fill=False, ls=":", color="r")); ax.set_aspect("equal"); ax.set_xlim(-62, 62); ax.set_ylim(-52, 54)
for j, (t, k) in enumerate((("Side walls: half-width (mm)", 0), ("Top and bottom: half-height (mm)", 45))):
    ax = fig.add_subplot(2, 3, 4+j)
    for n, r, co in C: ax.plot(ZB, r[:, k], color=co, lw=2.3, label=n)
    ax.axhline(12.7, color="r", ls=":", lw=1); ax.set_title(t, loc="left", fontsize=11); ax.set_xlabel("distance from driver (mm)"); ax.set_xlim(0, 70); ax.set_ylim(0, 70); ax.grid(alpha=.25)
    if j == 0: ax.legend(frameon=False, fontsize=9)
ax = fig.add_subplot(2, 3, 6)
for n, r, co in C: ax.plot(ZB, area(r)/(np.pi*12.7**2), color=co, lw=2.3)
ax.axhline(1, color="r", ls=":", lw=1); ax.set_title("Passage area / driver exit area", loc="left", fontsize=11); ax.set_xlabel("distance from driver (mm)"); ax.set_xlim(0, 40); ax.set_ylim(0, 8); ax.grid(alpha=.25); fig.tight_layout(); fig.savefig(Path(__file__).resolve().parents[1]/"figures/throat_pinch_compare.png")
