"""HF16K WP2a: source-wavefront sensitivity by linear superposition of the WP16 J0 exit profile.

WP16 drives v(r) = s(a) * (1 + a*J0(j01 r/r0)), s(a) = 1/(1 + a*m) with m = sum(A_i J0_i)/A_tag (equal volume
velocity). By linearity p(a) = (p0 + a*q)/(1 + a*m). The response to the ZERO-MEAN profile J0(j01 r/r0) - m is
g = q - m*p0 = p(a)(1 + a*m)/a - p0/a. Its Psi01 = J0(3.832 r/r0) coefficient is 0.6967 (94.7 % of its energy;
higher radial modes are cut off below 21 kHz for r0 = 18 mm), so a Psi01 participation a01 (re the plane mode,
Makarski normalisation) corresponds to p = p0 + (a01 / 0.6967) * g, for any COMPLEX a01.

With both a = +1 and a = -1 solved, m is recovered from data: m = (2 p0 - p+ - p-) / (p+ - p-). A real, constant
m (~0.43) across frequency/angle is the linearity + normalisation check. With one solve, m is taken from that fit.

Usage: analyze_wp2a.py --s0 RUN --plus RUN [--minus RUN] [--m M] --tag NAME --out DIR
HYPOTHETICAL excitation; not a measured HF1440 property (KH-017/KH-018).
"""
import argparse
import glob
import json
import os

import numpy as np

from hornlab_search.metrics.acoustic_v2 import balloon_di, main_lobe
from hornlab_search.metrics.diagonal import diagonal_beamwidths_deg

PSI01_COEF = 0.6967
CHECK_HZ = (8000.0, 10079.0, 12699.0, 16000.0)


def load(run):
    d = glob.glob(os.path.join(run, "designs", "*", "response.npz"))
    if len(d) != 1:
        raise SystemExit(f"{run}: expected one design, found {len(d)}")
    z = np.load(d[0], allow_pickle=True)
    meta = json.loads(str(z["meta"]))
    return {k: z[k] for k in ("freqs_hz", "h_angles_deg", "v_angles_deg", "p_h", "p_v", "p_balloon",
                              "balloon_dirs", "z_throat", "n_dof")} | {"meta": meta, "path": d[0]}


