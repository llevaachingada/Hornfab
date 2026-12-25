"""PROBE. Same horn, same frequencies: the solve HornFab stored overnight (its own engine) against the solve that came back from the Boundary Lab window."""
import json, sys, warnings; warnings.filterwarnings("ignore")
from pathlib import Path
import numpy as np
from hornlab_search.objective.replay import brief_from_config, _dispatch
from hornlab_search.search.evaluate import metrics_from_response
from hornlab_search.types import Response
L = Path(sys.argv[1]); run, design = sys.argv[2], sys.argv[3]; A = np.load(L/"runs"/run/"designs"/design/"response.npz", allow_pickle=True); z = np.load(L/"from_boundary_lab"/design/"field.npz"); br = brief_from_config(L/"runs"/run/"config.yaml")
f = z["f"]; o = np.argsort(f); f = f[o]; a = z["ang"]; k = np.abs(a) <= 90.001; acc = lambda p: np.conj(p[o])/(-2j*np.pi*f[:, None]); db = lambda p: 20*np.log10(np.abs(p)/20e-6); h, v, s = acc(z["h"][:, k]), acc(z["v"][:, k]), acc(z["s"])
print("frequencies equal:", np.allclose(f, A["freqs_hz"], rtol=2e-5), "| angles equal:", np.allclose(a[k], A["h_angles_deg"])); n = lambda x: x - x[:, [x.shape[1]//2]]
for nm, x, y in (("H", db(h), A["spl_h_db"]), ("V", db(v), A["spl_v_db"])): print(f"{nm}: biggest difference {np.abs(x-y).max():.4f} dB absolute, {np.abs(n(x)-n(y)).max():.4f} dB relative to on axis")
th, ph = z["th"], z["ph"]; dirs = np.c_[np.sin(th)*np.cos(ph), np.sin(th)*np.sin(ph), np.cos(th)]; print("sphere points: Boundary Lab", len(th), "| HornFab", len(A["balloon_dirs"])); u = np.unique(np.round(th, 6)); print("rings:", len(u), "| points per ring:", [int(np.sum(np.isclose(th, t, atol=1e-5))) for t in u][:8])
grid = A["meta"].item() if A["meta"].dtype == object else json.loads(str(A["meta"])); G = {"balloon_grid": grid["balloon_grid"]}
def J(H, V, S, D, tag, meta={}):
    r = Response(f, A["h_angles_deg"], A["v_angles_deg"], H, V, D, S, None, None, None, None, tag, None, {"distance_m": 10.0} | meta); m = metrics_from_response(r, br.target); j, t = _dispatch(br.objective_version, m, r, br.target, br.weights, br.objective_params); print(f"{tag:58s} J {j:.4f} | DI {np.round(m.di_db, 2)}"); return m
J(A["spl_h_db"], A["spl_v_db"], A["spl_balloon_db"], A["balloon_dirs"], "stored solve, HornFab's own engine", G); J(db(h), db(v), db(s), dirs, "Boundary Lab solve, its sphere points, equal weights"); J(db(h), db(v), A["spl_balloon_db"], A["balloon_dirs"], "Boundary Lab beams with HornFab's sphere points", G)
print("score written in the run folder:", [r["objective"] for r in map(json.loads, (L/"runs"/run/"search.ndjson").read_text().splitlines()) if r["design_hash"] == design][0], "| HornFab sphere grid", G["balloon_grid"], "rings x spokes")
print("level offset H, all points:", np.round((db(h)-A["spl_h_db"]).mean(), 4), "+-", np.round((db(h)-A["spl_h_db"]).std(), 5), "dB; 20 log10(1.21/1.2041) =", round(20*np.log10(1.21/1.2041), 4))
