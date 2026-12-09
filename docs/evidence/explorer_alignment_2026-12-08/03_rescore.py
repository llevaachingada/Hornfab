"""CPU-only re-score of every stored response that supports 700-8000 Hz under five v11 briefs (production scorer).

Two report-only diagnostics (beam-shape fit, v4 diagonal; weight 0 in every v11 brief here) are stubbed for speed.
Parity against the 2026-11-30 ledger is checked at the end. Saves parts as it goes and resumes from them; writes
rescore.npz when every row is done, rescore_partial.npz before that. rescore_sample.npz came from the first version.
"""
import sys, time
from concurrent.futures import ProcessPoolExecutor
from common import *
E = ROOT / "examples/briefs"
BRIEFS = {"C": E / "cd_v11_2026-11-20/room_landscape_80x50_700_hf1440_v11cd.yaml",
          "H": HERE / "proposed_home700_pm5.yaml",
          "P": E / "home_xo900_2026-11-20/room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml",
          "K": E / "cd_v11_2026-11-20/room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.yaml",
          "X": E / "compact400_2026-11-19/compact400_xo1000_80x50_hf1440_v11cd_open_pm5const_2026-11-27.yaml"}
TERMS = ("cov_profile", "constancy", "rip", "flat", "flat_cv", "load", "dislope", "di_roughness", "cd_lw", "cd_di_std",
         "cd_nacc", "offaxis_smooth", "lfp20_hz", "lfp50_hz", "penalty", "cd_status_code")
_B = None


def init():
    global _B
    import logging; logging.disable(logging.CRITICAL)
    try:
        import psutil; psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    except Exception: pass
    from hornlab_search.objective import replay as R, scalar_v4, scalar_v9, scalar_v10, scalar_v7
    from hornlab_search.search import evaluate as EV
    EV.directivity_extras = lambda *a, **k: {}
    for m in (scalar_v4, scalar_v7, scalar_v9, scalar_v10):
        if hasattr(m, "_diag_term"): m._diag_term = lambda *a, **k: 0.0
    _B = {k: R.load_brief_context(p) for k, p in BRIEFS.items()}


def work(paths):
    from hornlab_search.solve.cache import load_response
    from hornlab_search.search.evaluate import metrics_from_response
    from hornlab_search.objective.scalar_v11 import objective_v11
    out = []
    for p in paths:
        a = np.full((len(BRIEFS), 1 + len(TERMS)), np.nan); err = ""
        try:
            r = load_response(ROOT / p)
            for n, b in enumerate(_B.values()):
                m = metrics_from_response(r, b.target)
                j, t = objective_v11(m, r, True, b.target, b.weights, b.objective_params)
                a[n, 0] = j; a[n, 1:] = [float(t.get(k, np.nan)) for k in TERMS]
        except Exception as e:  # noqa: BLE001
            err = f"{type(e).__name__}: {e}"[:120]
        out.append((a, err))
    return out


def run_parts(ids, paths, parts, *, processes, limit, save_every, fn=work, initializer=init, guard=lambda: None):
    """Score rows with no saved part yet, at most `limit`, saving every `save_every` rows. Returns (new, left)."""
    from concurrent.futures import FIRST_COMPLETED, wait
    parts.mkdir(parents=True, exist_ok=True)
    done = {int(i) for p in parts.glob("part-*.npz") for i in np.load(p)["ids"]}
    todo = [(i, p) for i, p in zip(ids, paths) if i not in done]
    now = todo[:limit]; chunks = [now[k:k + save_every] for k in range(0, len(now), save_every)]; new = 0
    def save(ch, res):
        tmp = parts / f".tmp-{ch[0][0]}.npz"
        np.savez_compressed(tmp, ids=np.array([i for i, _ in ch]), A=np.stack([r[0] for r in res]), err=np.array([r[1] for r in res]))
        tmp.replace(parts / f"part-{ch[0][0]:06d}-{len(ch)}.npz")       # a killed run leaves no half part
    with ProcessPoolExecutor(processes, initializer=initializer) as ex:
        fut = {ex.submit(fn, [p for _, p in ch]): ch for ch in chunks}
        while fut:
            for f in wait(fut, return_when=FIRST_COMPLETED)[0]:
                if guard(): [x.cancel() for x in fut]; raise SystemExit('STOPPED by guard: ' + guard())
                ch = fut.pop(f); save(ch, f.result()); new += len(ch); print(f"saved {new}/{len(now)}", flush=True)
    return new, len(todo) - new


if __name__ == "__main__":
    import argparse, hashlib
    ap = argparse.ArgumentParser(description="Resumable. Older briefs; superseded by 12_full_score.py (owner goal).")
    ap.add_argument("--limit", type=int, required=True, help="most rows to score in this call")
    ap.add_argument("--processes", type=int, default=1, choices=(1, 2, 3, 4))
    ap.add_argument("--save-every", type=int, default=200)
    a = ap.parse_args()
    s = snap(); c = descriptors(s); t0 = time.time()
    ids = [i for i, o in enumerate(s.obs) if not o.get("dup_of") and not o.get("exclusion") and o.get("has_response")
           and np.isfinite(c["h_mean"][i])]
    tag = hashlib.sha256(b"".join(p.read_bytes() for p in BRIEFS.values()) + GEN.encode()).hexdigest()[:10]   # changed brief = new parts
    parts = HERE / f"rescore_parts_{tag}"
    new, left = run_parts(ids, [s.obs[i]["key"] + "/response.npz" for i in ids], parts, processes=a.processes, limit=a.limit, save_every=a.save_every)
    Z = [np.load(p) for p in sorted(parts.glob("part-*.npz"))]
    I = np.concatenate([z["ids"] for z in Z]); A = np.concatenate([z["A"] for z in Z]); err = np.concatenate([z["err"] for z in Z])
    L = s._cols["canonical_j"][I]; ok = np.isfinite(L) & np.isfinite(A[:, 0, 0]); d = np.abs(A[:, 0, 0] - L)[ok]
    print("new", new, "total", len(I), "left", left, "errors", int((err != "").sum()), "seconds", round(time.time() - t0))
    print("parity vs ledger n", ok.sum(), "max", d.max() if ok.any() else None)
    np.savez_compressed(HERE / ("rescore.npz" if left == 0 else "rescore_partial.npz"), ids=I, A=A, briefs=list(BRIEFS), terms=["J", *TERMS], gen=GEN)
