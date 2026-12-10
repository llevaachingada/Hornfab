"""Single-process replacement for the stopped 03_rescore run, for the rows the 2026-11-30 ledger already scored.

H (proposed home700 pm5) and K (400box hconst) share every v11 term with the canonical brief C except cov_profile,
constancy and the cov_profile weight, so J_H / J_K = stored ledger terms + those terms recomputed by the production
functions from the stored widths. Checked against full production scoring on the 03_rescore sample. The favourites the
ledger lacks are scored directly. Writes rescore_ledger.npz in the 03_rescore layout.
"""
import importlib, json, time
from types import SimpleNamespace as NS
from common import *
R3 = importlib.import_module("03_rescore"); R3.init(); B = R3._B; TT = ["J", *R3.TERMS]
from hornlab_search.objective import scalar_v9 as V9
from hornlab_search.objective.scalar_v11 import resolve_v11_weights
t0 = time.time(); s = snap(); led = {}
for line in open(ROOT / "runs/ledgers/v11_common_2026-11-30/ledger.jsonl", encoding="utf-8"):
    r = json.loads(line); c = r.get("canonical") or {}
    if c.get("status") == "exact_complete": led[(r["run"].replace("\\", "/"), c["score_id"])] = c["terms"]
ids = [i for i in np.nonzero(np.isfinite(s._cols["canonical_j"]))[0] if not s.obs[i].get("dup_of") and not s.obs[i].get("exclusion")]
NAMES = ["C", "H", "K"]; A = np.full((len(ids), 3, len(TT)), np.nan); miss = 0
W = {b: resolve_v11_weights(B[b].weights, B[b].objective_params) for b in NAMES}
KEYS = [k for k in R3.TERMS if k not in ("lfp20_hz", "lfp50_hz", "penalty", "cd_status_code")]
for n, i in enumerate(ids):
    l = s.obs[i]["ledger"]; t = led.get((l["run"].replace("\\", "/"), l["canonical"]["score_id"]))
    if t is None: miss += 1; continue
    g, p = s.row_grid[i]; g = s.grids[g]; f = np.asarray(g["freqs"], float); m = NS(freqs_hz=f, bw_h_deg=g["bw_h"][p], bw_v_deg=g["bw_v"][p])
    for q, b in enumerate(NAMES):
        T = B[b].target; p9 = B[b].objective_params.v10.v9; u = dict(t); band = (f >= T.band_lo_hz) & (f <= T.band_hi_hz)
        if b != "C":
            u["cov_profile"] = V9._cov_profile_term(m, T, f, band, p9) / p9.tolerances["cov_profile"]
            u["constancy"] = V9._constancy_term(m, T, f, band, p9) / p9.constancy["tolerance"] if p9.constancy else 0.0
        J = sum(W[b].get(k, 0) * u[k] for k in KEYS if k in W[b])
        A[n, q] = [J, *[float(u.get(k, np.nan)) for k in R3.TERMS]]
z = np.load(HERE / "rescore_sample.npz"); pos = {int(i): k for k, i in enumerate(ids)}; e = {b: [] for b in NAMES}
for k, i in enumerate(z["ids"]):
    if int(i) in pos:
        for q, b in enumerate(NAMES): e[b].append(abs(A[pos[int(i)], q, 0] - z["A"][k, list(z["briefs"]).index(b), 0]))
print("ledger rows", len(ids), "terms missing", miss, "| max |error| vs full scoring:", {b: (len(v), float(np.nanmax(v))) for b, v in e.items()})
ex = [s.by_key[fav_key(s, run, h)] for _, h, _, run in favorites()]; ex = [i for i in ex if i not in pos]
X = R3.work([s.obs[i]["key"] + "/response.npz" for i in ex]); ki = [list(R3.BRIEFS).index(b) for b in NAMES]
A = np.concatenate([A, np.stack([x[0][ki] for x in X])]); ids = np.array([*ids, *ex])
print("favourites scored directly", len(ex), "seconds", round(time.time() - t0, 1))
np.savez_compressed(HERE / "rescore_ledger.npz", ids=ids, A=A, briefs=NAMES, terms=TT, gen=GEN)