def grid_of(r):
    m = r["meta"]
    for k in ("balloon_grid", "sphere_grid"):
        if k in m:
            return tuple(m[k])
    n = r["p_balloon"].shape[1]
    th = np.degrees(np.arccos(np.clip(r["balloon_dirs"][:, 2], -1, 1)))
    nT = len(np.unique(np.round(th, 6)))
    return (nT, n // nT)


def metrics(r, p_h, p_v, p_b):
    db = lambda p: 20 * np.log10(np.maximum(np.abs(p), 1e-30) / 2e-5)
    gh, gv, gb = db(p_h), db(p_v), db(p_b)
    k0 = int(np.argmin(np.abs(r["h_angles_deg"])))
    di = balloon_di(gb, grid_of(r))["di_db"]
    rows = []
    for i, f in enumerate(r["freqs_hz"]):
        mh = main_lobe(r["h_angles_deg"], gh[i])
        mv = main_lobe(r["v_angles_deg"], gv[i])
        b45, _ = diagonal_beamwidths_deg(r["balloon_dirs"], gb[i], gh[i, k0])
        rows.append({"f": float(f), "bw_h": mh["width_deg"], "bw_v": mv["width_deg"], "bw_d45": b45,
                     "di": float(di[i]), "axis_db": float(gh[i, k0]),
                     "out_h": mh["outside_peak_db"], "out_v": mv["outside_peak_db"],
                     "cens": mh["status"] != "valid" or mv["status"] != "valid"})
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--s0", required=True); ap.add_argument("--plus", required=True)
    ap.add_argument("--minus"); ap.add_argument("--m", type=float); ap.add_argument("--tag", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    s0, sp = load(a.s0), load(a.plus)
    for r in (sp,):
        if int(r["n_dof"]) != int(s0["n_dof"]) or not np.allclose(r["freqs_hz"], s0["freqs_hz"]):
            raise SystemExit("S0 and alpha runs are not on the same mesh/grid")
    rep = {"tag": a.tag, "s0": s0["path"], "plus": sp["path"], "n_dof": int(s0["n_dof"])}
    keys = ("p_h", "p_v", "p_balloon")
    if a.minus:
        sm = load(a.minus)
        if int(sm["n_dof"]) != int(s0["n_dof"]):
            raise SystemExit("minus run mesh differs")
        P0 = np.concatenate([s0[k].ravel() for k in keys]); Pp = np.concatenate([sp[k].ravel() for k in keys])
        Pm = np.concatenate([sm[k].ravel() for k in keys])
        w = np.abs(Pp - Pm) > 1e-3 * np.abs(P0).max()
        mm = (2 * P0[w] - Pp[w] - Pm[w]) / (Pp[w] - Pm[w])
        m = float(np.median(mm.real))
        rep["m_fit"] = {"median_real": m, "p05_p95_real": [float(np.percentile(mm.real, 5)), float(np.percentile(mm.real, 95))],
                        "median_abs_imag": float(np.median(np.abs(mm.imag))), "n": int(w.sum())}
        # predicted minus from plus+m: independent linearity check
        g = {k: (sp[k] * (1 + m) - s0[k]) for k in keys}
        pred_m = {k: (s0[k] - g[k]) / (1 - m) for k in keys}
        err = {k: float(np.max(np.abs(20 * np.log10(np.abs(pred_m[k]) / np.abs(sm[k]))))) for k in ("p_h", "p_v")}
        rep["linearity_check_max_db"] = err
    else:
        m = a.m if a.m is not None else 0.4318
        rep["m_used"] = m
    g = {k: (sp[k] * (1 + m) - s0[k]) for k in keys}
    base = metrics(s0, s0["p_h"], s0["p_v"], s0["p_balloon"])
    rep["S0"] = base
    rep["alpha_plus"] = metrics(sp, sp["p_h"], sp["p_v"], sp["p_balloon"])
    br = {}
    for amp in (0.2, 0.5, 1.0):
        for ph in (0, 90, 180, 270):
            c = amp * np.exp(1j * np.radians(ph)) / PSI01_COEF
            br[f"a01={amp}@{ph}"] = metrics(s0, *(s0[k] + c * g[k] for k in keys))
    rep["bracket"] = br
    os.makedirs(a.out, exist_ok=True)
    json.dump(rep, open(os.path.join(a.out, f"wp2a_{a.tag}.json"), "w"), indent=1, default=float)
    # compact table at checkpoints
    fi = [int(np.argmin(np.abs(s0["freqs_hz"] - f))) for f in CHECK_HZ]
    def line(name, rows):
        return f"{name:16s} " + "  ".join(
            f"{rows[i]['bw_h']:5.1f}/{rows[i]['bw_v']:4.1f}/{rows[i]['bw_d45']:4.1f} DI{rows[i]['di']:5.1f} ax{rows[i]['axis_db']-base[i]['axis_db']:+5.1f}"
            for i in fi)
    print(f"[{a.tag}] n_dof {rep['n_dof']}  m={m:.4f}  " + json.dumps({k: rep[k] for k in ('m_fit', 'linearity_check_max_db') if k in rep}))
    print(f"{'case':16s} " + "  ".join(f"{s0['freqs_hz'][i]/1e3:6.2f} kHz H/V/D45 DI axis(dB re S0)" for i in fi))
    print(line("S0 piston", base)); print(line("alpha=+1", rep["alpha_plus"]))
    for k, rows in br.items():
        print(line(k, rows))


if __name__ == "__main__":
    main()
