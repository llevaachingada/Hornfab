"""Agent B: reverse lineage and relationship typing (01 section 4.7, 02 section 5).

Edges are extracted from recorded evidence only:

====================  ==========================  =========================================
source                relationship                 rule
====================  ==========================  =========================================
snapshot ``dup_of``   ``same_physical_response``   a folded mirror; never an extra sample
snapshot              ``response_variant``         same ``physical_id``, different curves
snapshot rows         ``fidelity_pair``            same ``design_hash`` at screen and verify
``run.json``          ``search_descendant``        ``config_path`` under ``examples/explorer/``
                                                   with a valid Launchpad sidecar
``run.json``          ``warm_start_descendant``    recorded ``warm_start.from_runs``
snapshot              ``study_member``             recorded ``study_links`` (study id only)
manifests             ``controlled_arm``           reviewed experiment manifest (step 4)
S8 cards              ``hybrid_child``             two parents (step 4)
====================  ==========================  =========================================

A mirror, fidelity pair, response variant, search/warm-start descendant or study member is
never a causal pair (:func:`is_precedent_relationship`). Negative and failed observations keep
their outcome category (:func:`outcome_category`); they are never dropped.

With no companion index, :func:`history` reports only the Launchpad sidecar and the run's own
recorded ``warm_start`` block (two small reads); it never scans ``runs/`` to reconstruct
lineage.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from . import contracts as C

SCHEMA = C.SCHEMAS["history"]
INDEX_BUILD_COMMAND = ("python -m hornlab_search.design_intelligence build-index --gen {gen} "
                       "[--families A,B] [--workers 4]")

#: Relationships that may support a causal reading (02 section 5, grades P1-P4).
PRECEDENT_RELATIONSHIPS = ("controlled_arm", "quasi_controlled_pair", "observational_neighbor",
                           "cross_family_analogy")
#: Relationships that are history/context only and never a precedent for an intervention.
NON_CAUSAL_RELATIONSHIPS = ("same_physical_response", "response_variant", "fidelity_pair",
                            "search_descendant", "warm_start_descendant", "study_member",
                            "hybrid_child")
SAME_GEOMETRY_RELATIONSHIPS = ("same_physical_response", "response_variant", "fidelity_pair")

_FAILED_CATEGORY = {
    "invalid_geometry": "geometry_refusal",
    "invalid_envelope": "envelope_refusal",
    "mesh_too_large": "resource_refusal",
    "solve_failed": "transient",
    "metrics_failed": "metric_error",
}


def is_precedent_relationship(relationship: str) -> bool:
    """True only for the four relationship types that can carry a P1-P4 grade."""
    return relationship in PRECEDENT_RELATIONSHIPS


def representative_keys(snap) -> list[str]:
    """One key per physical response group: the representative (``dup_of`` unset)."""
    return [o["key"] for o in snap.obs if not o.get("dup_of")]


def outcome_category(row: dict) -> str:
    """Frozen ``search/outcomes.py`` category of a stored row, from its recorded error.

    Complete rows are ``complete_score`` (the snapshot row cannot distinguish the scorer's
    ``measured_gate`` variant; both are complete for pair eligibility). A deterministic
    refusal or infrastructure failure keeps its own category. Nothing is re-labelled by J.
    """
    err = str((row or {}).get("error") or "")
    if not err:
        if (row or {}).get("exclusion") and (row or {}).get("exclusion") != "tier_collision_not_replayed":
            return "unknown_error"
        return "complete_score"
    kind = err.split(":", 1)[0].strip()
    return _FAILED_CATEGORY.get(kind, "unknown_error")


# --------------------------------------------------------------------------- small readers

def _read_json(path: Path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _rel(root: Path, path) -> str:
    try:
        return Path(path).resolve().relative_to(Path(root).resolve()).as_posix()
    except (ValueError, OSError):
        return Path(path).as_posix()


def _run_json(root: Path, run: str) -> tuple[Path | None, dict | None]:
    base = Path(run)
    base = base if base.is_absolute() else Path(root) / base
    for p in (base / "run.json", base.parent / "run.json"):
        if p.is_file():
            return p, _read_json(p)
    return None, None


def _config_yaml(root: Path, run: str) -> Path | None:
    base = Path(run)
    base = base if base.is_absolute() else Path(root) / base
    for p in (base / "config.yaml", base.parent / "config.yaml"):
        if p.is_file():
            return p
    return None


_ident_cache: dict[str, dict] = {}


def run_brief_identity(root: Path, run: str) -> dict:
    """Recorded brief/objective/family identity of a run (the warm-start compat basis)."""
    key = _rel(root, Path(run).resolve()) if Path(run).is_absolute() else str(run).replace("\\", "/")
    if key in _ident_cache:
        return _ident_cache[key]
    out = {"brief": None, "brief_basis": "not_recorded", "objective_version": None, "family": None}
    p, rj = _run_json(root, run)
    if rj:
        if isinstance(rj.get("objective_version"), int):
            out["objective_version"] = rj["objective_version"]
        if isinstance(rj.get("family"), str):
            out["family"] = rj["family"]
    cfgp = _config_yaml(root, run)
    if cfgp is not None:
        try:
            import yaml
            raw = yaml.safe_load(cfgp.read_text(encoding="utf-8-sig")) or {}
        except Exception:  # noqa: BLE001 - identity is unknown, never guessed
            raw = None
        if isinstance(raw, dict):
            # reuse the recorded convention of search/warmstart.py (_brief_key)
            from ..search.warmstart import _brief_key
            kind, value = _brief_key(raw)
            if kind and value:
                out["brief"] = [kind, value]
                out["brief_basis"] = f"search/warmstart._brief_key ({kind})"
            if out["objective_version"] is None:
                obj = raw.get("objective") if isinstance(raw.get("objective"), dict) else {}
                if isinstance(obj.get("version"), int):
                    out["objective_version"] = obj["version"]
            if out["family"] is None and isinstance(raw.get("family"), str):
                out["family"] = raw["family"]
    _ident_cache[key] = out
    return out


def _same(a, b) -> bool | str:
    if a in (None, "", []) or b in (None, "", []):
        return "unknown"
    return bool(a == b)


def _row_compat(a: dict, b: dict) -> dict:
    fa, fb = (a.get("features") or {}), (b.get("features") or {})
    return {
        "family": _same(a.get("family"), b.get("family")),
        "conv_key": _same(fa.get("conv_key"), fb.get("conv_key")),
        "grid": _same(a.get("grid"), b.get("grid")),
        "tier": _same(a.get("tier"), b.get("tier")),
        "brief_sha": "unknown",          # the snapshot row carries no brief sha
        "mesh_policy": "unknown",
        "solver_sha": _same(a.get("solver_sha"), b.get("solver_sha")),
    }


def _edge(src, dst, relationship, evidence, compat, *, src_kind="key", dst_kind="key", **extra) -> dict:
    return {"src": src, "src_kind": src_kind, "dst": dst, "dst_kind": dst_kind,
            "relationship": relationship, "evidence": evidence, "compat": compat, **extra}


# --------------------------------------------------------------------------- edges

def _run_stats(snap) -> dict[str, dict]:
    stats: dict[str, dict] = {}
    for o in snap.obs:
        run = o.get("run")
        if not run:
            continue
        s = stats.setdefault(run, {"n_observations": 0, "n_measured": 0, "best": None})
        s["n_observations"] += 1
        if o.get("exclusion") is None and not o.get("dup_of"):
            s["n_measured"] += 1
            j = o.get("native_j")
            if j is not None and (s["best"] is None or (j, o["key"]) < s["best"]):
                s["best"] = (float(j), o["key"])
    return stats


def edges(snap, root, *, manifests=None, hybrid_cards=None) -> list[dict]:
    """All recorded lineage edges (sorted, deterministic). Reads ``run.json`` only where needed.

    ``manifests`` / ``hybrid_cards`` are accepted for step 4's reviewed-manifest and S8-card
    adapters; this DI3 implementation records the snapshot and ``run.json`` sources.
    """
    root = Path(root)
    rows = snap.obs
    by_key = snap.by_key
    snap_path = _rel(root, getattr(snap, "path", "")) if getattr(snap, "path", None) else ""
    out: list[dict] = []

    # mirrors: one edge per dup_of link
    for o in rows:
        rep = o.get("dup_of")
        if not rep:
            continue
        rep_row = rows[by_key[rep]] if rep in by_key else None
        out.append(_edge(o["key"], rep, "same_physical_response",
                         {"source": "snapshot", "path": snap_path, "field": "dup_of"},
                         _row_compat(o, rep_row) if rep_row else {"family": "unknown"},
                         representative=rep))
    # response variants: same physical id, different stored curves (unordered pair)
    seen_variant = set()
    for o in rows:
        if not o.get("physical_id_conflict"):
            continue
        for other in o.get("response_variants") or []:
            pair = tuple(sorted((o["key"], other)))
            if pair in seen_variant or pair[0] not in by_key or pair[1] not in by_key:
                continue
            seen_variant.add(pair)
            a, b = rows[by_key[pair[0]]], rows[by_key[pair[1]]]
            out.append(_edge(pair[0], pair[1], "response_variant",
                             {"source": "snapshot", "path": snap_path, "field": "response_variants"},
                             _row_compat(a, b),
                             solver_sha={"src": a.get("solver_sha"), "dst": b.get("solver_sha")}))
    # fidelity pairs: same design hash at screen and verify
    by_hash: dict[str, dict[str, list[str]]] = {}
    for o in rows:
        if o.get("exclusion") is not None or o.get("dup_of"):
            continue
        h = o.get("design_hash")
        if not h:
            continue
        by_hash.setdefault(h, {}).setdefault(str(o.get("tier")), []).append(o["key"])
    for h in sorted(by_hash):
        screens = sorted(by_hash[h].get("screen") or [])
        verifies = sorted(by_hash[h].get("verify") or [])
        for s in screens:
            for v in verifies:
                a, b = rows[by_key[s]], rows[by_key[v]]
                out.append(_edge(s, v, "fidelity_pair",
                                 {"source": "snapshot", "path": snap_path,
                                  "field": "design_hash+tier"},
                                 _row_compat(a, b), design_hash=h))
    # study members: study id only
    for o in rows:
        for link in o.get("study_links") or []:
            sid = (link or {}).get("study_id")
            if not sid:
                continue
            out.append(_edge(o["key"], sid, "study_member",
                             {"source": "snapshot", "path": snap_path, "field": "study_links"},
                             {"family": "n/a", "conv_key": "n/a", "grid": "n/a", "tier": "n/a",
                              "brief_sha": "n/a", "mesh_policy": "n/a", "solver_sha": "n/a"},
                             dst_kind="study", experiment_id=(link or {}).get("attempt_id"),
                             outcome=(link or {}).get("outcome")))
    # run-level edges (search descendants, warm starts): one read per distinct run
    stats = _run_stats(snap)
    runs = sorted({o["run"] for o in rows if o.get("run")})
    rows_by_run = {}
    for row in rows:
        if row.get("run"):
            rows_by_run.setdefault(row["run"], []).append(row)
    for run in runs:
        rj_path, rj = _run_json(root, run)
        st = stats.get(run, {"n_observations": 0, "n_measured": 0, "best": None})
        if isinstance(rj, dict):
            cp = rj.get("config_path")
            if isinstance(cp, str) and cp.strip():
                cfg = Path(cp) if Path(cp).is_absolute() else root / cp
                cfg = cfg.resolve()
                out_dir = (root / "examples/explorer").resolve()
                side = cfg.with_name(cfg.stem + ".explorer.json")
                if out_dir in cfg.parents and side.is_file():
                    meta = _read_json(side)
                    if isinstance(meta, dict) and meta.get("schema") == "horn_explorer_launchpad_v2":
                        from ..explorer.experiment_setup import bind_observed_arm
                        for row in rows_by_run.get(run, []):
                            binding=bind_observed_arm(root,snap,row,cfg,meta,rj)
                            if binding["status"]!="bound_unreviewed":
                                continue
                            parent=rows[by_key[binding["parent_key"]]]
                            out.append(_edge(row["key"], parent["key"], "controlled_arm",
                                {"source":"launchpad_v2","path":binding["manifest"],"field":"arm_records"},
                                {"family":"unknown","conv_key":"unknown","grid":"unknown","tier":"unknown",
                                 "brief_sha":"unknown","mesh_policy":"unknown","solver_sha":"unknown"},
                                experiment_id=binding["plan_digest"],role=binding["arm_role"],
                                arm_index=binding["arm_index"],manifest=binding["manifest"],
                                review="unreviewed",link_basis="planned_parent_not_matched_control",
                                provenance_only=True))
                    if isinstance(meta, dict) and meta.get("schema") == "horn_explorer_launchpad_v1" \
                            and meta.get("parent_key"):
                        try:
                            changed = (not cfg.is_file()) or meta.get("yaml_sha256") != hashlib.sha256(
                                cfg.read_bytes()).hexdigest()
                        except OSError:
                            changed = True
                        out.append(_edge(
                            run, meta["parent_key"], "search_descendant",
                            {"source": "run.json", "path": _rel(root, rj_path or Path(run) / "run.json"),
                             "field": "config_path"},
                            {"family": "unknown", "conv_key": "unknown", "grid": "unknown",
                             "tier": "unknown", "brief_sha": "unknown", "mesh_policy": "unknown",
                             "solver_sha": "unknown"},
                            src_kind="run", setup=_rel(root, cfg), setup_changed=bool(changed),
                            sidecar=_rel(root, side), parent_in_snapshot=meta["parent_key"] in by_key,
                            design_hash=meta.get("design_hash"),
                            n_observations=st["n_observations"],
                            best_key=st["best"][1] if st["best"] else None))
            ws = rj.get("warm_start")
            if isinstance(ws, dict) and ws.get("from_runs"):
                child = run_brief_identity(root, run)
                sources = ws.get("sources") if isinstance(ws.get("sources"), list) else []
                mean_hash = ws.get("mean_design_hash")
                for i, src_run in enumerate(ws["from_runs"]):
                    if not isinstance(src_run, str) or not src_run:
                        continue
                    src_ident = run_brief_identity(root, src_run)
                    src_meta = sources[i] if i < len(sources) and isinstance(sources[i], dict) else {}
                    compat = {
                        "family": _same(child.get("family"), src_ident.get("family")),
                        "brief": _same(child.get("brief"), src_ident.get("brief")),
                        "objective_version": _same(child.get("objective_version"),
                                                   src_ident.get("objective_version")),
                        "conv_key": "unknown", "grid": "unknown", "tier": "unknown",
                        "brief_sha": "unknown", "mesh_policy": "unknown", "solver_sha": "unknown",
                    }
                    out.append(_edge(
                        run, str(src_run).replace("\\", "/"), "warm_start_descendant",
                        {"source": "run.json",
                         "path": _rel(root, rj_path or Path(run) / "run.json"),
                         "field": "warm_start.from_runs"},
                        compat, src_kind="run", dst_kind="run",
                        source_design_hashes=[mean_hash] if mean_hash else [],
                        mean_design_hash=mean_hash, mean_objective=ws.get("mean_objective"),
                        source_recorded=src_meta or None,
                        n_observations=st["n_observations"],
                        best_key=st["best"][1] if st["best"] else None))
    # step 4 adapters (reviewed experiment manifests / S8 cards)
    for man in manifests or []:
        out.extend(_manifest_edges(man))
    for card in hybrid_cards or []:
        out.extend(_hybrid_card_edges(card))
    out.sort(key=lambda e: (e["relationship"], e["src"], e["dst"]))
    return out


def _manifest_edges(manifest: dict) -> list[dict]:
    """Recorded arm -> control edges from a reviewed manifest with explicit control identity."""
    if not isinstance(manifest, dict) or not manifest.get("control"):
        return []
    control = manifest["control"]
    out = []
    for arm in manifest.get("arms") or []:
        if not isinstance(arm, dict) or not arm.get("key") and not arm.get("design_hash"):
            continue
        out.append(_edge(arm.get("key") or arm.get("design_hash"), control.get("key") or control.get("design_hash"),
                         "controlled_arm",
                         {"source": "experiment_manifest", "path": manifest.get("path"),
                          "field": "arms"},
                         {"family": bool(manifest.get("family") == control.get("family")),
                          "conv_key": _same(manifest.get("conv_key"), control.get("conv_key")),
                          "grid": _same(manifest.get("grid"), control.get("grid")),
                          "tier": _same(manifest.get("tier"), control.get("tier")),
                          "brief_sha": _same(manifest.get("brief_sha"), control.get("brief_sha")),
                          "mesh_policy": _same(manifest.get("mesh_policy"), control.get("mesh_policy")),
                          "solver_sha": _same(manifest.get("solver_sha"), control.get("solver_sha"))},
                         experiment_id=manifest.get("experiment_id"), role=arm.get("role"),
                         manifest=manifest.get("path")))
    return out


def _hybrid_card_edges(card: dict) -> list[dict]:
    if not isinstance(card, dict):
        return []
    parents = [p for p in (card.get("parents") or []) if isinstance(p, str)]
    if len(parents) != 2:
        return []
    return [_edge(card.get("child") or card.get("design_hash") or "unknown", p, "hybrid_child",
                  {"source": "s8_card", "path": card.get("path"), "field": "parents"},
                  {"family": "unknown", "conv_key": "unknown", "grid": "unknown",
                   "tier": "unknown", "brief_sha": "unknown", "mesh_policy": "unknown",
                   "solver_sha": "unknown"}, parent=p) for p in parents]


def summarize(edge_list: list[dict]) -> dict:
    counts: dict[str, int] = {}
    for e in edge_list:
        counts[e["relationship"]] = counts.get(e["relationship"], 0) + 1
    return {"n_edges": len(edge_list), "by_relationship": dict(sorted(counts.items()))}


# --------------------------------------------------------------------------- history

def _warm_sources_from_run(root: Path, run: str | None) -> list[dict]:
    if not run:
        return []
    _p, rj = _run_json(root, run)
    ws = (rj or {}).get("warm_start") if isinstance(rj, dict) else None
    if not isinstance(ws, dict):
        return []
    out = []
    for src in ws.get("from_runs") or []:
        if isinstance(src, str) and src:
            out.append({"run": src.replace("\\", "/"),
                        "source_design_hashes": [ws["mean_design_hash"]] if ws.get("mean_design_hash") else [],
                        "mean_objective": ws.get("mean_objective")})
    return out


def history(snap, root, obs_ref: dict, index) -> dict:
    """The ``di-history-v1`` DTO: came_from, descendants, same_geometry, experiments."""
    key = str((obs_ref or {}).get("key") or "")
    i = snap.by_key.get(key)
    if i is None:
        raise C.DIError("unknown_key", f"no observation {key!r} in generation {snap.generation}")
    row = snap.obs[i]
    root = Path(root)
    index_edges = getattr(index, "edges", None) if index is not None else None
    if index_edges is None:
        index_state = {"status": "missing",
                       "build_command": INDEX_BUILD_COMMAND.format(gen=snap.generation)}
        index_edges = []
    else:
        index_state = {"status": "ok", "generation": getattr(index, "generation", snap.generation)}
        manifest = getattr(index, "manifest", None) or {}
        if manifest.get("generation") and manifest.get("generation") != snap.generation:
            index_state = {"status": "stale", "generation": manifest.get("generation"),
                           "build_command": INDEX_BUILD_COMMAND.format(gen=snap.generation)}
            index_edges = []
        elif manifest.get("manifest_digest"):
            index_state["manifest_digest"] = manifest["manifest_digest"]
    from ..explorer import launchpad as L
    try:
        launchpad_lineage = L.lineage(root, snap, key)
    except Exception as exc:  # noqa: BLE001 - a read-only lineage lookup never breaks history
        launchpad_lineage = {"status": "unavailable", "reason": f"{type(exc).__name__}: {str(exc)[:200]}"}
    if launchpad_lineage is not None:
        launchpad_lineage = {**launchpad_lineage, "source": "explorer.launchpad.lineage"}

    warm_sources = ([] if index_edges else _warm_sources_from_run(root, row.get("run")))
    if index_edges:
        for e in index_edges:
            if e["relationship"] == "warm_start_descendant" and e["dst"] == row.get("run"):
                warm_sources.append({"run": e["src"],
                                     "source_design_hashes": list(e.get("source_design_hashes") or []),
                                     "mean_objective": e.get("mean_objective")})
    came_from = {"launchpad": launchpad_lineage, "warm_start_sources": warm_sources}

    descendants, same_geometry, experiments = [], [], []
    run = row.get("run")
    for e in index_edges:
        if e["relationship"] == "search_descendant" and e["dst"] == key:
            descendants.append({"relationship": "search_descendant", "run": e["src"],
                                "n_observations": e.get("n_observations"),
                                "best_key": e.get("best_key"),
                                "setup": e.get("setup"),
                                "setup_changed": bool(e.get("setup_changed"))})
        elif e["relationship"] == "warm_start_descendant":
            mean = e.get("mean_design_hash")
            if run and (e["dst"] == run) and mean and mean == row.get("design_hash"):
                descendants.append({"relationship": "warm_start_descendant", "run": e["src"],
                                    "n_observations": e.get("n_observations"),
                                    "best_key": e.get("best_key"), "setup": None,
                                    "setup_changed": False})
        if e["relationship"] in SAME_GEOMETRY_RELATIONSHIPS:
            if e["src"] == key and e["dst"] in snap.by_key:
                other = snap.obs[snap.by_key[e["dst"]]]
                same_geometry.append({"relationship": e["relationship"], "key": other["key"],
                                      "tier": other.get("tier"),
                                      "solver_sha": other.get("solver_sha")})
            elif e["dst"] == key and e["src"] in snap.by_key:
                other = snap.obs[snap.by_key[e["src"]]]
                same_geometry.append({"relationship": e["relationship"], "key": other["key"],
                                      "tier": other.get("tier"),
                                      "solver_sha": other.get("solver_sha")})
        if e["relationship"] == "controlled_arm" and key in (e["src"], e["dst"]):
            item={"manifest":e.get("manifest"),"role":e.get("role"),"experiment_id":e.get("experiment_id")}
            if e.get("provenance_only"):
                item.update(review="unreviewed",provenance_only=True,other_key=e["dst"] if e["src"]==key else e["src"],
                            note="Bound setup and seed only; not a matched-control comparison.")
            experiments.append(item)
    # deterministic, no duplicate same-geometry rows
    seen = set()
    uniq = []
    for item in same_geometry:
        sig = (item["relationship"], item["key"])
        if sig not in seen:
            seen.add(sig)
            uniq.append(item)
    payload = {"schema": SCHEMA, "key": key, "index": index_state, "came_from": came_from,
               "descendants": descendants, "same_geometry": uniq, "experiments": experiments}
    return C.make_history(payload)


__all__ = ["SCHEMA", "INDEX_BUILD_COMMAND", "PRECEDENT_RELATIONSHIPS",
           "NON_CAUSAL_RELATIONSHIPS", "SAME_GEOMETRY_RELATIONSHIPS",
           "is_precedent_relationship", "representative_keys", "outcome_category",
           "run_brief_identity", "edges", "summarize", "history"]
