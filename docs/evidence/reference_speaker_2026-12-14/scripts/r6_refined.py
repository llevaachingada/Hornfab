"""Refined robust search (fine() of x04_r1_bracket) for the flush estimates on R6's solved woofer field; compares with R6 solved = 5.627 dB at 800 Hz, none at 850."""
import sys; from pathlib import Path; sys.path.insert(0, str(Path(__file__).resolve().parent))
import r6_analyze as R, x04_r1_bracket as X; import pandas as pd; from concurrent.futures import ProcessPoolExecutor
def job(a): return dict(case=a[0], **X.fine(R.build(a[0]), a[1]))
if __name__ == "__main__":
    with ProcessPoolExecutor(8) as ex: D = pd.DataFrame(ex.map(job, [(n, fc) for n in ("dd78 est on R6", "1in 2e92", "1in X04", "1in X05") for fc in (800, 850, 900)]))
    D.to_csv(Path(__file__).resolve().parents[1]/"data/r6/r6_refined_estimates.csv", index=False); print(D.round(3).to_string(index=False))
