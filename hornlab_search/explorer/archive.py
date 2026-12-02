"""Optimizer-independent archive adapter: every stored design occurrence under ``runs/``.

Coverage rule (handoff v4 Gate B): a horn that was physically evaluated belongs in the Explorer
whatever proposed it -- ``search/cma.py``, ``search/cma_me.py``, a Bayesian study package, a BO
pipeline run, a fixed-candidate verification or a manual sweep. The unit is the **design
occurrence**: one ``<tier>/designs/<design_hash>/`` directory, which every one of those writers
produces. Its own ``metrics.json`` is the acoustic evidence for that occurrence; nothing is pooled
across tiers, runs or studies.

Discovery method is the RECORDED writer/policy, never a name inferred from a field (KH-040):

* ``run.json.qd.algorithm``       -> ``cma_me`` / ``cma_mae`` (``search/cma_me.py``)
* study package tier (``study-<sha16>/`` folder or ``run.json.package_id``, i.e. a ``bo-study``
  run)                            -> ``bo_study:<policy>`` from the read-only registry spec, else
                                     the tier's ``run.json.algorithm``; per-attempt
                                     ``selection_reason`` is kept separately
* ``run.json.algorithm``          -> ``run_algorithm:<value>`` (BO pipeline / fixed candidate ...)
* ``mode == verify``              -> ``verification``
* ``run.json.cma_seed`` int       -> ``search_cma`` (``search/cma.py``; ``_strict`` when recorded)
* otherwise                       -> ``unknown``

Study registries (``studies.sqlite3``) are opened through a ``mode=ro`` SQLite URI. The study
service/store are NOT used: ``StudyStore.connect`` migrates and sets WAL, which is a write.
Model predictions and acquisition values recorded on study candidates are returned as separate
*proposal* records and never enter an observation row.

Everything here reads; the only writes are the caller's derived cache/snapshot under
``runs/explorer``. No solver, mesher, ``DatasetStore`` or job import.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sqlite3
from pathlib import Path

from ..dataset.identity_v2 import physical_solve_id
from ..design.size import full_bbox_extents_mm
from .size_backfill import SCOPE_FREESTANDING, SCOPE_MOUNTED, SCOPE_UNKNOWN, _recorded_symmetry

ARCHIVE_SCHEMA = "horn_explorer_archive_occurrence_v1"
#: Directories under runs/ that are derived products, never source occurrences.
_SKIP_TOP = {"explorer", "ledgers"}
_MAX_DEPTH = 5
#: BO proposal policies per bo/policy.py PROPOSAL_POLICIES; cma_seed/exploration are explicitly
#: non-BO there (KH-040), so they are labelled as recorded but not as Bayesian.
BO_POLICIES = frozenset({"scalar", "pareto", "turbo", "metric_composite_v1",
                         # early policy name, recorded by ``bo-study --policy bo`` in run.json.command
                         "bo"})
_SCALARS = ("n_multilobe_h", "n_multilobe_v", "f_load_hz", "di_slope_db_per_dec", "f_break_h_hz",
            "f_break_v_hz", "f11_hz", "n_nan_ripple", "di_mean_db")
_CURVES = ("freqs_hz", "bw_h_deg", "bw_v_deg", "di_db")


# ------------------------------------------------------------------ small helpers

def _fin(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _json(path: Path):
    try:
        return json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, ValueError):
        return None


def _stat(path: Path):
    try:
        st = path.stat()
    except OSError:
        return None
    return [st.st_size, st.st_mtime_ns]


def _rel(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def grid_id(freqs) -> str | None:
    if not freqs:
        return None
    return hashlib.sha256(json.dumps([round(float(f), 6) for f in freqs]).encode()).hexdigest()[:16]


# ------------------------------------------------------------------ tier discovery

def discover_tiers(root: Path, runs_dir: str = "runs") -> list[Path]:
    """Every directory under ``runs/`` holding ``run.json`` and a ``designs/`` folder."""
    base = Path(root) / runs_dir
    out: list[Path] = []

    def walk(d: Path, depth: int):
        try:
            entries = list(os.scandir(d))
        except OSError:
            return
        names = {e.name for e in entries}
        if "run.json" in names and "designs" in names:
            out.append(d)
        if depth >= _MAX_DEPTH:
            return
        for e in entries:
            if not e.is_dir(follow_symlinks=False) or e.name in ("designs", "results"):
                continue
            if depth == 0 and e.name in _SKIP_TOP:
                continue
            walk(Path(e.path), depth + 1)

    walk(base, 0)
    return sorted(out)


def _ndjson_index(tier: Path) -> dict[str, dict]:
    """{design_hash: row}; prefers the first ``ok`` row with a bbox (cache hits repeat rows)."""
    rows: dict[str, dict] = {}
    p = tier / "search.ndjson"
    try:
        text = p.read_bytes().decode("utf-8", errors="replace")
    except OSError:
        return rows
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except ValueError:
            continue
        h = r.get("design_hash")
        if not isinstance(h, str):
            continue
        cur = rows.get(h)
        if cur is None or (not (cur.get("ok") and cur.get("bbox_m")) and r.get("ok") and r.get("bbox_m")):
            rows[h] = r
    return rows


# ------------------------------------------------------------------ study registries (read-only)

def _ro_connect(db: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=5)


def read_registry(root: Path, db: Path) -> dict:
    """Read one ``studies.sqlite3`` read-only: study policies and every attempt, typed.

    Returns ``{"registry", "studies": {study_id: policy}, "attempts": [...], "error"}``.
    An unreadable registry is a typed error, never an exception for the whole build.
    """
    out = {"registry": _rel(root, db), "studies": {}, "attempts": [], "error": None}
    try:
        con = _ro_connect(db)
    except sqlite3.Error as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
        return out
    try:
        for sid, spec in con.execute(
                "SELECT r.study_id, r.spec_json FROM revisions r WHERE r.revision="
                "(SELECT max(revision) FROM revisions WHERE study_id=r.study_id)"):
            try:
                pol = (json.loads(spec).get("policy") or {})
            except (TypeError, ValueError, AttributeError):
                pol = {}
            out["studies"][sid] = str(pol.get("proposal_policy") or pol.get("mode") or "") or None
        for row in con.execute(
                "SELECT a.id, a.study_id, a.package_id, a.solve_id, a.kind, a.status, "
                "a.candidate_json, a.result_json, o.observation_seq, o.physical_id "
                "FROM attempts a LEFT JOIN observations o ON o.attempt_id=a.id "
                "ORDER BY a.rowid"):
            aid, sid, pkg, solve, kind, status, cj, rj, oseq, ophys = row
            try:
                cand = json.loads(cj) if cj else {}
            except ValueError:
                cand = {}
            try:
                res = json.loads(rj) if rj else {}
            except ValueError:
                res = {}
            cand = cand if isinstance(cand, dict) else {}
            res = res if isinstance(res, dict) else {}
            out["attempts"].append({
                "attempt_id": aid, "study_id": sid, "package_id": pkg, "solve_id": solve,
                "kind": kind, "status": status,
                "design_hash": cand.get("design_hash") or res.get("design_hash"),
                "selection_reason": cand.get("selection_reason"),
                "predicted": cand.get("predicted") if isinstance(cand.get("predicted"), dict) else None,
                "acquisition": cand.get("acquisition") if isinstance(cand.get("acquisition"), dict) else None,
                "outcome": res.get("outcome"),
                "physical_measurement": res.get("physical_measurement") is True,
                "observed_j": _fin(res.get("observed_j")),
                "physical_id": res.get("physical_id") or ophys,
                "observation_seq": oseq,
            })
    except sqlite3.Error as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    finally:
        con.close()
    return out


def discover_registries(root: Path, runs_dir: str = "runs") -> list[Path]:
    base = Path(root) / runs_dir
    return sorted(p for p in base.glob("**/studies.sqlite3")
                  if len(p.relative_to(base).parts) <= _MAX_DEPTH + 1)


# ------------------------------------------------------------------ provenance

def _tier_context(root: Path, tier: Path) -> dict:
    rj = _json(tier / "run.json") or {}
    parent = tier.parent if tier.name == "verify" and (tier.parent / "run.json").is_file() else None
    study_dir = tier.parent if tier.parent.name.startswith("study-") else None
    mode = rj.get("mode") if rj.get("mode") in ("screen", "verify") else (
        "verify" if tier.name == "verify" else "screen")
    qd = rj.get("qd") if isinstance(rj.get("qd"), dict) else None
    ctx = {
        "tier_root": _rel(root, tier), "tier": mode,
        "parent_run": _rel(root, parent) if parent else None,
        "study_dir": _rel(root, study_dir) if study_dir else None,
        # study package identity: the study-<sha16> folder, else the tier's recorded package_id
        # (older bo-study layout runs/<ts>-<policy>-<sha6>/ records it in run.json)
        "package_sha16": (study_dir.name[len("study-"):] if study_dir else
                          (str(rj["package_id"])[:16] if isinstance(rj.get("package_id"), str) else None)),
        "registry": None,
        "run_id": rj.get("run_id") or rj.get("id"), "config_name": rj.get("config_name") or rj.get("name"),
        "family": rj.get("family"), "objective_version": rj.get("objective_version"),
        "backend": rj.get("backend"), "run_status": rj.get("status"),
        "solver_sha": ((rj.get("lib_shas") or {}).get("hornlab_beat_bem")
                       if isinstance(rj.get("lib_shas"), dict) else None),
        "algorithm": rj.get("algorithm"), "study_id": rj.get("study_id"),
        "package_id": rj.get("package_id"), "verify_of": rj.get("verify_of"),
        "warm_start_from": (rj.get("warm_start") or {}).get("from_runs") if isinstance(rj.get("warm_start"), dict) else None,
        "qd_algorithm": (qd or {}).get("algorithm"), "qd_maes": bool((qd or {}).get("maes")),
        "cma_seed": rj.get("cma_seed") if isinstance(rj.get("cma_seed"), int) else None,
        "strict": isinstance(rj.get("strict"), dict),
        "brief": rj.get("brief") if isinstance(rj.get("brief"), str) else None,
    }
    return ctx


def classify_method(ctx: dict, registry_policy: str | None) -> tuple[str, str]:
    """(method label, the recorded evidence it came from). Unknown is a valid answer."""
    if ctx.get("qd_algorithm"):
        alg = str(ctx["qd_algorithm"])
        return (alg.replace("cma_me", "cma_mae") if ctx.get("qd_maes") and alg == "cma_me" else alg,
                "run.json.qd.algorithm" + (" + qd.maes" if ctx.get("qd_maes") else ""))
    if ctx.get("package_sha16"):
        pol = registry_policy or ctx.get("algorithm")
        src = "registry spec policy" if registry_policy else (
            "run.json.algorithm (registry missing)" if ctx.get("algorithm") else "no recorded policy")
        if pol is None:
            return "study:unknown", src
        return (f"bo_study:{pol}" if pol in BO_POLICIES else f"study:{pol}"), src
    if ctx.get("algorithm"):
        return f"run_algorithm:{ctx['algorithm']}", "run.json.algorithm"
    if ctx.get("tier") == "verify":
        return "verification", "run.json.mode=verify" + (" + verify_of" if ctx.get("verify_of") else "")
    if ctx.get("cma_seed") is not None:
        return ("search_cma_strict" if ctx.get("strict") else "search_cma"), "run.json.cma_seed (search/cma.py)"
    return "unknown", "no recorded optimizer field"


# ------------------------------------------------------------------ one design occurrence

def _scope(mesh_meta: dict | None, status: dict | None) -> tuple[str, str | None]:
    sf = (status or {}).get("size_feasibility") if isinstance(status, dict) else None
    if isinstance(sf, dict) and sf.get("surface_scope") in (SCOPE_MOUNTED, SCOPE_FREESTANDING):
        return sf["surface_scope"], "status.json.size_feasibility.surface_scope"
    if isinstance(mesh_meta, dict):
        if isinstance(mesh_meta.get("mounting"), dict):
            return SCOPE_MOUNTED, "mesh_meta.json.mounting"
        mode = (mesh_meta.get("mesher_config") or {}).get("mode") if isinstance(mesh_meta.get("mesher_config"), dict) else None
        if mode == "freestanding":
            return SCOPE_FREESTANDING, "mesh_meta.json.mesher_config.mode"
    return SCOPE_UNKNOWN, None


def _dims(mesh_meta, nd_row) -> dict:
    """Mirrored solve-domain W/H/D with recorded symmetry only; refusal reasons are kept."""
    plane, quadrants, source, conflict, unavailable, _note = _recorded_symmetry(mesh_meta, nd_row)
    if conflict or unavailable:
        return {"dims_mm": None, "dims_source": None, "reason": conflict or unavailable}
    res = (mesh_meta or {}).get("result") if isinstance(mesh_meta, dict) else None
    bbox, bsrc = None, None
    if isinstance(res, dict) and isinstance(res.get("bbox_m"), list) and len(res["bbox_m"]) == 6:
        bbox, bsrc = res["bbox_m"], "mesh_meta_bbox"
    elif isinstance(nd_row, dict) and isinstance(nd_row.get("bbox_m"), list) and len(nd_row["bbox_m"]) == 6:
        bbox, bsrc = nd_row["bbox_m"], "search_ndjson_bbox"
    if bbox is None:
        return {"dims_mm": None, "dims_source": None,
                "reason": "no recorded bbox (mesh_meta.json result.bbox_m / search.ndjson bbox_m)"}
    try:
        d = [float(v) for v in full_bbox_extents_mm(bbox, plane)]
    except (TypeError, ValueError):
        return {"dims_mm": None, "dims_source": None, "reason": "recorded bbox is not numeric"}
    if not all(math.isfinite(v) and v > 0 for v in d):
        return {"dims_mm": None, "dims_source": None, "reason": "recorded bbox is degenerate"}
    return {"dims_mm": [round(v, 3) for v in d], "dims_source": bsrc,
            "symmetry_plane": plane, "symmetry_source": source, "reason": None}


def read_occurrence(root: Path, ddir: Path, nd_row: dict | None) -> dict:
    """Everything the Explorer needs from one design directory, read-only."""
    raw = None
    try:
        raw = (ddir / "metrics.json").read_bytes()
    except OSError:
        pass
    m, msha = None, None
    if raw is not None:
        msha = hashlib.sha256(raw).hexdigest()
        try:
            m = json.loads(raw.decode("utf-8"))
        except ValueError:
            m = None
    mesh_meta = _json(ddir / "mesh_meta.json") if (ddir / "mesh_meta.json").is_file() else None
    status = _json(ddir / "status.json") if (ddir / "status.json").is_file() else None
    scope, scope_src = _scope(mesh_meta, status)
    dims = _dims(mesh_meta, nd_row)
    curves = {k: ([_fin(x) for x in m.get(k)] if isinstance(m, dict) and isinstance(m.get(k), list) else None)
              for k in _CURVES}
    sc = (m or {}).get("scalars") if isinstance(m, dict) else None
    sc = sc if isinstance(sc, dict) else {}
    nd = nd_row or {}
    h = ddir.name
    pid = (physical_solve_id(nd.get("design_hash"), nd.get("mesh_hash"), nd.get("solve_hash"))
           if nd.get("mesh_hash") and nd.get("solve_hash") else None)
    return {
        "metrics_sha256": msha, "metrics_ok": isinstance(m, dict),
        "has_response": (ddir / "response.npz").is_file(), "has_mesh": (ddir / "mesh.msh").is_file(),
        "dims_mm": dims["dims_mm"], "dims_source": dims["dims_source"],
        "size": {"scope": scope, "scope_source": scope_src, "reason": dims["reason"],
                 "symmetry_plane": dims.get("symmetry_plane"), "symmetry_source": dims.get("symmetry_source"),
                 "basis": "mirrored solve-domain bbox; not a manufacturing envelope or product fit"},
        "curves": curves, "scalars": {k: _fin(sc.get(k)) for k in _SCALARS},
        "physical_id": pid, "mesh_hash": nd.get("mesh_hash"), "solve_hash": nd.get("solve_hash"),
        "ndjson_ok": nd.get("ok"), "ndjson_error": (str(nd.get("error"))[:200] if nd.get("error") else None),
        "native_j": _fin(nd.get("objective")), "family_row": nd.get("family"), "n_dof": nd.get("n_dof"),
        "design_hash": h,
    }


def _sig(ddir: Path) -> list:
    return [_stat(ddir / n) for n in ("metrics.json", "mesh_meta.json", "status.json", "response.npz", "mesh.msh")]


def scan(root: Path, *, cache: dict | None = None, runs_dir: str = "runs", progress=None) -> dict:
    """Walk every tier; return ``{"occurrences", "tiers", "registries", "proposals", "stats", "cache"}``.

    ``cache`` maps occurrence key -> ``{"sig", "ndjson", "occ"}``; an entry is reused only when the
    stat signature of every evidence file and the tier's search.ndjson row are unchanged.
    """
    root = Path(root).resolve()
    cache = cache or {}
    new_cache: dict = {}
    stats = {"tiers": 0, "occurrences": 0, "cache_hits": 0, "parsed": 0}
    regs = {}
    for db in discover_registries(root, runs_dir):
        regs[_rel(root, db)] = read_registry(root, db)
    # A registry's packages run under the configured runs root as ``study-<package sha16>``
    # (gui/study_designs.py::_context), not beside the registry, so attempts join by package id.
    att_index: dict[tuple, list] = {}
    pkg_registry: dict[str, str] = {}
    study_policy: dict[str, str | None] = {}
    for rid, reg in regs.items():
        study_policy.update(reg["studies"])
        for a in reg["attempts"]:
            pkg = (a.get("package_id") or "")[:16]
            pkg_registry.setdefault(pkg, rid)
            tier = "verify" if a.get("kind") in ("verify", "audit") else "screen"
            att_index.setdefault((pkg, tier, a.get("design_hash")), []).append(a)

    occs: list[dict] = []
    tiers = []
    linked_attempts: set[str] = set()
    for tier in discover_tiers(root, runs_dir):
        ctx = _tier_context(root, tier)
        if ctx["package_sha16"] and ctx["package_sha16"] in pkg_registry:
            ctx["registry"] = pkg_registry[ctx["package_sha16"]]
        reg = regs.get(ctx["registry"]) if ctx["registry"] else None
        reg_policy = study_policy.get(ctx["study_id"]) if ctx.get("study_id") else None
        method, method_src = classify_method(ctx, reg_policy)
        nd_rows = _ndjson_index(tier)
        stats["tiers"] += 1
        tiers.append({**ctx, "method": method, "method_source": method_src,
                      "registry_policy": reg_policy, "n_ndjson": len(nd_rows)})
        try:
            dnames = sorted(e.name for e in os.scandir(tier / "designs") if e.is_dir())
        except OSError:
            dnames = []
        for h in dnames:
            ddir = tier / "designs" / h
            key = _rel(root, ddir)
            nd = nd_rows.get(h)
            sig = _sig(ddir)
            ndsig = hashlib.sha256(json.dumps(nd, sort_keys=True, default=str).encode()).hexdigest()[:16]
            ent = cache.get(key)
            if ent and ent.get("sig") == sig and ent.get("ndjson") == ndsig and ent.get("schema") == ARCHIVE_SCHEMA:
                occ = ent["occ"]
                stats["cache_hits"] += 1
            else:
                occ = read_occurrence(root, ddir, nd)
                stats["parsed"] += 1
            new_cache[key] = {"sig": sig, "ndjson": ndsig, "occ": occ, "schema": ARCHIVE_SCHEMA}
            links = []
            if reg is not None:
                for a in att_index.get((ctx["package_sha16"], ctx["tier"], h), []):
                    linked_attempts.add(a["attempt_id"])
                    links.append({k: a.get(k) for k in ("attempt_id", "study_id", "kind", "outcome",
                                                         "selection_reason", "physical_measurement",
                                                         "physical_id", "observation_seq")})
            occs.append({"key": key, "run": ctx["tier_root"], "tier": ctx["tier"], "occ": occ,
                         "method": method, "study_links": links})
            stats["occurrences"] += 1
            if progress and stats["occurrences"] % 5000 == 0:
                progress(stats)

    proposals = []
    for rid, reg in regs.items():
        for a in reg["attempts"]:
            measured = a["attempt_id"] in linked_attempts and a.get("physical_measurement")
            proposals.append({
                "registry": rid, "study_id": a["study_id"], "policy": reg["studies"].get(a["study_id"]),
                "attempt_id": a["attempt_id"], "kind": a["kind"], "status": a["status"],
                "outcome": a["outcome"], "design_hash": a["design_hash"],
                "selection_reason": a["selection_reason"],
                "state": ("evaluated_linked" if measured else
                          "evaluated_artifact_missing" if a.get("physical_measurement") else
                          "refused" if a.get("outcome") in ("cheap_refusal", "refused", "refusal") else
                          "failed" if a.get("outcome") == "solver_failure" else
                          "pending" if a.get("status") in ("reserved", "unknown") else "not_measured"),
                # Recorded model output, kept verbatim and NEVER copied into an observation row.
                "predicted": a["predicted"], "acquisition": a["acquisition"],
            })
    reg_summary = {rid: {"n_studies": len(r["studies"]), "n_attempts": len(r["attempts"]),
                         "error": r["error"], "policies": sorted({p for p in r["studies"].values() if p})}
                   for rid, r in regs.items()}
    return {"occurrences": occs, "tiers": tiers, "registries": reg_summary, "proposals": proposals,
            "stats": stats, "cache": new_cache}
