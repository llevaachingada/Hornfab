"""Route H feasibility [estimate]: robust crossover vs horn lowering (dy = 0, -10, -20, -30, -40, -60 mm, horn moved down at flush depth on the case's
own woofer field; translation estimate validated on flush poses, 126/134 verdict agreement). Lowering below the legal flush limit assumes a pocketed or
sloped cabinet top (geometry not modelled: the cabinet field is the stored one, so cabinet diffraction changes from a pocket are NOT included).
Robust = all gates (seated, ripple, SYS-18 with support gate v2) at all 25 tolerance points; fc 800-1100."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
import r6_spacing_estimate as S6; from modes import *; import estimate as E; import pandas as pd; import json
from concurrent.futures import ProcessPoolExecutor
ROOT = Path("C:/Users/hunte/Hrns/hornlab-search/system_runs/campaign_home_2026-12-11_epw8/cases")
def job(arg):
    case, dy = arg; c0 = ROOT/case; t = json.load(open(c0/"case.json"))["horn_translation_m"]
    c = rebind(E.swapped(c0, E.horn_of(c0), t[1] + dy/1000, t[2])); return [dict(case=case, dy_mm=dy, **S6.robust(c, fc)) for fc in (800, 900, 1000, 1100)]
if __name__ == "__main__":
    args = [(c, dy) for c in ("dd78be3866b6__10in", "7432736f593c__12in") for dy in (0, -10, -20, -30, -40, -60)]
    with ProcessPoolExecutor(6) as ex: D = pd.DataFrame([x for r in ex.map(job, args) for x in r])
    out = Path(__file__).resolve().parents[1]/"data/r6"; D.to_csv(out/"spacing_sweep.csv", index=False)
    print(D.pivot_table(index=["case", "dy_mm"], columns="fc", values="worst", aggfunc="first").round(2).to_string())
    print(D.pivot_table(index=["case", "dy_mm"], columns="fc", values="best_nominal", aggfunc="first").round(2).to_string())
