"""Aperture lead: matched vs similarity evidence, native points only.
MATCHED (same body knobs, same 2 deg start, near-flat auto caps; only exit radius and the OS r0 it implies differ):
  36 mm  S00  runs/20261214T174608Z-screen-e27674 (to 12.7k) + 7432 F1 bands (12.7-18k, quarter record of the same knobs)
  25.4 mm     runs/20261214T175112Z-screen-310ddd (to 12.7k) + hf16k_aperture_bandB (12.7-18k)
ACTUAL 1" GEOMETRY VARIANTS: Stage A X04 (5b5995), X05 (585c3b).
SIMILARITY (36 mm solves read at f / 0.7056): S1 ddef (band A), S2 4f95 dense (28 pts to 11.3k -> 16k at 1" scale). Labelled, never merged with matched.
Per point: H, V width, edge levels H40/V25, axial dip; per response: Re z at 900/1200 Hz; DI from the balloon (sin-theta weighted) at HF points."""
import json, sys, numpy as np, pandas as pd; from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); from hf16k_metrics import width
ROOT = Path(__file__).resolve().parents[4]; A = ROOT/"runs/analysis"
def resp(p): return np.load(p)
def di(z, k):
    d = z["balloon_dirs"]; w = np.sin(np.arccos(np.clip(d[:, 2], -1, 1))); P = 10**(z["spl_balloon_db"][k]/10)
    i0 = int(np.argmin(abs(z["h_angles_deg"]))); return float(z["spl_h_db"][k, i0] - 10*np.log10((P*w).sum()/w.sum()))
def rows(tag, cls, p, scale=1.0):
    z = resp(p); f = z["freqs_hz"]; ha, va = z["h_angles_deg"], z["v_angles_deg"]; H, V = z["spl_h_db"], z["spl_v_db"]; i0 = int(np.argmin(abs(ha))); out = []
    for k, fi in enumerate(f):
        out.append(dict(arm=tag, cls=cls, f_native=float(fi), f=float(fi)/scale, H=width(H, ha, k), V=width(V, va, k), eH40=float(H[k, np.argmin(abs(ha-40))]-H[k, i0]),
                        eV25=float(V[k, np.argmin(abs(va-25))]-V[k, i0]), axdip=float(max(H[k, abs(ha) <= 30].max(), V[k, abs(va) <= 30].max())-H[k, i0]),
                        DI=di(z, k) if "balloon_dirs" in z.files else np.nan, rez=float(np.real(z["z_throat"][k]))))
    return out
S = 25.4/36.0
L = []
L += rows("36mm S00", "matched", ROOT/"runs/20261214T174608Z-screen-e27674/designs/2e92fec2ee09/response.npz")
for b in "AB": L += rows("36mm S00", "matched", ROOT/f"runs/analysis/senior_review_2026-12-14/hf/f1/7432736f593c/bands/{b}/response.npz")
L += rows("25.4mm 310ddd", "matched", ROOT/"runs/20261214T175112Z-screen-310ddd/designs/2e92fec2ee09/response.npz")
L += rows("25.4mm 310ddd", "matched", A/"reference_speaker_2026-12-14/hf16k_aperture_bandB/2e92fec2ee09/bands/B/response.npz")
L += rows("X04 1in kv3", "actual 1in", ROOT/"runs/20261215T050239Z-screen-5b5995/designs/40a696512195/response.npz")
L += rows("X05 1in kh2 kv4 ah42", "actual 1in", ROOT/"runs/20261215T050407Z-screen-585c3b/designs/1ee25749aa88/response.npz")
L += rows("S1 ddef similarity", "similarity", A/"crowex_1in_system_2026-12-14/s1/ddef6e303c05/bands/A/response.npz", S)
L += rows("S2 4f95 similarity", "similarity", ROOT/"runs/20261215T050537Z-screen-905857/designs/4f9521493af3/response.npz", S)
D = pd.DataFrame(L).drop_duplicates(["arm", "f_native"]); out = Path(__file__).resolve().parents[1]/"data/hf_results"; D.to_csv(out/"aperture_matched.csv", index=False)
T = [900, 1200, 2000, 5000, 8000, 10000, 12700, 14250, 16000, 18000]
def near(g, t): k = (g.f - t).abs().idxmin(); return g.loc[k] if abs(g.loc[k].f - t)/t < .04 else None
rep = []
for arm, g in D.groupby("arm", sort=False):
    for t in T:
        r = near(g, t)
        if r is not None: rep.append(dict(arm=arm, cls=r.cls, f=t, H=r.H, V=r.V, eH40=r.eH40, eV25=r.eV25, axdip=r.axdip, DI=r.DI, rez=r.rez))
R_ = pd.DataFrame(rep)
for q in ("H", "V", "rez", "DI", "axdip"):
    print(f"\n{q}:"); print(R_.pivot_table(index=["cls", "arm"], columns="f", values=q, sort=False).round(2).to_string())
