"""One-inch architecture, installed SCREENING ESTIMATE (validated flush translation estimator; overhang/R1 pose is the case R1 is validating).
Horn standalone fields placed on stored woofer fields: 12" (7432__12in donor: 12PR300 in the 420x620x420 control box) and 10" (dd78__10in donor:
10PR320 in the same box). Horn throat at the 7432 nominal (0, 508.184, -211.127) mm (same outer body) or at R1 (-103, +80). Ideal source; the driver's
output, loading and EQ are NOT in this field-level estimate. Robust search: 25 tolerance points, support gate v2, fc 800-1200."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parents[2]/"crowex_1in_system_2026-12-14/scripts"))
import r6_spacing_estimate as S6; from modes import *; import estimate as E; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
ROOT = Path("C:/Users/hunte/Hrns/hornlab-search"); CASES = ROOT/"system_runs/campaign_home_2026-12-11_epw8/cases"
HORNS = {"36mm 7432": ROOT/"runs/20261214T174608Z-screen-e27674/designs/2e92fec2ee09", "1in 310ddd": ROOT/"runs/20261214T175112Z-screen-310ddd/designs/2e92fec2ee09",
         "1in X05": ROOT/"runs/20261215T050407Z-screen-585c3b/designs/1ee25749aa88"}
Y0, Z0 = 0.508184326301248, -0.21112704565019622
POSES = {"flush": (Y0, Z0), "R1 (-103,+80)": (Y0-.103, Z0+.080), "flush -30mm (pocket)": (Y0-.030, Z0)}
def job(a):
    horn, donor, pose = a; c = rebind(E.swapped(CASES/donor, E.standalone(HORNS[horn]), *POSES[pose]))
    return [dict(horn=horn, woofer=donor.split("__")[1], pose=pose, **S6.robust(c, fc)) for fc in (800, 900, 1000, 1100, 1200)]
if __name__ == "__main__":
    args = [(h, d, p) for h in HORNS for d in ("7432736f593c__12in", "dd78be3866b6__10in") for p in POSES]
    with ProcessPoolExecutor(6) as ex: D = pd.DataFrame([x for r in ex.map(job, args) for x in r])
    out = Path(__file__).resolve().parents[1]/"data/hf_results"; D.to_csv(out/"onein_installed_estimate.csv", index=False)
    print(D.pivot_table(index=["woofer", "pose", "horn"], columns="fc", values="worst", aggfunc="first").round(2).to_string())
    print(D.pivot_table(index=["woofer", "pose", "horn"], columns="fc", values="best_nominal", aggfunc="first").round(2).to_string())
