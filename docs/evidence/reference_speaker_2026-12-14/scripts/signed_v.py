"""Signed vertical diagnostics for installed fields (asymmetric-horn work). Angles -90..+90 deg, + = up (installed frame).
For a complex V-plane field p(f, angle) [any branch: horn only, woofer only, or a filtered sum]:
  upper / lower -6 dB half-angles (first crossing from the main-lobe peak), beamwidth, lobe centre (angle of max within +-30 deg), steering (upper - lower)/2,
  level at +-10/20/30/40 relative to on-axis, and the horn-woofer relative phase at those angles when both branches are given."""
import numpy as np
def v_plane(c, which):
    i = c["inst"]; src = {"horn": int(i["idx_horn"]), "woofer": int(i["idx_woofer"])}[which]
    return np.asarray(i["pressure"])[:, src, 1, :], np.asarray(i["angles"], float)
def half_angles(p, ang):
    out = []
    for row in np.abs(p):
        db = 20*np.log10(np.maximum(row, 1e-30)); win = np.abs(ang) <= 30; k = np.where(win)[0][np.argmax(db[win])]; ref = db[np.argmin(np.abs(ang))]
        def edge(step):
            j = k
            while 0 <= j + step < len(ang) and db[j + step] > db[k] - 6: j += step
            if not (0 <= j + step < len(ang)): return np.nan
            a0, a1, d0, d1 = ang[j], ang[j+step], db[j], db[j+step]; return a0 + (a1 - a0)*((db[k]-6) - d0)/(d1 - d0)
        up, lo = edge(+1), edge(-1)
        out.append(dict(lobe_deg=float(ang[k]), upper_deg=float(up), lower_deg=float(-lo) if np.isfinite(lo) else np.nan, peak_re_axis_db=float(db[k]-ref),
                        **{f"L{s:+d}": float(db[np.argmin(np.abs(ang-s))] - ref) for s in (-40, -30, -20, -10, 10, 20, 30, 40)}))
    for o in out: o["bw_deg"] = o["upper_deg"] + o["lower_deg"]; o["steer_deg"] = (o["upper_deg"] - o["lower_deg"])/2
    return out
def rel_phase(ph, pw, ang, angles=(-40, -20, -10, 0, 10, 20, 40)):
    return {a: np.degrees(np.angle(ph[:, np.argmin(np.abs(ang-a))] / pw[:, np.argmin(np.abs(ang-a))])) for a in angles}
if __name__ == "__main__":
    import sys, pandas as pd; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); from modes import ss, rebind
    case = sys.argv[1]; c = rebind(ss._prepare_case(Path(case))); f = np.asarray(c["inst"]["freqs"], float)
    rows = []
    for which in ("horn", "woofer"):
        p, ang = v_plane(c, which)
        for fi, o in zip(f, half_angles(p, ang)): rows.append(dict(branch=which, f=fi, **o))
    D = pd.DataFrame(rows); m = D.f.between(500, 4000)
    print(D[m][["branch", "f", "lobe_deg", "upper_deg", "lower_deg", "bw_deg", "steer_deg", "L-20", "L+20", "L-40", "L+40"]].round(1).to_string(index=False))
