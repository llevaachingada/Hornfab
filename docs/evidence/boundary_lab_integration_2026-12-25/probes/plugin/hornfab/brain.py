"""PROBE. HornFab side of the panel: proposes shapes (CMA-ES) and scores solved fields. JSON lines on stdin/stdout."""
import json, os, sys
import cma, numpy as np
from pathlib import Path
from hornlab_search.objective.replay import load_brief_context, _dispatch
from hornlab_search.search.evaluate import metrics_from_response
from hornlab_search.types import Response
br = load_brief_context(os.environ["HORNFAB_BRIEF"]); es, X, Y, KN = None, [], [], {}
def say(**k): print(json.dumps(k, default=float), flush=True)
def score(path):
    z = np.load(path); f = z["f"]; o = np.argsort(f); f = f[o]; a = z["ang"]; keep = np.abs(a) <= 90.001; a = a[keep]
    acc = lambda p: np.conj(p[o]) / (-2j*np.pi*f[:, None]); db = lambda p: 20*np.log10(np.abs(p)/20e-6)
    h, v, s = acc(z["h"][:, keep]), acc(z["v"][:, keep]), acc(z["s"]); th, ph = z["th"], z["ph"]
    r = Response(f, a, a.copy(), db(h), db(v), np.c_[np.sin(th)*np.cos(ph), np.sin(th)*np.sin(ph), np.cos(th)], db(s), None, h, v, s, "boundary_lab", None, {"distance_m": 2.0})
    m = metrics_from_response(r, br.target); J, t = _dispatch(br.objective_version, m, r, br.target, br.weights, br.objective_params)
    return dict(J=J, f=f.tolist(), bw_h=m.bw_h_deg.tolist(), bw_v=m.bw_v_deg.tolist(), di=m.di_db.tolist(), th=br.target.coverage_h_deg, tv=br.target.coverage_v_deg)
for line in sys.stdin:
    q = json.loads(line)
    if q["cmd"] == "start":
        KN = q["knobs"]; es = cma.CMAEvolutionStrategy([(q["x0"][k]-lo)/(hi-lo) for k, (lo, hi) in KN.items()], 0.22, {"popsize": 5, "seed": 11, "bounds": [0, 1], "verbose": -9}); X, Y = [], []; say(ok=True)
    elif q["cmd"] == "ask":
        if not X or len(Y) == len(X):
            if X: es.tell(X, Y)
            X, Y = es.ask(), []
        say(params={k: float(lo+(hi-lo)*np.clip(x, 0, 1)) for x, (k, (lo, hi)) in zip(X[len(Y)], KN.items())})
    elif q["cmd"] == "score":
        s = score(q["npz"]); 
        if q.get("tell"): Y.append(s["J"])
        say(**s)
    elif q["cmd"] == "refused": Y.append(1e3); say(ok=True)
