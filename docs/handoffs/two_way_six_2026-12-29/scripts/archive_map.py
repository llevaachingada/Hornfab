"""Best stored horn for every combination of mouth height and opening toward the woofer. CPU only, no solve, about 90 seconds.

    .venv\\Scripts\\python.exe -B docs/handoffs/two_way_six_2026-12-29/scripts/archive_map.py [--rescan]

Every stored horn is judged on the band it was solved in. None is dropped for a missing top octave (owner, 2026-12-29); the column
``top_hz`` says where its data ends. A 36 mm horn is also read as its exact 1-inch copy: lengths x 12.7/18, frequencies x 18/12.7.
quality (lower is better) = beam steadiness and angle (H from 1.5 kHz, V from 2 kHz, windows 75-85 and 45-55 or 55-65)
        + 0.15 per dB of crossover output lost below -1 dB (mean throat resistance, 800-1400 Hz) + a cost for a ringing throat.
Research measure of this handoff only. Never rank it against J, F or L.
"""
import json, os, sys, time
from pathlib import Path
import numpy as np
R = Path(__file__).resolve().parents[4]; OUT = Path(__file__).resolve().parents[1] / "data"; WORK = R / "runs/two_way_six_2026-12-29"
REF = np.load(R / "docs/evidence/reference_speaker_2026-12-14/data/handoff/woofer_h_ref.npz"); RF, RA, W10, W12 = (REF[k] for k in ("freqs_hz", "angles_deg", "w10", "w12"))


def widths(S, a):
    """-6 dB full width per frequency, first crossing on each side"""
    S = S - S[:, [int(np.argmin(abs(a)))]]; out = np.zeros(len(S)); r = np.arange(len(S))
    for side in (a >= 0, a <= 0):
        x = abs(a[side]); k = np.argsort(x); x = x[k]; v = S[:, side][:, k]; b = v < -6; j = np.maximum(b.argmax(1), 1); v0, v1 = v[r, j - 1], v[r, j]
        out += np.where(b.any(1), x[j - 1] + (x[j] - x[j - 1]) * (-6 - v0) / np.where(v1 == v0, -1e-9, v1 - v0), x[-1])
    return out


def judge(f, S, wh, wv, a, re):
    lf, hi = np.log(f), min(f[-1], 12700.); at = lambda q, y: float(np.interp(np.log(q), lf, y)); N = S - S[:, [int(np.argmin(abs(a)))]]; N = (N + N[:, ::-1]) / 2 if np.allclose(a, -a[::-1]) else N
    def plane(w, lo): y = np.interp(np.log(np.geomspace(lo, hi, 60)), lf, w); return float(y.mean()), float(y.std())
    (hm, hr), (vm, vr) = plane(wh, 1500.), plane(wv, 2000.); c = np.stack([np.interp(np.log(RF), lf, np.array([np.interp(q, a, r) for r in N])) for q in RA], 1); z = np.interp(np.log(np.geomspace(800, 1400, 24)), lf, re)
    return dict(H=hm, Hr=hr, V=vm, Vr=vr, H900=at(900, wh), H1200=at(1200, wh), miss10=float(np.sqrt(np.mean((c - W10) ** 2))), miss12=float(np.sqrt(np.mean((c - W12) ** 2))), out_db=float(10 * np.log10(np.mean(np.clip(z, 1e-3, None)))), rez830=at(830, re), zpeak=float(np.interp(np.log(np.geomspace(700, 2000, 40)), lf, re).max()), top_hz=float(f[-1]))


