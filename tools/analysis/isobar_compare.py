"""
Isobar (normalized-to-axis, 3 dB rainbow bands + hairlines) and -6 dB beamwidth comparison of stored designs. Usage: python -B -m tools.analysis.isobar_compare --out DIR LABEL=RUN_DIR[:HASH] ... Reads designs/<hash>/response.npz (spl_h_db/spl_v_db, freqs, angles); HASH defaults to best.json. Read-only.
"""
from __future__ import annotations
import argparse, json
from pathlib import Path
import numpy as np


def load(spec):
    label, _, rest = spec.partition("=")
    run, _, h = rest.partition(":")
    run = Path(run)
    h = h or json.loads((run / "best.json").read_text())["design_hash"]
    best = json.loads((run / "best.json").read_text())
    J = best.get("objective") if best.get("design_hash") == h else None
    d = np.load(run / "designs" / h / "response.npz", allow_pickle=True)
    return dict(label=label, run=str(run), hash=h, J=J, f=d["freqs_hz"], ha=d["h_angles_deg"], va=d["v_angles_deg"],
                H=d["spl_h_db"], V=d["spl_v_db"])


def beamwidth(f, ang, spl, drop=6.0):
    out = []
    i0 = int(np.argmin(np.abs(ang)))
    for k in range(len(f)):
        s = spl[k] - spl[k, i0]
        def edge(rng):
            for j in rng:
                if s[j] <= -drop:
                    j0 = j - (1 if rng.step > 0 else -1)
                    return np.interp(-drop, [s[j], s[j0]], [ang[j], ang[j0]])
            return ang[rng.stop - (1 if rng.step > 0 else -1)]
        hi = edge(range(i0, len(ang), 1)); lo = edge(range(i0, -1, -1))
        out.append(abs(hi - lo))
    return np.array(out)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--out", type=Path, required=True); ap.add_argument("specs", nargs="+")
    a = ap.parse_args(argv)
    import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    D = [load(s) for s in a.specs]
    a.out.mkdir(parents=True, exist_ok=True)
    levels = np.arange(-30, 3.01, 3)
    fig, ax = plt.subplots(len(D), 2, figsize=(11, 2.6 * len(D)), squeeze=False)
    summary = {}
    for i, d in enumerate(D):
        for j, (key, ang) in enumerate((("H", d["ha"]), ("V", d["va"]))):
            s = d[key] - d[key][:, [int(np.argmin(np.abs(ang)))]]
            A = ax[i, j]
            A.contourf(d["f"], ang, s.T, levels=levels, cmap="jet", extend="min")
            A.contour(d["f"], ang, s.T, levels=levels, colors="k", linewidths=0.25)
            A.set_xscale("log"); A.set_ylim(-90, 90); A.set_xlim(250, 8000)
            A.set_title(f"{d['label']}  {key}" + (f"  J {d['J']:.2f}" if d["J"] else ""), fontsize=8)
            A.tick_params(labelsize=7)
        bh, bv = beamwidth(d["f"], d["ha"], d["H"]), beamwidth(d["f"], d["va"], d["V"])
        summary[d["label"]] = dict(run=d["run"], hash=d["hash"], J=d["J"], f=d["f"].round(0).tolist(), bw_h=bh.round(1).tolist(), bw_v=bv.round(1).tolist())
    fig.tight_layout(); fig.savefig(a.out / "isobars.png", dpi=110); plt.close(fig)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.8))
    for d in D:
        s = summary[d["label"]]
        ax[0].semilogx(s["f"], s["bw_h"], label=d["label"]); ax[1].semilogx(s["f"], s["bw_v"], label=d["label"])
    for A, t, tgt in ((ax[0], "H -6 dB beamwidth", 80), (ax[1], "V -6 dB beamwidth", 50)):
        A.axhline(tgt, color="k", lw=0.8, ls="--"); A.set_title(t); A.set_xlim(250, 8000); A.set_ylim(0, 180); A.grid(alpha=.3)
    ax[1].axvline(1000, color="grey", lw=0.6); ax[0].axvline(700, color="grey", lw=0.6); ax[1].legend(fontsize=7)
    fig.tight_layout(); fig.savefig(a.out / "beamwidth.png", dpi=110)
    (a.out / "beamwidth.json").write_text(json.dumps(summary, indent=1))
    for k, s in summary.items():
        print(k, "J", s["J"] and round(s["J"], 2))
        print("   f ", " ".join(f"{x:5.0f}" for x in s["f"]))
        print("   H ", " ".join(f"{x:5.0f}" for x in s["bw_h"]))
        print("   V ", " ".join(f"{x:5.0f}" for x in s["bw_v"]))


if __name__ == "__main__":
    main()
