"""What one horn's own run says about it (read-only, no index needed).

The horn page answers four questions the Explorer index does not hold: which place this design has by its own run's
score, which terms cost it points, where the brief allows its angle to sit, and where its shape numbers lie inside
the search limits. All of it comes from the run folder, so a design solved a minute ago is answered too.

Scores stay with their run: ``rank`` is a place among that run's solved designs and nothing is compared across runs.
"""
from __future__ import annotations

from pathlib import Path

from ..explorer.query import home_hold
from . import data as D
from .data_breakdown import score_breakdown


def _solved(rows: list[dict]) -> list[dict]:
    """One row per solved design (its best score), best first. A failed or unscored row is no design."""
    best: dict[str, tuple[int, dict]] = {}
    for n, row in enumerate(rows):
        h, j = row.get("design_hash"), row.get("objective")
        if row.get("ok") and h and j is not None and (h not in best or j < best[h][1]["objective"]):
            best[h] = (n, row)
    return [row for _, row in sorted(best.values(), key=lambda x: (x[1]["objective"], x[0]))]


def horn_in_run(run_dir: Path, run_id: str, h: str, *, tier: str = "screen") -> dict:
    """One design of a run: identity, place, held angles, size, score terms, limits. 404 when the run has no such design."""
    if tier not in ("screen", "verify"):
        raise ValueError(f"unknown tier {tier!r}; must be 'screen' or 'verify'")
    if not D.HASH.match(h):
        raise ValueError(f"not a design hash: {h!r}")
    base = run_dir / "verify" if tier == "verify" else run_dir
    m = D._read_json(base / "designs" / h / "metrics.json")
    if not isinstance(m, dict):
        raise FileNotFoundError(f"run {run_id} has no solved design {h}")
    rows = D.read_ndjson(base / "search.ndjson")
    ranked = _solved(rows)
    place = next((i for i, r in enumerate(ranked) if r["design_hash"] == h), None)
    row = ranked[place] if place is not None else {}
    cfg, version, summ = D._config(run_dir), D.run_objective_version(run_dir), D.run_summary(run_dir, run_id)
    top = ranked[0] if ranked else {}
    terms, j, regenerated = row.get("terms"), row.get("objective"), None
    prod = D.production_score(run_dir)                        # reference runs: the regenerated record is the one shown
    if tier == "screen" and h == summ.get("best_hash") and prod and prod.get("J") is not None:
        regenerated, terms, j = {"stored_j": j}, prod.get("terms"), prod["J"]
    target, objective, weights = D._scoring_inputs(cfg)
    knobs = D._knob_values(row) if row else {}
    limits = [{**p, "value": knobs.get(p["key"])} for p in D.sensitivity(rows, cfg.get("bounds") or {})]
    varied, dims = {p["key"] for p in limits}, D.horn_dims(row)
    return D.clean({
        "run": {k: summ.get(k) for k in ("id", "name", "brief", "generator", "family", "mode", "algorithm", "objective_version",
                                         "fitness", "best_hash", "n_ok", "active", "verify_of_run_id", "study_id")},
        "hash": h, "tier": tier, "family": row.get("family") or summ.get("family"),
        "j": j, "rank": None if place is None else place + 1, "of": len(ranked),
        "best": {"hash": top.get("design_hash"), "j": top.get("objective")} if top else None, "regenerated": regenerated,
        "hold": home_hold(m.get("freqs_hz"), m.get("bw_h_deg"), m.get("bw_v_deg")),
        "dims": [dims["mouth_w_mm"], dims["mouth_h_mm"], dims["depth_mm"]] if dims else None,
        "curve": {k: m.get(k) for k in ("freqs_hz", "bw_h_deg", "bw_v_deg")},
        "target": target, "objective": objective,
        "scoring_view": D._run_scoring_view(base, target, objective, weights, h, version),
        # "seed" is this run's best design and "best" is this horn, so a page can show the two side by side.
        "breakdown": score_breakdown(cfg, version, top.get("terms"), terms) if isinstance(terms, dict) else None,
        "limits": limits, "fixed": {k: v for k, v in knobs.items() if k not in varied},
        "solve": {k: row.get(k) for k in ("n", "created_utc", "backend", "n_dof", "quadrants")},
    })


def follow_ups(root: Path, runs: Path, h: str) -> list[dict]:
    """Setups saved from this horn's page (``examples/explorer/*.explorer.json``), each with the searches that ran it.

    A run is matched by the setup's own name, which the save step never reuses. A setup nobody launched has no runs.
    """
    if not D.HASH.match(h):
        raise ValueError(f"not a design hash: {h!r}")
    out, by_name = [], None
    for side in sorted((Path(root) / "examples" / "explorer").glob("*.explorer.json")):
        meta = D._read_json(side)
        if not isinstance(meta, dict) or (meta.get("parent_design_hash") or meta.get("design_hash")) != h:
            continue
        if by_name is None:
            by_name = {}
            for s in D.list_runs(runs):
                by_name.setdefault(s.get("name"), []).append(s)
        name = side.name[:-len(".explorer.json")]
        out.append({"setup": name, "created_utc": meta.get("created_utc"), "arm": meta.get("arm_role"),
                    "goal": (meta.get("settings") or {}).get("goal"),
                    "runs": [{k: s.get(k) for k in ("id", "name", "brief", "objective_version", "fitness", "best_j", "best_hash",
                                                    "hold", "dims", "n_ok", "active")} for s in by_name.get(name, [])]})
    return out
