"""Offline recovery of saved installed and standalone responses; no solves."""
import json, os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import speaker_loop as SL
import handoff_cma as HC
import variants25 as V
ROOT = Path(__file__).resolve().parents[4]
SRC = ROOT / 'runs/variants25_2026-12-16/spec'
OUT = Path(__file__).resolve().parents[1] / 'data/recovered_variants.json'
FX = (900, 1000, 1100)
SLOPES = (("LR2", "LR8", 1.), ("LR2", "LR8", -1.), ("LR4", "LR8", 1.), ("LR4", "LR8", -1.))
def main():
    results = []
    files = sorted(list(SRC.glob('s_19_*.done.json')) + list(SRC.glob('s_20_*.done.json')))
    for f in files:
        r = json.loads(f.read_text()); k = r['id'][2:].rsplit('_', 1)[0]
        with ProcessPoolExecutor(max_workers=4) as ex:
            rows = list(ex.map(SL.score_job, [(r['case'], r['standalone'], fx, s) for fx in FX for s in SLOPES]))
        best = {}; rejected = {'error': 0, 'sym_tol': 0, 'loss_w': 0, 'fx': 0}
        for q in rows:
            if 'error' in q: rejected['error'] += 1; continue
            if q['sym_tol'] > 6.1: rejected['sym_tol'] += 1; continue
            if q['loss_w'] > 6: rejected['loss_w'] += 1; continue
            if abs(q['fx']/q['fx_target']-1) > .025: rejected['fx'] += 1; continue
            fx = q['fx_target']
            if fx not in best or q['L_mean'] < best[fx]['L_mean']: best[fx] = q
        (h, terms), _ = HC.rescore(r['standalone'], HC.R4[0 if V.V[k][1] == 50 else 1])
        L = [best[x]['L_mean'] if x in best else None for x in FX]
        results.append(dict(id=r['id'], targets_available=sorted(best), losses=L, horn=h, P=None if None in L else .35*L[0]+.4*L[1]+.25*L[2]+.25*h, refusals_first_reason=rejected, rows=rows, terms=terms, source=str(f)))
        OUT.parent.mkdir(parents=True, exist_ok=True); OUT.write_text(json.dumps(results, indent=2, default=float))
        print(r['id'], 'available', sorted(best), 'losses', L, 'P', results[-1]['P'], 'refusals', rejected, flush=True)
if __name__ == '__main__': main()

