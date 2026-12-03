"""Build an immutable Explorer snapshot: full run archive + optional V11 ledger score overlay.

Snapshot v2 (ADR section 10):

* **Observations** come from ``archive.scan``: every ``<tier>/designs/<hash>/`` under ``runs/``,
  whatever optimizer, study or manual sweep produced it. Each occurrence is evidenced by its OWN
  ``metrics.json``; screen and verify directories of the same hash are separate observations.
* **Ledger overlay**: a V11 common-ledger row contributes canonical/brief replay scores and its
  evidence grade ONLY to the artifact the ledger actually replayed. The ledger replays through
  ``replay_run_dir``, which reads ``designs/<hash>`` before ``verify/designs/<hash>``; so without an
  explicit ledger ``artifact`` the overlay goes to the first existing of those two, never to both.
  A same-run verify sibling keeps its own measured curves and simply has no canonical score.
* **Physical-response dedup**: occurrences with the same ``physical_solve_id`` (design, mesh and
  solve hash) AND byte-identical ``metrics.json`` are one physical solve; later keys carry
  ``dup_of`` and are links, not extra observations. Same id with different metric bytes is a
  ``physical_id_conflict`` on every member, never resolved by picking one.
* **Proposals** (study candidates' recorded model predictions/acquisition values and
  pending/refused/failed attempts) are a separate list. Nothing from them enters an observation.
* Curves are stored per frequency grid as dense arrays (``.curves.npz``) so corridor queries are
  vectorised per grid instead of looping per row.

Sources are only read. Publication is atomic (temp -> ``os.replace`` -> ``CURRENT``), one builder
at a time (``build.lock``, O_EXCL), and a failed build leaves the previous generation queryable.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from . import METRIC_CONTENT_SCHEMA, SNAPSHOT_SCHEMA, SNAPSHOT_SCHEMA_VERSION
from .features import FEATURE_SCHEMA

DEFAULT_LEDGER = Path("runs/ledgers/v11_common_2026-11-30")
DEFAULT_OUT = Path("runs/explorer")
CACHE_NAME = "archive_cache.json.gz"
#: Derivation logic identity (dedup rule, overlay rule): part of content identity, so a rebuild with
#: changed derivation is a new generation even when no source byte changed.
BUILD_LOGIC = "archive-v2;ledger-overlay-by-replayed-artifact;dedup=physical_id+response_digest;features-v1"


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _fin(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _brief_block(rec: dict | None) -> dict | None:
    if not isinstance(rec, dict):
        return None
    return {"status": rec.get("status"), "j_acoustic": _fin(rec.get("j_acoustic")),
            "j_total": _fin(rec.get("j_total")), "size_utilization": _fin(rec.get("size_utilization")),
            "over_ceiling": rec.get("over_ceiling"), "score_id": rec.get("score_id"),
            "parity": rec.get("parity"), "reasons": rec.get("reasons") or []}


def ledger_artifact(root: Path, r: dict) -> tuple[str | None, str, str | None]:
    """(artifact, basis, error) for one ledger row.

    ``basis`` is ``"explicit"`` when the row names the design directory its numbers came from and
    ``"legacy_inferred"`` when it does not. An explicit artifact is honoured exactly or refused —
    never silently replaced by a screen-directory guess (H05 in
    07_SENIOR_HARDENING_AND_PILOT_PROTOCOL). Historical ledgers carry no ``artifact`` key, so their
    fallback stays available but is labelled legacy, not proven.
    """
    run, h = r.get("run"), r.get("design_hash")
    explicit = r.get("artifact")
    if isinstance(explicit, str) and explicit.strip():
        if (root / explicit).is_dir():
            return explicit, "explicit", None
        return None, "explicit", f"artifact {explicit!r} not on disk"
    if not run or not h:
        return None, "none", "run/design_hash missing"
    for c in (f"{run}/designs/{h}", f"{run}/verify/designs/{h}"):
        if (root / c).is_dir():
            return c, "legacy_inferred", None
    return None, "legacy_inferred", "no design directory on disk"


def _load_ledger(root: Path, ledger_dir: Path | None) -> tuple[dict, dict, list, dict]:
    """(overlay by artifact key, source identity, orphan rows, join diagnostics)."""
    if ledger_dir is None:
        return {}, {}, [], {"rows": 0}
    ledger = ledger_dir / "ledger.jsonl"
    if not ledger.is_file():
        return {}, {"ledger": None, "reason": f"{ledger} absent"}, [], {"rows": 0}
    meta_path = ledger_dir / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.is_file() else {}
    overlay: dict[str, dict] = {}
    orphans: list = []
    conflicts: list = []
    basis_counts: dict[str, int] = {}
    rows = 0
    with open(ledger, "rb") as fh:
        for line in fh:
            if not line.strip():
                continue
            rows += 1
            r = json.loads(line)
            art, basis, err = ledger_artifact(root, r)
            basis_counts[basis] = basis_counts.get(basis, 0) + 1
            fid = r.get("fidelity") or {}
            blk = {"run": r.get("run"), "grade": r.get("grade"), "row_status": r.get("row_status"),
                   "compat_status": r.get("compat_status"), "reason": r.get("reason"),
                   "physical_id": r.get("physical_id"), "metric_id": r.get("metric_id"),
                   "artifact_basis": basis,
                   "explicit_artifact": basis == "explicit",
                   "native": {k: (r.get("native") or {}).get(k) for k in (
                       "brief", "config_name", "objective_version", "score_identity", "stored_j")},
                   "label_parity": ((r.get("native") or {}).get("label_parity") or {}).get("status"),
                   "fidelity": {k: fid.get(k) for k in ("tier", "mode", "n_freqs", "f_lo", "f_hi", "di_source",
                                                        "epw", "backend", "n_triangles", "quadrants")},
                   "dims_mm": r.get("dims_mm") if isinstance(r.get("dims_mm"), list) else None,
                   "dims_source": r.get("dims_source"),
                   "canonical": _brief_block(r.get("canonical")),
                   "brief_a": _brief_block(r.get("brief_a")), "brief_b": _brief_block(r.get("brief_b")),
                   "also_in": [{"run": a.get("run"), "design_hash": a.get("design_hash"), "brief": a.get("brief")}
                               for a in (r.get("also_in") or [])]}
            if art is None:
                orphans.append({"run": r.get("run"), "design_hash": r.get("design_hash"),
                                "row_status": r.get("row_status"), "artifact_basis": basis,
                                "reason": err})
                continue
            prev = overlay.get(art)
            if prev is None:
                overlay[art] = blk
                continue
            # Two ledger rows for one artifact must not overwrite by file order (H05): a real
            # disagreement is a conflict the caller must see, not a silent pick.
            same = (prev.get("canonical") or {}).get("score_id") == (blk.get("canonical") or {}).get("score_id") \
                and prev.get("metric_id") == blk.get("metric_id")
            merged = prev.setdefault("also_in", [])
            merged.append({"run": blk.get("run"), "design_hash": None, "brief": None})
            if same:
                prev["repeated_rows"] = int(prev.get("repeated_rows") or 0) + 1
            else:
                prev["overlay_conflict"] = True
                conflicts.append({"artifact": art, "first_run": prev.get("run"),
                                  "second_run": blk.get("run"),
                                  "first_score_id": (prev.get("canonical") or {}).get("score_id"),
                                  "second_score_id": (blk.get("canonical") or {}).get("score_id"),
                                  "first_metric_id": prev.get("metric_id"),
                                  "second_metric_id": blk.get("metric_id")})
    briefs = {k: {"path": (v or {}).get("path"), "sha256": (v or {}).get("sha256")}
              for k, v in (meta.get("briefs") or {}).items()}
    ident = {"ledger": str(ledger.relative_to(root)).replace("\\", "/") if ledger.is_relative_to(root) else str(ledger),
             "ledger_sha256": _sha256(ledger), "ledger_generated": meta.get("generated"), "briefs": briefs,
             "reference_physical_setup": meta.get("reference_physical_setup"),
             "artifact_basis_counts": dict(sorted(basis_counts.items())),
             "overlay_conflicts": len(conflicts)}
    diag = {"rows": rows, "artifact_basis_counts": dict(sorted(basis_counts.items())),
            "conflicts": conflicts[:20], "n_conflicts": len(conflicts),
            "n_orphans": len(orphans)}
    return overlay, ident, orphans, diag


def _read_cache(path: Path) -> dict:
    if not path.is_file():
        return {}
    try:
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}          # a corrupt cache is only a slower rebuild, never a source problem


def _write_gz_json(path: Path, obj) -> None:
    tmp = path.with_name(".tmp-" + path.name)
    with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=4) as fh:
        json.dump(obj, fh, separators=(",", ":"))
    os.replace(tmp, path)


def _mesh_backfill(root: Path, o: dict, occ: dict) -> None:
    """Recover W/H/D from the stored mesh when no recorded bbox exists (result kept in the cache)."""
    if occ.get("dims_mm") is not None or not occ.get("has_mesh") or "mesh_backfill" in occ:
        return
    from .size_backfill import recover_observation_size  # lazy: mesh reader only at build time
    key = o["key"]
    tier = key.rsplit("/designs/", 1)[0]
    run = tier[: -len("/verify")] if tier.endswith("/verify") and (root / tier[: -len("/verify")] / "run.json").is_file() else tier
    rec = recover_observation_size(root, run, key, occ["design_hash"])
    occ["mesh_backfill"] = {"status": rec["status"], "reason": rec["reason"],
                            "provenance": rec["provenance"], "dims_mm": rec["dims_mm"]}


FEATURE_ARRAYS = ("ml_h", "ml_v", "ml_h_cens", "ml_v_cens", "cut_out_h", "cut_out_v", "fdi", "lobe_out",
                  "islands", "re_z")
_FEAT_SRC = {"fdi": "di"}            # array name -> features.derive key ("fdi" avoids the legacy "di")


def _derive_features(root: Path, rows: list[dict], enabled: bool, workers: int, progress) -> dict:
    """Response-derived features for every representative observation (folded links reuse their head).

    Results live in the occurrence cache entry (``occ["features"]``), keyed by the same stat
    signature as everything else, so a rebuild recomputes only new or changed responses.
    """
    from .features import derive_many
    stats = {"schema": FEATURE_SCHEMA, "enabled": enabled, "computed": 0, "cached": 0,
             "not_applicable": 0, "status": {}, "conventions": {}}
    for r in rows:
        r["features"] = None
    if not enabled:
        return stats

    def applicable(r):
        return r["exclusion"] is None and r["dup_of"] is None and r["has_response"]

    todo = []
    for i, r in enumerate(rows):
        if not applicable(r):
            stats["not_applicable"] += 1
            continue
        f = r["_occ"].get("features")
        if isinstance(f, dict) and f.get("schema") == FEATURE_SCHEMA:
            stats["cached"] += 1
        else:
            todo.append(i)
    if todo:
        chunks = [todo[k:k + 250] for k in range(0, len(todo), 250)]
        paths = [[str(root / rows[i]["key"] / "response.npz") for i in ch] for ch in chunks]

        def take(ch, res_):
            for i, f in zip(ch, res_):
                rows[i]["_occ"]["features"] = f
            stats["computed"] += len(ch)
            if progress:
                progress({"features_computed": stats["computed"], "of": len(todo)})
        if workers and workers > 1 and len(todo) > 500:
            for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
                os.environ.setdefault(var, "1")
            from concurrent.futures import ProcessPoolExecutor
            with ProcessPoolExecutor(max_workers=int(workers)) as ex:
                for ch, res_ in zip(chunks, ex.map(derive_many, paths)):
                    take(ch, res_)
        else:
            for ch, ps in zip(chunks, paths):
                take(ch, derive_many(ps))
    for r in rows:
        if not applicable(r):
            continue
        f = r["_occ"].get("features") or {}
        st = f.get("status", "missing")
        stats["status"][st] = stats["status"].get(st, 0) + 1
        ld = f.get("loading_default") or {}
        reasons = list(f.get("reasons") or [])
        if f.get("reason"):
            reasons.append(f["reason"])
        r["features"] = {"status": st, "schema": f.get("schema"), "method": f.get("method"),
                         "conv_key": f.get("conv_key"), "reasons": reasons,
                         "balloon_grid": f.get("balloon_grid"),
                         "loading_onset_hz": ld.get("onset_hz"), "loading_status": ld.get("status")}
        conv = f.get("conventions") or {}
        sm = conv.get("source_motion")
        # config.py documents 'normal' as the only motion before WP5 added 'axial' together with
        # this meta key (38b08479), so an absent value is 'normal' by code history - labelled so.
        r["features"].update(distance_m=conv.get("distance_m"), source_motion_recorded=sm,
                             source_motion=sm or ("normal" if st == "ok" else None),
                             source_motion_basis="recorded" if sm else ("inferred_pre_wp5_default" if st == "ok" else None))
        if st == "ok":
            ck = f.get("conv_key")
            c = stats["conventions"].setdefault(ck, {"conventions": f.get("conventions"), "n": 0})
            c["n"] += 1
            r["_feat_vectors"] = {"freqs": f["freqs"], **{k: f.get(_FEAT_SRC.get(k, k)) for k in FEATURE_ARRAYS}}
    return stats


def build(root: Path, ledger_dir: Path | None = DEFAULT_LEDGER, out_dir: Path = DEFAULT_OUT,
          *, limit: int | None = None, mesh_backfill: bool = True, runs_dir: str = "runs",
          progress=None, features: bool = True, feature_workers: int = 4) -> dict:
    """Build and atomically publish one snapshot generation. Returns its manifest."""
    from . import archive as A
    root = Path(root).resolve()
    if ledger_dir is not None:
        ledger_dir = (root / ledger_dir) if not Path(ledger_dir).is_absolute() else Path(ledger_dir)
    out_dir = (root / out_dir) if not Path(out_dir).is_absolute() else Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    lock = out_dir / "build.lock"
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        raise RuntimeError(f"another Explorer build holds {lock}; remove it only if no build is running") from exc
    t0 = time.perf_counter()
    try:
        os.write(fd, str(os.getpid()).encode())
        cache = _read_cache(out_dir / CACHE_NAME)
        res = A.scan(root, cache=cache, runs_dir=runs_dir, progress=progress)
        overlay, ledger_ident, ledger_orphans, ledger_join = _load_ledger(root, ledger_dir)
        occs = res["occurrences"][:limit] if limit is not None else res["occurrences"]

        size_stats = {"recorded": 0, "mesh_backfill_ok": 0, "unavailable": 0}
        rows: list[dict] = []
        for o in occs:
            occ = o["occ"]
            led = overlay.get(o["key"])
            if mesh_backfill and occ.get("metrics_ok"):
                _mesh_backfill(root, o, occ)
            dims, dsrc = occ.get("dims_mm"), occ.get("dims_source")
            if dims is None and isinstance(occ.get("mesh_backfill"), dict) and occ["mesh_backfill"].get("dims_mm"):
                dims, dsrc = occ["mesh_backfill"]["dims_mm"], "mesh_bbox_backfill"
                size_stats["mesh_backfill_ok"] += 1
            elif dims is not None:
                size_stats["recorded"] += 1
            else:
                size_stats["unavailable"] += 1
            excl = None
            if not occ.get("metrics_ok"):
                excl = "no_metrics_json" if occ.get("metrics_sha256") is None else "metrics_unreadable"
            elif occ.get("ndjson_ok") is False:
                excl = "solve_failed_or_refused"
            rows.append({
                "key": o["key"], "run": o["run"], "design_hash": occ["design_hash"], "tier": o["tier"],
                "family": occ.get("family_row"), "method": o["method"],
                "physical_id": occ.get("physical_id"), "metrics_sha256": occ.get("metrics_sha256"),
                "has_response": occ.get("has_response"), "has_mesh": occ.get("has_mesh"),
                "dims_mm": dims, "dims_source": dsrc,
                "size": dict(occ.get("size") or {}, mesh_backfill=(occ.get("mesh_backfill") or {}).get("status")),
                "scalars": occ.get("scalars") or {}, "native_j": occ.get("native_j"),
                "n_dof": occ.get("n_dof"), "exclusion": excl, "error": occ.get("ndjson_error"),
                "study_links": o["study_links"], "ledger": led,
                "dup_of": None, "dup_keys": [], "physical_id_conflict": False,
                "_curves": occ.get("curves") or {}, "_occ": occ,
            })
        # family fallback from the tier's run.json when search.ndjson had none; solver identity
        fam_by_tier = {t["tier_root"]: t.get("family") for t in res["tiers"]}
        solver_by_tier = {t["tier_root"]: t.get("solver_sha") for t in res["tiers"]}
        for r in rows:
            r["solver_sha"] = solver_by_tier.get(r["run"])
            if not r["family"]:
                r["family"] = fam_by_tier.get(r["run"])
        # physical-response dedup. physical_solve_id (design, mesh, solve hash) does NOT encode the
        # solver library version: the archive holds same-id occurrences whose stored curves differ,
        # and every such case measured coincided with different hornlab_beat_bem SHAs. So one
        # physical RESPONSE = same physical_solve_id AND identical stored curves. Identical curves
        # fold into links (derived-scalar drift from metric-code versions is flagged, not hidden);
        # different curves stay separate observations flagged as response variants.
        def _curve_digest(c):
            return hashlib.sha256(json.dumps([c.get(k) for k in ("freqs_hz", "bw_h_deg", "bw_v_deg", "di_db")]
                                             ).encode()).hexdigest()[:16]
        groups: dict[str, list[int]] = {}
        for i, r in enumerate(rows):
            r["response_digest"] = _curve_digest(r["_curves"]) if r["exclusion"] is None else None
            if r["physical_id"] and r["exclusion"] is None:
                groups.setdefault(r["physical_id"], []).append(i)
        dedup = {"groups_multi": 0, "dup_links": 0, "response_variant_groups": 0, "scalar_drift_groups": 0}
        for idx in groups.values():
            if len(idx) < 2:
                continue
            dedup["groups_multi"] += 1
            sub: dict[str, list[int]] = {}
            for i in sorted(idx, key=lambda i: rows[i]["key"]):
                sub.setdefault(rows[i]["response_digest"], []).append(i)
            if len(sub) > 1:
                dedup["response_variant_groups"] += 1
                for i in idx:
                    rows[i]["physical_id_conflict"] = True
                    rows[i]["response_variants"] = [rows[j]["key"] for j in idx
                                                    if rows[j]["response_digest"] != rows[i]["response_digest"]]
            for members in sub.values():
                if len(members) < 2:
                    continue
                head = members[0]
                rows[head]["dup_keys"] = [rows[j]["key"] for j in members[1:]]
                if len({json.dumps(rows[j]["scalars"], sort_keys=True) for j in members}) > 1:
                    rows[head]["metric_scalars_vary"] = True
                    dedup["scalar_drift_groups"] += 1
                for j in members[1:]:
                    rows[j]["dup_of"] = rows[head]["key"]
                    dedup["dup_links"] += 1

        feat_stats = _derive_features(root, rows, features, feature_workers, progress)
        conventions = feat_stats.pop("conventions", {})

        # curves (+ response-derived feature vectors) -> per-grid dense arrays
        from .archive import grid_id
        grids: dict[str, dict] = {}
        for i, r in enumerate(rows):
            c = r.pop("_curves")
            f = c.get("freqs_hz")
            gid = grid_id(f) if f and all(x is not None for x in f) else None
            r["grid"] = gid
            if gid is None:
                continue
            g = grids.setdefault(gid, {"freqs": [float(x) for x in f], "rows": [], "bw_h": [], "bw_v": [], "di": [],
                                       **{k: [] for k in FEATURE_ARRAYS}})
            nf = len(g["freqs"])

            def vec(v):
                if not isinstance(v, list) or len(v) != nf:
                    return [math.nan] * nf, False
                return [math.nan if x is None else float(x) for x in v], True
            h_, okh = vec(c.get("bw_h_deg"))
            v_, okv = vec(c.get("bw_v_deg"))
            d_, _ = vec(c.get("di_db"))
            r["curve_shape_ok"] = bool(okh and okv)
            g["rows"].append(i)
            g["bw_h"].append(h_)
            g["bw_v"].append(v_)
            g["di"].append(d_)
            fe = r.pop("_feat_vectors", None)
            if fe is not None and (len(fe["freqs"]) != nf
                                   or not np.allclose(fe["freqs"], g["freqs"], rtol=1e-6, atol=1e-6)):
                r["features"]["status"] = "grid_mismatch"
                fe = None
            for k in FEATURE_ARRAYS:
                g[k].append(vec((fe or {}).get(k))[0])
        for r in rows:
            r.pop("_occ", None)
            r.pop("_feat_vectors", None)

        # proposals: never observations; link evaluated attempts to their occurrence key
        key_by_attempt = {link["attempt_id"]: r["key"] for r in rows for link in r["study_links"]}
        proposals = []
        for p in res["proposals"]:
            proposals.append(dict(p, observation_key=key_by_attempt.get(p["attempt_id"])))

        gen_skeleton = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        arrays = {}
        for gid, g in grids.items():
            arrays[f"{gid}__freqs"] = np.asarray(g["freqs"], float)
            arrays[f"{gid}__rows"] = np.asarray(g["rows"], np.int64)
            for k in ("bw_h", "bw_v", "di", *FEATURE_ARRAYS):
                arrays[f"{gid}__{k}"] = np.asarray(g[k], np.float64).reshape(len(g["rows"]), len(g["freqs"]))
        ctmp = out_dir / f".tmp-{gen_skeleton}.curves.npz"
        with open(ctmp, "wb") as fh:
            np.savez_compressed(fh, **arrays)
        # The curves file is the ranked data: digest it and bind the digest into the generation
        # identity before publishing (H08 in 07_SENIOR_HARDENING_AND_PILOT_PROTOCOL).
        curves_sha = _sha256(ctmp)

        identity = {
            "snapshot_schema": SNAPSHOT_SCHEMA, "schema_version": SNAPSHOT_SCHEMA_VERSION,
            "metric_content_schema": METRIC_CONTENT_SCHEMA, "build_logic": BUILD_LOGIC, "ledger": ledger_ident,
            "feature_schema": FEATURE_SCHEMA if features else None,
            "curves_sha256": curves_sha,
            "registries": res["registries"],
            "observations": sorted((r["key"], r["metrics_sha256"] or "", tuple(r["dims_mm"] or ()),
                                    r["physical_id"] or "", r["method"],
                                    json.dumps(r.get("features") or {}, sort_keys=True, default=str)) for r in rows),
            "proposals": sorted((p["registry"], p["attempt_id"], p["state"]) for p in proposals),
        }
        content = hashlib.sha256(json.dumps(identity, sort_keys=True, separators=(",", ":"),
                                            default=str).encode()).hexdigest()
        gen = gen_skeleton + "-" + content[:10]
        final = out_dir / f"snapshot-{gen}.json.gz"
        curves = out_dir / f"snapshot-{gen}.curves.npz"
        grid_meta = {gid: {"freqs": g["freqs"], "n_rows": len(g["rows"])} for gid, g in grids.items()}
        snap = {"schema": SNAPSHOT_SCHEMA, "schema_version": SNAPSHOT_SCHEMA_VERSION,
                "content_identity": content, "metric_content_schema": METRIC_CONTENT_SCHEMA,
                "curves_sha256": curves_sha, "curves_name": curves.name,
                "generation": gen, "built_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "cohort": "run_archive+v11_ledger_overlay",
                "sources": {"runs_dir": runs_dir, "ledger": ledger_ident, "registries": res["registries"]},
                "scan_stats": res["stats"], "size_stats": size_stats, "dedup": dedup,
                "feature_stats": feat_stats, "conventions": conventions,
                "ledger_orphans": ledger_orphans, "limit": limit, "n_observations": len(rows),
                "grids": grid_meta, "tiers": res["tiers"], "observations": rows, "proposals": proposals}
        os.replace(ctmp, curves)
        _write_gz_json(final, snap)
        ptr_tmp = out_dir / ".CURRENT.tmp"
        ptr_tmp.write_text(final.name, encoding="utf-8")
        os.replace(ptr_tmp, out_dir / "CURRENT")
        # the derived scan cache is written last; losing it only costs a slower next build
        _write_gz_json(out_dir / CACHE_NAME, res["cache"])
        return {"generation": gen, "path": str(final), "curves": str(curves), "n_observations": len(rows),
                "n_proposals": len(proposals), "seconds": round(time.perf_counter() - t0, 2),
                "scan_stats": res["stats"], "size_stats": size_stats, "dedup": dedup,
                "feature_stats": feat_stats, "ledger_rows_overlaid": sum(1 for r in rows if r["ledger"]), "ledger_orphans": len(ledger_orphans)}
    finally:
        os.close(fd)
        try:
            lock.unlink()
        except OSError:
            pass


def current_snapshot_path(root: Path, out_dir: Path = DEFAULT_OUT) -> Path | None:
    out_dir = (Path(root) / out_dir) if not Path(out_dir).is_absolute() else Path(out_dir)
    ptr = out_dir / "CURRENT"
    if not ptr.is_file():
        return None
    p = out_dir / ptr.read_text(encoding="utf-8").strip()
    return p if p.is_file() else None
