"""Side cut through horn and woofer from a Boundary Lab run: the sound wave of horn alone, woofer alone and both with the crossover, one row per frequency.
boundary_lab_slice.py OUT.png BODY_DIR BLEND_SHAPE_DIR RUN_DIR F1,F2 BLAB JULIA      RUN_DIR = `blab project solve` of to_boundary_lab.py's project with "retain": ["bem_boundary_traces"] and probes h and v on our 10 m arcs
Planes come from `blab results plane` (Boundary Lab's own field code); only the adding up of the two channels is ours."""
import sys, json, subprocess, tempfile; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np; import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Polygon; import blend as B
PLANE = dict(id="cut", type="exterior", center_m=[.0005, -.22, .12], orientation_wxyz=[.70710678, 0, -.70710678, 0], width_m=1.16, height_m=1.5, resolution_m=.01, display="spl")
def plane(run, f, e, blab, julia):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t)/"p.json"; p.write_text(json.dumps(PLANE)); d = json.loads(subprocess.run([blab, "results", "plane", run, "--plane-file", str(p), "--frequency", str(f), "--excitation", f"excitation:{e}", "--pressure-only", "--backend", "beat_cpu", "--julia-executable", julia], capture_output=True, text=True, check=True).stdout)
    q = d["fields"]["pressure_pa"]; s = d["shape_yx"]; n = lambda v: np.array([np.nan if x is None else x for x in v], float); return (n(q["real"])+1j*n(q["imag"])).reshape(s), np.array(d["fields"]["points_m"]).reshape(*s, 3)
def outline(body):
    """the body's cut at x = 0: the open edges of the half mesh, joined"""
    z = np.load(Path(body)/"faces.npz", allow_pickle=True); X, T = z["X"], z["T"]; E = np.vstack([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]); u, c = np.unique(np.sort(E, 1), axis=0, return_counts=True); u = u[c == 1]; N = {}
    for a, b in u: N.setdefault(a, []).append(b); N.setdefault(b, []).append(a)
    p = [u[0][0]]; prev = None
    while True:
        n = [q for q in N[p[-1]] if q != prev]; prev = p[-1]; p.append(n[0])
        if p[-1] == p[0]: break
    return X[p][:, [2, 1]]*1e3
def main(out, body, shape, run, fs, blab, julia):
    s = B.Shape(shape); j = json.loads((Path(shape)/"blend.json").read_text()); h, w = s.total(j["filter"]); F = [float(x) for x in fs.split(",")]; man = json.loads((Path(run)/"manifest.json").read_text()); order = [round(float(x)) for x in np.ravel(man.get("frequencies_hz") or man["request"]["frequencies_hz"])]; O = outline(body); fig, A = plt.subplots(len(F), 3, figsize=(12.6, 5.6*len(F)), layout="constrained", squeeze=False)
    for r, f in enumerate(F):
        k = int(np.argmin(abs(s.f-f))); d = np.load(Path(run)/"frequencies"/f"{order.index(round(f)):06d}.npz"); P = {}
        for c, (e, t) in enumerate((("throat", h), ("cone", w))): q, X = plane(run, f, e, blab, julia); P[e] = q/d["q0003"][c][36]*t[0][k, s.i0]
        z, y = X[0, :, 2]*1e3, X[:, 0, 1]*1e3; both = P["throat"]+P["cone"]; ref = np.nanpercentile(abs(both), 97)
        for ax, (n, q) in zip(A[r], (("horn alone", P["throat"]), ("woofer alone", P["cone"]), ("both", both))): v = q.real/ref; ax.pcolormesh(z, y, np.sign(v)*abs(v)**.6, cmap="RdBu_r", vmin=-1.1, vmax=1.1, shading="gouraud", rasterized=True); L = 20*np.log10(abs(q)/ref+1e-9); ax.contour(z, y, L, levels=[-18, -12, -6], colors="#222", linewidths=.7, linestyles="solid"); ax.add_patch(Polygon(O, closed=True, fc="#d9d4c7", ec="#333", lw=1)); ax.set_aspect("equal"); ax.set_xlim(z.min(), z.max()); ax.set_ylim(y.min(), y.max()); ax.set_title(f"{f:.0f} Hz, {n}", fontsize=11, loc="left"); ax.set_xticks([]); ax.set_yticks([])
        if r == len(F)-1: A[r, 0].annotate("horn", (-150, 0), (-330, 60), fontsize=10); A[r, 0].annotate("woofer", (-60, -300), (-330, -310), fontsize=10); A[r, 0].annotate("nose and step,\nno morph", (-5, -150), (-400, -170), fontsize=10, color="#b3261e", arrowprops=dict(arrowstyle="->", color="#b3261e"))
    fig.suptitle("Side cut. Colour: the wave at one moment. Thin lines: 6, 12 and 18 dB steps. Boundary Lab's field, ideal drivers", fontsize=11); fig.savefig(out, dpi=100)
if __name__ == "__main__": main(*sys.argv[1:8])