def one(p):
    try:
        z = np.load(p); f = np.asarray(z["freqs_hz"], float)
        if len(f) < 10 or f[-1] < 5000: return None
        a, b, S, V, zt = np.asarray(z["h_angles_deg"], float), np.asarray(z["v_angles_deg"], float), np.asarray(z["spl_h_db"], float), np.asarray(z["spl_v_db"], float), z["z_throat"]
        if zt.shape != f.shape or not (np.isfinite(S).all() and np.isfinite(V).all()) or a.max() < 60 or b.max() < 60: return None
        d = p.parent; m = json.loads((d / "mesh_meta.json").read_text(encoding="utf8")); q = str((m.get("result") or {}).get("quadrants") or ""); bb = (m.get("summary") or {}).get("bbox_m") or m["result"]["bbox_m"]; j = json.loads((d / "design.json").read_text(encoding="utf8")); g = (j.get("params") or {}).get("grid") or {}; rows = g.get("rows") if isinstance(g, dict) else None; rows = rows if isinstance(rows, dict) else {}
        W = 1e3 * (2 * max(bb[3], -bb[0]) if q in ("1", "14") else bb[3] - bb[0]); T = 1e3 * (2 * max(bb[4], -bb[1]) if q in ("1", "12") else bb[4] - bb[1]); D = 1e3 * (bb[5] - bb[2]); r0 = ((m.get("grid") or {}).get("meta") or {}).get("throat_radius_mm"); wh, wv, re = widths(S, a), widths(V, b), np.real(zt); out = []
        for s in (1., 12.7 / 18):
            ff = f / s
            if ff[0] <= 860 and ff[-1] >= 7000: out.append(dict(hash=d.name, run=str(d.parents[1].relative_to(R / "runs")), scale=round(s, 4), kind=str(rows.get("type") or (g.get("name") if isinstance(g, dict) else "") or j.get("family")), width_mm=W * s, height_mm=T * s, depth_mm=D * s, exit_r=(r0 * s if r0 else None), **judge(ff, S, wh, wv, a, re)))
        return out
    except Exception: return None


def main():
    import pandas as pd; from concurrent.futures import ProcessPoolExecutor
    t = time.time(); C = WORK / "archive_scan.pkl"
    if C.exists() and "--rescan" not in sys.argv: D = pd.read_pickle(C)
    else:
        P = [p for r in os.scandir(R / "runs") if r.name[:3] == "202" and (Path(r.path) / "designs").is_dir() for p in (Path(r.path) / "designs").glob("*/response.npz")] + list((R / "runs/spline_handles_2026-12-26").glob("*/designs/*/response.npz"))
        with ProcessPoolExecutor(14) as ex: D = pd.DataFrame([x for r in ex.map(one, P, chunksize=100) if r for x in r])
        WORK.mkdir(parents=True, exist_ok=True); D.to_pickle(C)
    n_all = D.hash.nunique(); miss = lambda x, lo, hi: np.maximum(0, np.maximum(lo - x, x - hi)); beam = lambda lo, hi: .5 * np.maximum(D.Hr, D.Vr) / 3 + .5 * np.sqrt((D.Hr ** 2 + D.Vr ** 2) / 2) / 3 + 2 * ((miss(D.H, 75, 85) / 5) ** 2 + (miss(D.V, lo, hi) / 5) ** 2)
    D["quality"] = np.minimum(beam(45, 55), beam(55, 65)) + np.clip(-1 - D.out_db, 0, None) * .15 + .5 * np.clip(D.zpeak - 1.6, 0, None); D = D[(D.width_mm.between(150, 500)) & (D.height_mm.between(120, 330)) & (D.exit_r.isna() | D.exit_r.between(12, 18.6))].copy()
    D["height"] = pd.cut(D.height_mm, [0, 190, 220, 250, 285, 330]); D["opens_to"] = pd.cut(D.H900, [0, 85, 100, 115, 130, 181]); E = D.sort_values("quality").groupby(["height", "opens_to"], observed=True).head(3).sort_values(["height", "opens_to", "quality"])
    OUT.mkdir(exist_ok=True); E.round(3).to_csv(OUT / "archive_elites.csv", index=False); print(f"{n_all} horns judged, {D.hash.nunique()} fit the size and exit range, {time.time() - t:.0f} s"); print(E.groupby(["height", "opens_to"], observed=True).head(1).pivot(index="height", columns="opens_to", values="quality").round(2).to_string())
    G = D[D.quality < 1.8].drop_duplicates(["hash", "scale"]); b = pd.cut(G.width_mm, [200, 260, 300, 340, 380, 420, 460, 500]); print(f"\n{len(G)} good horns: outer mouth width against H width at 900 Hz, correlation {np.corrcoef(np.log(G.width_mm), G.H900)[0, 1]:.2f}"); print(G.groupby(b, observed=True).agg(horns=("hash", "size"), H900=("H900", "median"), H1200=("H1200", "median"), miss12_db=("miss12", "median"), out_db=("out_db", "median")).round(1).to_string()); return D


if __name__ == "__main__": main()
