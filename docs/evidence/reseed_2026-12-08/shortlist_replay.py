from pathlib import Path
import sys, json, hashlib
from collections import Counter
import yaml, numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hornlab_search.explorer.query import load_snapshot, run_query, _one_per_kind
from hornlab_search.objective.replay import load_brief_context, replay_run_dir
from hornlab_search.config import load_config
from tools.analysis.v11_evidence_ledger import phys_key, resolved_view
from hornlab_search.solve.cache import load_response

out = Path(__file__).parent
s = load_snapshot(ROOT)
holder = {}


def take(q, r, sv):
    holder.update(r=r.tolist(), sv=sv)


q = run_query(s, {"w_max": ["600"], "sort": ["home_fit_deg"], "page_size": ["1"]}, _rank_consumer=take)
cache = {}
groups = {}
wanted = {
    "48a606bb82e8",
    "770578deb98f",
    "ade407ab4ebf",
    "29362ea758c4",
    "d5667867185e",
    "ce14b43d58c8",
    "9df2eed7d038",
    "521ba24f0c73",
}
explicit = {}
for i in holder["r"]:
    o = s.obs[i]
    p = Path(o["key"])
    run = ROOT / p.parent.parent
    cfg = run / "config.yaml"
    if str(cfg) not in cache:
        try:
            c = yaml.load(cfg.read_text(encoding="utf-8"), Loader=yaml.CSafeLoader)
            g = c.get("generator") or {}
            gen = (g.get("rows") or {}).get("type") if isinstance(g.get("rows"), dict) else None
            cache[str(cfg)] = (gen or g.get("name") or c.get("family") or "unknown", c)
        except Exception as e:
            cache[str(cfg)] = ("unresolved", {})
    gen, c = cache[str(cfg)]
    groups.setdefault(gen, []).append(i)
    if o["design_hash"] in wanted and o["design_hash"] not in explicit:
        explicit[o["design_hash"]] = i
selected = []
for gen, idx in groups.items():
    # Apply the Explorer fold separately within each actual generator, preventing FREEFORM cross-generator suppression.
    folded = []
    for i in idx:
        trial = _one_per_kind(s, np.asarray(folded + [i], dtype=int)).tolist()
        if len(trial) > len(folded):
            folded = trial
        if len(folded) == 2:
            break
    selected += [(gen, int(i), "generator_top") for i in folded]
for h, i in explicit.items():
    p = Path(s.obs[i]["key"])
    cfg = ROOT / p.parent.parent / "config.yaml"
    selected.append((cache[str(cfg)][0], i, "requested_seed"))
seen = set()
rows = []
brief_path = ROOT / "examples/briefs/home_two_way_2026-12-08/home_two_way_80x50_xo900_w500_steady.yaml"
brief = load_brief_context(brief_path)
for gen, i, why in selected:
    o = s.obs[i]
    key = o["key"]
    if key in seen:
        continue
    seen.add(key)
    p = Path(key)
    run = ROOT / p.parent.parent
    dd = ROOT / p
    cfg = run / "config.yaml"
    c = cache[str(cfg)][1]
    row = {
        "generator": gen,
        "selection": why,
        "key": key,
        "explorer_rank_unfolded": holder["r"].index(i),
        "fit_deg": float(holder["sv"][i]),
        "dims_mm": o.get("dims_mm"),
        "H_deg": float(s.home["h_level"][i]),
        "H_wobble_deg": float(s._cols["h_wobble_deg"][i]),
        "V_deg": float(s.home["v_level"][i]),
        "V_wobble_deg": float(s._cols["v_wobble_deg"][i]),
        "V_900_deg": float(s.home["v_900"][i]),
        "native_brief": (c.get("brief") or {}).get("name"),
    }
    try:
        pk = phys_key(resolved_view(load_config(cfg)))
        row["physical_setup"] = pk
        drv = yaml.safe_load(brief_path.read_text())["driver"]
        pair = (pk["driver_exit_radius_mm"], pk["driver_exit_angle_deg"])
        expected = (drv.get("exit_radius_mm"), drv.get("exit_angle_deg"))
        active_brief = brief
        if pair != expected:
            sibling = brief_path.with_name("home_two_way_80x50_xo900_w500_steady_2in.yaml")
            sd = yaml.safe_load(sibling.read_text())["driver"] if sibling.exists() else {}
            if pair == (sd.get("exit_radius_mm"), sd.get("exit_angle_deg")):
                active_brief = load_brief_context(sibling)
                row["replay_brief"] = str(sibling.relative_to(ROOT))
            else:
                active_brief = None
                row.update(replay_status="incompatible_driver", reason=f"{pair} vs {expected}")
        if active_brief is not None:
            r = replay_run_dir(
                run, o["design_hash"], brief=active_brief, artifact_dir=dd, regenerate_metrics=True
            ).to_dict()
            row.update(
                replay_status=r["status"],
                replay_complete=r["complete"],
                replay_j=r["j"],
                replay_terms=r["terms"],
                reasons=r["reasons"],
                physical_id=r["physical_id"],
                score_id=r["score_id"],
            )
        rp = dd / "response.npz"
        if rp.exists():
            row["response_sha256"] = hashlib.sha256(rp.read_bytes()).hexdigest()
            resp = load_response(rp)
            f = np.asarray(resp.freqs_hz)
            z = np.asarray(resp.z_throat)
            mask = (f >= 800) & (f <= 1100)
            row["loading_samples_800_1100"] = (
                [
                    {"hz": float(a), "resistance": float(b.real)}
                    for a, b in zip(f[mask], z[mask])
                    if np.isfinite(b.real)
                ]
                if z.shape == f.shape
                else []
            )
    except Exception as e:
        row.update(replay_status="error", reason=f"{type(e).__name__}: {e}")
    rows.append(row)
    print(gen, key, row.get("replay_status"), flush=True)
meta = {
    "generation": s.generation,
    "content_identity": s.meta.get("content_identity"),
    "query": q["query"],
    "counts_before_per_generator_fold": q["counts"],
    "method": "Explorer home_fit_deg and width <=600; one_per=kind fold independently within each actual config generator; first two per generator plus requested hashes; explicit response regeneration; source setups retained; J uses historical stored size feasibility, not new-brief box; do not compare J across differing physical setups or grids",
    "brief": str(brief_path.relative_to(ROOT)),
    "brief_sha256": hashlib.sha256(brief_path.read_bytes()).hexdigest(),
    "generator_counts": {k: len(v) for k, v in groups.items()},
    "requested_not_ranked": sorted(wanted - set(explicit)),
    "status_counts": dict(Counter(r.get("replay_status") for r in rows)),
}
(out / "shortlist_replay.json").write_text(
    json.dumps({"meta": meta, "rows": rows}, indent=2, default=str, allow_nan=False), encoding="utf-8"
)
