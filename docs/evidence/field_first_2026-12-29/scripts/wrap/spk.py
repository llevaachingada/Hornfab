"""Complete-speaker score exactly as speaker_loop.py computes it (final220 engine from the repo), on a case folder and a horn-alone folder.
   spk.py CASE_DIR HORN_DIR [workers]"""
import sys, json, warnings; warnings.filterwarnings('ignore'); from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent / 'stubs')); sys.path.insert(0, '/home/user/Hornfab'); sys.path.insert(0, '/home/user/Hornfab/docs/evidence/reference_speaker_2026-12-14/scripts')
import numpy as np; from concurrent.futures import ProcessPoolExecutor
SLOPES = [("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.), ("LR4", "LR4", 1.), ("LR4", "LR4", -1.)]
def job(a):
    case, stand, fx, sl = a; import final220 as F; from speaker_loop_score import load
    try: c = load(case, stand); p = F.solve_g(c, float(fx), sl, 10., 3); return F.row(c, p) | dict(fx_target=fx, slopes="/".join(map(str, sl)))
    except Exception as e: return dict(error=repr(e)[:300], fx_target=fx)
def pattern(stand):
    from hmodel import pattern as pt
    z = np.load(Path(stand) / 'response.npz'); f = z['freqs_hz']; w = []
    for S, a in ((z['spl_h_db'], z['h_angles_deg']), (z['spl_v_db'], z['v_angles_deg'])):
        r = []
        for k in range(len(f)):
            n = S[k] - S[k, int(np.argmin(abs(a)))]; t = 0.
            for side in (a >= 0, a <= 0): aa, v = np.abs(a[side]), n[side]; o = np.argsort(aa); aa, v = aa[o], v[o]; j = np.where(v < -6)[0]; t += aa[-1] if not len(j) else aa[j[0] - 1] + (aa[j[0]] - aa[j[0] - 1]) * (-6 - v[j[0] - 1]) / (v[j[0]] - v[j[0] - 1])
            r.append(t)
        w.append(np.array(r))
    return pt(f, *w)
def total(rows, q):
    L = {}
    for r in rows:
        if "error" in r or r["sym_tol"] > 6.1 or r["loss_w"] > 6 or abs(r["fx"] / r["fx_target"] - 1) > .025: continue
        if r["fx_target"] not in L or r["L_mean"] < L[r["fx_target"]]["L_mean"]: L[r["fx_target"]] = r
    g = lambda k: L[k]["L_mean"] if k in L else 5.; return dict(J=.4 * g(850) + .4 * g(900) + .2 * g(1000) + q['pen'], pen=q['pen'], L833=g(850), L882=g(900), L980=g(1000), best={k: {a: v[a] for a in ("L_mean", "fx", "slopes", "fh", "fw", "delay", "gain", "sym_nom")} for k, v in L.items()}, errors=sorted({r["error"] for r in rows if "error" in r})[:2])
if __name__ == "__main__":
    case, stand = sys.argv[1:3]; n = int(sys.argv[3]) if len(sys.argv) > 3 else 4
    with ProcessPoolExecutor(n) as ex: rows = list(ex.map(job, [(case, stand, fx, sl) for fx in (850, 900, 1000) for sl in SLOPES]))
    r = total(rows, pattern(stand)); print(json.dumps(r, default=float, indent=1)); json.dump(dict(r, rows=rows), open(Path(case) / 'speaker_score.json', 'w'), default=float)
