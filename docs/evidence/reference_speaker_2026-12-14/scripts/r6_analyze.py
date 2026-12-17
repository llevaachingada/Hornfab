"""R6 solved (dd78 / 10PR320 on 10in_28L, 29.74 L, +10 mm spacing) vs the stored 10in control, then flush one-inch options on R6's solved woofer field.
Flush estimator only (validated; R1 falsified it for overhang). Same rule everywhere: 25 tolerance points, support gate v2, coarse grid, fc 800-1000."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
import r6_spacing_estimate as S6; from modes import *; import estimate as E; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
ROOT = Path("C:/Users/hunte/Hrns/hornlab-search"); B = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"; CTL = B/"dd78be3866b6__10in"; R6 = B/"dd78be3866b6__10in_28L_land10p5c/case"
DD = ROOT/"runs/smoke_speaker_v1d/20261214T183530Z-screen-1e4445/designs/dd78be3866b6"
H1 = {"1in 2e92": ROOT/"runs/20261214T175112Z-screen-310ddd/designs/2e92fec2ee09", "1in X04": ROOT/"runs/20261215T050239Z-screen-5b5995/designs/40a696512195", "1in X05": ROOT/"runs/20261215T050407Z-screen-585c3b/designs/1ee25749aa88"}
def flush(d):                                   # nominal: rim GAP 20 mm above the 235 mm top, mouth plane z = 0; extents from the solved mesh
    import meshio; p = meshio.read(d/"mesh.msh").points; s = 1000. if np.ptp(p[:, 0]) > 5 else 1.; return .235+.020+np.max(np.abs(p[:, 1]))/s, -np.max(p[:, 2])/s
def build(n):
    if n == "control solved": return rebind(ss._prepare_case(CTL))
    if n == "R6 solved": return rebind(ss._prepare_case(R6))
    d = DD if n == "dd78 est on R6" else H1[n]; return rebind(E.swapped(R6, E.standalone(d), *flush(d)))
NAMES = ["control solved", "R6 solved", "dd78 est on R6", *H1]
def job(a): return dict(case=a[0], **S6.robust(build(a[0]), a[1]))
if __name__ == "__main__":
    for n, d in {"dd78": DD, **H1}.items(): print(n, "flush throat y,z mm", np.round(np.array(flush(d))*1000, 1))
    c, r = build("control solved"), build("R6 solved"); f = np.asarray(r["inst"]["freqs"], float); ang = np.asarray(r["inst"]["angles"], float); V = np.asarray(r["inst"]["obs"].vertical); H = np.asarray(r["inst"]["obs"].horizontal); m = (f >= 700) & (f <= 1200)
    for lab, idx in (("V", V), ("H", H)):
        s = idx[np.abs(ang) <= 20]
        for k in ("p_woofer", "p_horn"): print(lab, "+-20", k, "R6/control level rms dB", round(float(np.sqrt(np.mean((20*np.log10(np.abs(r["inst"][k][m][:, s]/c["inst"][k][m][:, s])))**2))), 2))
    with ProcessPoolExecutor(6) as ex: D = pd.DataFrame(ex.map(job, [(n, fc) for n in NAMES for fc in (800, 850, 900, 1000)]))
    D.to_csv(Path(__file__).resolve().parents[1]/"data/r6/r6_solved.csv", index=False)
    print("\nrobust worst corner:"); print(D.pivot(index="case", columns="fc", values="worst").reindex(NAMES).round(2).to_string()); print("\nbest nominal:"); print(D.pivot(index="case", columns="fc", values="best_nominal").reindex(NAMES).round(2).to_string())
