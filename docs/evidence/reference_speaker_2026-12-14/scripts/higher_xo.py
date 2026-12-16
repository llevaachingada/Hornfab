"""Same complete-speaker scoring at higher crossings for X08 full pull-up and each checked pinched horn (CPU)."""
import sys, json; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent)); import speaker_loop as SL; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
def main():
    E = [("X08 pull-up 10", json.loads((SL.ROOT/"runs/speaker_loop_2026-12-16/spec/0008.done.json").read_text()))]+[(e["hash"]+" "+e["woofer"], e) for e in json.loads((SL.ROOT/"runs/pinched_cma_2026-12-16/state.json").read_text())["installed"] if "J" in e]
    J = [(n, (e["case"], e["standalone"], fx, s)) for n, e in E for fx in (850, 900, 1000, 1100, 1200, 1300) for s in (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.), ("LR4", "LR4", 1.), ("LR4", "LR4", -1.))]
    with ProcessPoolExecutor(14) as ex: Q = list(ex.map(SL.score_job, [j for _, j in J]))
    D = pd.DataFrame([dict(q, case=n) for (n, _), q in zip(J, Q)]); D.to_csv(SL.ROOT/"docs/evidence/reference_speaker_2026-12-14/data/handoff/higher_xo.csv", index=False)
    if "error" in D: print("errors", D.error.notna().sum(), D.error.dropna().unique()[:2])
    K = D[(D.sym_tol <= 6.1) & (D.loss_w <= 6) & (abs(D.fx/D.fx_target-1) <= .025)]; b = K.loc[K.groupby(["case", "fx_target"]).L_mean.idxmin()]; print(b[["case", "fx_target", "fx", "slopes", "L_mean", "L_worst", "sym_tol", "loss_w", "travel_mm"]].round(3).to_string(index=False))
    for n, e in E: print(n, {k: round(v, 2) for k, v in SL.pattern(e["standalone"]).items()})
if __name__ == "__main__": main()
