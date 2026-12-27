"""Picture: the same recipe at several crossovers, all at one scale. family.py OUT.png WORKDIR "caption line 1|line 2|SPEAKER.json" ...      SPEAKER.json = output of sizing.py --json or fit_guide.py"""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import numpy as np, one_body as ob, pictures as P; import matplotlib.pyplot as plt; from matplotlib.collections import LineCollection
def body(f, work, size=9.):
    d = Path(work)/f"{Path(f).parent.name}_{Path(f).stem}"
    if not (d/"faces.npz").exists(): p = json.loads(Path(f).read_text()); p.pop("fc", None); I, h = ob.horn_grid(p.pop("horn", ob.HOST), p.pop("horn_scale", 1.)); b = ob.Body(p, I); X, T, g = ob.build(b, size); ob.save(d, X, T, g, dict(shape=Path(f).stem, horn=h, size_mm=size, p=b.p, facts=b.facts(), check=ob.check(X, T, g, b, I)))
    return P.load(d)
if __name__ == "__main__":
    R = [a.split("|") for a in sys.argv[3:]]; B = [body(r[2], sys.argv[2]) for r in R]; w = [2*b[0][:, 0].max()*.79+abs(b[0][:, 2].min())*.62+70 for b in B]; h = max(np.ptp(b[0][:, 1]) for b in B)*.97+230; c = [abs(b[0][:, 2].min())+110 for b in B]
    k = 9.6/(sum(w)+sum(c)); fig, ax = plt.subplots(1, 2*len(B), figsize=(9.6, h*k+1.0), gridspec_kw=dict(width_ratios=[x for q in zip(w, c) for x in q])); fig.patch.set_facecolor("white")
    for i, ((X, T, g, m), r) in enumerate(zip(B, R)):
        a, q = ax[2*i], ax[2*i+1]; P.shaded(a, X, T, g); y0 = X[:, 1].min(); x = a.get_xlim(); mid = sum(x)/2; a.set_xlim(mid-w[i]/2, mid+w[i]/2); t = a.get_ylim()[0]; a.set_ylim(t, t+h); s, n = P.cut(X, T, g, 0, .4); q.add_collection(LineCollection(s[:, :, [2, 1]], colors=[P.COL[z] for z in n], linewidths=1.8)); q.set_xlim(X[:, 2].min()-30, X[:, 2].min()-30+c[i]); q.set_ylim(y0-(h-np.ptp(X[:, 1]))*.2, y0-(h-np.ptp(X[:, 1]))*.2+h); q.set_aspect("equal"); q.axis("off")
        a.text(mid, t-8, r[0], ha="center", va="top", fontsize=12, weight="bold", color=P.INK); a.text(mid, t-8-22/k/72, r[1].replace("\\n", "\n"), ha="center", va="top", fontsize=10, color=P.SOFT, linespacing=1.4)
    fig.subplots_adjust(left=.005, right=.995, top=1, bottom=1.0/(h*k+1.0), wspace=.02); fig.savefig(sys.argv[1], dpi=170); print("saved", sys.argv[1])
