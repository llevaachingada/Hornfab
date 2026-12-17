"""220 mm spacing on the R6 box (cone y 94, throat y 314 mm), horn foremost point +80 / +120 mm. CPU bracket, NOT a prediction of a pass.
Horn: standalone field translated (R1 showed 0.32 dB / 2 deg residual for this step). Woofer field, the unknown:
  'flush' = R6 solved woofer field, i.e. no overhang scattering (optimistic bound in this model)
  'R1 ratio' = the same multiplied by R1 posed/control woofer ratio per frequency and direction (12-inch, 265 mm, +80; a transfer, not a solve)
Refined 25-point robust search as x04_r1_bracket.fine."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import x04_r1_bracket as X, r6_analyze as RA; from modes import *; import estimate as E; import pandas as pd, meshio; from concurrent.futures import ProcessPoolExecutor
O = Path(__file__).resolve().parents[1]/"data/pose220/bounds.csv"
D = {"X04": RA.H1["1in X04"], "310ddd": RA.H1["1in 2e92"]}
def depth(d): p = meshio.read(d/"mesh.msh").points; return float(p[:, 2].max()*(.001 if np.ptp(p[:, 0]) > 5 else 1.))
def job(a):
    h, z, w, fc = a; d = D[h]; e = E.swapped(X.R6, E.standalone(d), .314, z/1000-depth(d))
    if w == "R1 ratio":
        s, c = ss._prepare_case(X.POS), ss._prepare_case(X.CTL); r = s["inst"]["p_woofer"]/c["inst"]["p_woofer"]; i = dict(e["inst"]); assert r.shape == i["p_woofer"].shape; i["p_woofer"] = i["p_woofer"]*r; e = dict(e); e["inst"] = i
    return dict(horn=h, z=z, woofer=w, **X.fine(rebind(e), fc))
if __name__ == "__main__":                          # one row written per finished job, so a stop loses nothing
    from concurrent.futures import as_completed
    J = [(h, z, w, fc) for fc in (1000, 900, 800) for h in D for z in (80, 120) for w in ("flush", "R1 ratio")]; rows = []
    with ProcessPoolExecutor(8) as ex:
        for k in as_completed([ex.submit(job, j) for j in J]): rows.append(k.result()); pd.DataFrame(rows).sort_values(["horn", "z", "woofer", "fc"]).to_csv(O, index=False)
    print(pd.DataFrame(rows).sort_values(["horn", "z", "woofer", "fc"]).round(3).to_string(index=False)); print("DONE")
