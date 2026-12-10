"""Full-library scoring under the owner's home two-way goal (owner go-ahead 2026-12-08 via the parent). CPU only, resumable.

N = proposed_home_two_way_steady.yaml (recommended). S = parent pm5 brief with only the coordinator's starting values
(constancy 2 / 0.0625, cov_v_weight 1). J is acoustic; the size cost is added in 13_full_results.py."""
import argparse, hashlib, importlib, shutil, sys, time
from common import *
R3 = importlib.import_module("03_rescore")
N = HERE / "proposed_home_two_way_steady.yaml"; S = HERE / "comparison_starting_values.yaml"
TERMS = ("cov_profile", "constancy", "rip", "flat", "flat_cv", "load", "dislope", "di_roughness", "cd_lw", "cd_di_std", "cd_nacc", "offaxis_smooth", "lfp20_hz", "penalty")
_B = None


def make_s():
    p = ROOT / "examples/briefs/home_xo900_2026-11-20/room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml"
    b = yaml.safe_load(p.read_text(encoding="utf-8")); b["name"] = "COMPARISON_pm5_starting_values"; b["objective"]["cov_v_weight"] = 1.0
    b["objective"]["constancy"] = {"mode": "strict", "weight": 2.0, "tolerance": 0.0625}; S.write_text(yaml.safe_dump(b, sort_keys=False), encoding="utf-8")


def init():
    global _B
    import psutil; psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)
    R3.init()
    from hornlab_search.objective import replay as R
    _B = [R.load_brief_context(N), R.load_brief_context(S)]


def work(paths):
    from hornlab_search.solve.cache import load_response
    from hornlab_search.search.evaluate import metrics_from_response
    from hornlab_search.objective.scalar_v11 import objective_v11
    out = []
    for p in paths:
        a = np.full((2, 1 + len(TERMS)), np.nan); e = ""
        try:
            r = load_response(ROOT / p)
            for k, b in enumerate(_B):
                j, t = objective_v11(metrics_from_response(r, b.target), r, True, b.target, b.weights, b.objective_params); a[k] = [j, *[float(t.get(x, np.nan)) for x in TERMS]]
        except Exception as x: e = f"{type(x).__name__}: {x}"[:120]      # noqa: BLE001
        out.append((a, e))
    return out


def guard():
    import psutil
    ram, disk = psutil.virtual_memory().available / 2**30, shutil.disk_usage(ROOT).free / 2**30
    return f"free RAM {ram:.1f} GB, disk {disk:.0f} GB" if ram < 4 or disk < 20 else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int, required=True); ap.add_argument("--processes", type=int, default=3, choices=(1, 2, 3)); a = ap.parse_args()
    if not S.is_file(): make_s()
    if guard(): sys.exit("not started: " + guard())
    s = snap(); c = descriptors(s); t0 = time.time(); ids = [i for i, o in enumerate(s.obs) if not o.get("dup_of") and not o.get("exclusion") and o.get("has_response") and np.isfinite(c["h_mean"][i])]
    tag = hashlib.sha256(N.read_bytes() + S.read_bytes() + GEN.encode()).hexdigest()[:10]; parts = HERE / f"parts_{tag}"
    new, left = R3.run_parts(ids, [s.obs[i]["key"] + "/response.npz" for i in ids], parts, processes=a.processes, limit=a.limit, save_every=200, fn=work, initializer=init, guard=guard)
    Z = [np.load(p) for p in sorted(parts.glob("part-*.npz"))]; err = np.concatenate([z["err"] for z in Z])
    np.savez_compressed(HERE / "home_scores.npz", ids=np.concatenate([z["ids"] for z in Z]), A=np.concatenate([z["A"] for z in Z]).astype(np.float32), terms=["J", *TERMS], gen=GEN)
    print("DONE new", new, "left", left, "errors", int((err != "").sum()), "seconds", round(time.time() - t0))
