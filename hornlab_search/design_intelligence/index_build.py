"""Agent B: explicit, atomic companion-index builder (01 section 7).

CLI only (``python -m hornlab_search.design_intelligence build-index``); never on a GET path.
Publishes ``runs/explorer/di/<generation>/`` under a single-writer lock:

* ``MANIFEST.json`` -- schema, generation, snapshot content identity, input digests, code
  identity, counts, wall time, peak RSS, builder argv, manifest digest;
* ``lineage.json.gz`` -- typed edges from :mod:`lineage` (+ resolved P1 controlled arms);
* ``pairs.json.gz`` -- P1 entries and P2 quasi-controlled pairs;
* ``descriptors.json.gz`` -- scoped shared descriptors, cohort statistics and P3 neighbours;
* ``census.json`` -- the ``di-census-v1`` funnel computed from the in-memory index.

Publication writes into ``.tmp-<uuid>/``, fsyncs, then renames; an existing generation is
refused unless ``replace=True`` (then the old one is renamed ``<generation>.old-<utc>`` first).
The descriptor cache ``runs/explorer/di/descriptor_cache.json.gz`` is keyed by
``(design_hash, generator code identity, SAMPLER_VERSION, DESCRIPTOR_VERSION)``.

Scope (D-13): the operator-catalog families plus pilot horns, unless ``families`` is given.
There is no ``--all`` path in this build; an owner-approved all-fleet pass is a separate call.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import sys
import time
import uuid
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from . import contracts as C
from . import descriptors as D
from . import lineage as LG
from . import operators as O
from . import precedents as P

BUILDER_VERSION = "di-index-build-v1"
INDEX_DIR = Path("runs/explorer/di")
CACHE_NAME = "descriptor_cache.json.gz"
LOCK_NAME = ".build.lock"
MANIFEST_SCHEMA = C.SCHEMAS["index_manifest"]


@dataclass
class Index:
    """A loaded companion index (duck-typed for ``lineage``/``precedents``/``census``)."""

    root: Path
    generation: str
    directory: Path
    manifest: dict
    edges: list[dict] = field(default_factory=list)
    p1: list[dict] = field(default_factory=list)
    p2: list[dict] = field(default_factory=list)
    p3: dict[str, dict] = field(default_factory=dict)
    descriptors: dict[str, dict] = field(default_factory=dict)
    cohorts: dict[str, dict] = field(default_factory=dict)
    census: dict | None = None


# --------------------------------------------------------------------------- helpers

def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _listing_digest(paths: list[Path], root: Path) -> str:
    h = hashlib.sha256()
    for p in sorted(paths):
        try:
            rel = p.resolve().relative_to(Path(root).resolve()).as_posix()
        except ValueError:
            rel = p.as_posix()
        h.update(rel.encode())
        h.update(b"\0")
        h.update(_sha256_file(p).encode())
        h.update(b"\0")
    return h.hexdigest()


def _git_head(root: Path) -> str | None:
    import subprocess
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(root), capture_output=True,
                             text=True, timeout=10)
        return out.stdout.strip() or None if out.returncode == 0 else None
    except Exception:  # noqa: BLE001 - code identity is unknown, never guessed
        return None


def _rss_mb() -> float | None:
    try:
        import psutil  # optional; absent => unknown
        return round(psutil.Process(os.getpid()).memory_info().rss / (1 << 20), 1)
    except Exception:  # noqa: BLE001
        return None


def _write_gz_json(path: Path, obj) -> None:
    tmp = path.with_name(".tmp-" + path.name)
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(obj, fh, sort_keys=True, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, path)


def _write_json(path: Path, obj) -> None:
    tmp = path.with_name(".tmp-" + path.name)
    tmp.write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


def _fsync_dir(path: Path) -> None:
    try:
        fd = os.open(path, os.O_RDONLY)
    except OSError:
        return
    try:
        os.fsync(fd)
    except OSError:
        pass
    finally:
        os.close(fd)


def _norm_run(value) -> str:
    return str(value or "").replace("\\", "/")


def _bounded_scope(snap, runs, keys) -> tuple[list[dict], list[dict], dict]:
    """(work rows, raw scope rows, effective scope) for an explicit run/key scope.

    ``work rows`` are the non-mirror, non-excluded rows of the named runs plus every explicit
    key (a key is always included, even when it is a mirror or has an exclusion -- callers
    decide what it may be used for). ``raw scope rows`` are every occurrence in the named runs
    or keys; they are the census L0 basis. An unknown key or an empty scope is refused.
    """
    runs_set = {_norm_run(r) for r in (runs or []) if str(r or "").strip()}
    keys_list = []
    for k in keys or []:
        k = str(k or "").strip()
        if not k:
            continue
        if k not in snap.by_key:
            raise C.DIError("unknown_key", f"scope key {k!r} is not in this generation")
        if k not in keys_list:
            keys_list.append(k)
    keys_set = set(keys_list)
    base = [o for o in snap.obs
            if not o.get("dup_of") and o.get("exclusion") is None
            and _norm_run(o.get("run")) in runs_set]
    have = {o["key"] for o in base}
    extra = [snap.obs[snap.by_key[k]] for k in keys_list if k not in have]
    work = base + extra
    raw = [o for o in snap.obs
           if _norm_run(o.get("run")) in runs_set or o["key"] in keys_set]
    if not work:
        raise C.DIError("bad_value",
                        f"scope selects no snapshot observations (runs={sorted(runs_set)}, "
                        f"keys={len(keys_list)})")
    info = {"mode": "bounded", "runs": sorted(runs_set), "keys": keys_list,
            "families": sorted({str(o.get("family")) for o in work if o.get("family")}),
            "n_rows": len(work), "n_designs": len({o.get("design_hash") for o in work}),
            "n_raw_occurrences": len(raw)}
    return work, raw, info


def _scope(root: Path, snap, families: list[str] | None) -> tuple[set[str], list[str]]:
    present = {o.get("family") for o in snap.obs if o.get("family")}
    if families:
        scope = {str(f) for f in families} & present
    else:
        scope = {f for (f, _k) in O.KNOB_ROLES} & present
    pilots: list[str] = []
    p = root / "docs/evidence/design_intelligence_2026-12-02/pilot_set.json"
    if p.is_file():
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            pilots = [str(x["key"]) for x in data.get("pilots") or [] if x.get("key") in snap.by_key]
        except Exception:  # noqa: BLE001 - an absent pilot set only narrows the scope
            pilots = []
    for key in pilots:
        fam = snap.obs[snap.by_key[key]].get("family")
        if fam:
            scope.add(str(fam))
    return scope, pilots


@dataclass
class _Host:
    key: str
    row: dict
    cfg: object | None = None
    space: object | None = None
    design: object | None = None
    x: list[float] | None = None
    brief_sha: str | None = None
    error: str | None = None


def _brief_sha(root: Path, run: str | None) -> str | None:
    if not run:
        return None
    try:
        from ..search.warmstart import _brief_key
        import yaml
        base = Path(run) if Path(run).is_absolute() else Path(root) / run
        for p in (base / "config.yaml", base.parent / "config.yaml"):
            if p.is_file():
                raw = yaml.safe_load(p.read_text(encoding="utf-8-sig")) or {}
                kind, value = _brief_key(raw)
                return f"{kind}:{value}" if kind and value else None
    except Exception:  # noqa: BLE001
        return None
    return None


_brief_cache: dict[str, str | None] = {}


def _resolve_host(root: Path, snap, row: dict) -> _Host:
    from ..config import load_config
    from ..design.space import DesignSpace
    from ..explorer import launchpad as L
    from ..types import Design

    key = row["key"]
    host = _Host(key=key, row=row)
    try:
        _o, cfg_file, _ddir, design_json = L._source(Path(root), snap, key)
        cfg = load_config(cfg_file)
        space = DesignSpace.from_config(cfg)
        params = design_json.get("params")
        design = Design(str(design_json.get("family") or cfg.family), dict(params or {}))
        host.cfg, host.space, host.design = cfg, space, design
        try:
            host.x = [float(v) for v in space.normalize(design)]
        except Exception:  # noqa: BLE001 - generated recipes may be unrecoverable
            host.x = None
        run = row.get("run")
        if run not in _brief_cache:
            _brief_cache[run] = _brief_sha(root, run)
        host.brief_sha = _brief_cache[run]
    except Exception as exc:  # noqa: BLE001 - typed per-row failure
        host.error = f"{type(exc).__name__}: {str(exc)[:200]}"
    return host


def _descriptor_task(root: Path, snap, row: dict, cache: dict, lock) -> tuple[str, dict, bool, _Host]:
    host = _resolve_host(root, snap, row)
    if host.error or host.design is None or host.cfg is None:
        return row["key"], {"schema": D.SCHEMA, "status": "error", "design_hash":
                            row.get("design_hash"), "code": "host_unresolved",
                            "message": host.error or "no host", "generator": {"sha256": None},
                            "cache_key": None}, False, host
    h = str(row.get("design_hash") or "")
    code = D.generator_code(host.design, host.cfg)
    from ..geometry.record import SAMPLER_VERSION
    ck = D.cache_key(h, code["sha256"], SAMPLER_VERSION)
    with lock:
        hit = cache.get(ck)
    if hit is not None:
        D.remember(hit)
        return row["key"], hit, True, host
    entry = D.descriptors_for(root, h, host.cfg, host.design)
    return row["key"], entry, False, host


# --------------------------------------------------------------------------- P2 mining

def mine_p2(rows: list[dict], *, max_per_run_knob: int = 50) -> tuple[list[dict], Counter]:
    """P2 pairs from prepared rows: same run/tier, grid, conv_key and brief; one dominant knob.

    ``rows`` items: ``{key, run, tier, family, grid, conv_key, brief_sha, x, keys, outcome}``.
    A pair is kept when the dominant unit step >= 0.02 and every other <= 0.1 x that step;
    at most ``max_per_run_knob`` pairs per (run, knob) by dominance ratio (cleanest first).
    """
    excluded = Counter()
    by_run: dict[str, list[dict]] = {}
    for r in rows:
        if r.get("outcome") != "complete_score":
            excluded["one outcome not complete"] += 1
            continue
        if not r.get("x") or not r.get("keys"):
            excluded["no unit coordinates"] += 1
            continue
        by_run.setdefault(str(r.get("run")), []).append(r)
    out: list[dict] = []
    for run, group in sorted(by_run.items()):
        group = sorted(group, key=lambda r: r["key"])
        n = len(group)
        if n < 2:
            continue
        for i in range(n):
            for j in range(i + 1, n):
                a, b = group[i], group[j]
                if a.get("grid") is None or a.get("grid") != b.get("grid"):
                    excluded["grid mismatch"] += 1
                    continue
                if not a.get("conv_key") or a.get("conv_key") != b.get("conv_key"):
                    excluded["conv_key missing/mismatch"] += 1
                    continue
                if a.get("brief_sha") is None or a.get("brief_sha") != b.get("brief_sha"):
                    excluded["brief sha missing/mismatch"] += 1
                    continue
                if a.get("tier") != b.get("tier"):
                    excluded["tier mismatch"] += 1
                    continue
                if not a.get("family") or a.get("family") != b.get("family"):
                    excluded["family mismatch"] += 1
                    continue
                keys = a["keys"]
                if keys != b["keys"]:
                    excluded["knob set mismatch"] += 1
                    continue
                dx = [float(y) - float(x) for x, y in zip(a["x"], b["x"])]
                if not dx:
                    continue
                mag = [abs(d) for d in dx]
                dom = max(range(len(mag)), key=lambda k: (mag[k], -k))
                step = mag[dom]
                if step < 0.02:
                    excluded["no dominant step >= 0.02"] += 1
                    continue
                other = max((m for k, m in enumerate(mag) if k != dom), default=0.0)
                if other > 0.1 * step:
                    excluded["second knob above 0.1 x dominant"] += 1
                    continue
                # orient reference = lower unit value, changed = higher
                if dx[dom] >= 0:
                    ref, chg = a, b
                else:
                    ref, chg = b, a
                knob = keys[dom]
                delta = {knob: round(step, 9)}
                out.append({
                    "relationship": "quasi_controlled_pair", "grade": "P2",
                    "reference": ref["key"], "changed": chg["key"],
                    "run": run, "tier": a.get("tier"), "family": a.get("family"),
                    "grid": a.get("grid"), "conv_key": a.get("conv_key"),
                    "brief_sha": a.get("brief_sha"),
                    "operator": f"knob:{knob}",
                    "delta": delta,
                    "dominance": {"dominant_knob": knob,
                                  "dominant_unit_step": round(step, 9),
                                  "max_other_unit_step": round(other, 9),
                                  "ratio": round(other / step, 9) if step else None},
                    "compatibility": {"family": True, "conv_key": True, "grid": True,
                                      "tier": True, "brief_sha": True,
                                      "mesh_policy": "unknown", "solver_sha": "unknown"},
                })
    # cap per (run, knob) by dominance ratio (cleanest first)
    kept: list[dict] = []
    per: dict[tuple[str, str], list[dict]] = {}
    for e in out:
        per.setdefault((e["run"], e["operator"]), []).append(e)
    for (_run, _op), items in per.items():
        items.sort(key=lambda e: (e["dominance"]["ratio"] if e["dominance"]["ratio"] is not None else 1e9,
                                  e["reference"], e["changed"]))
        kept.extend(items[:max_per_run_knob])
        if len(items) > max_per_run_knob:
            excluded["over the 50-pair cap"] += len(items) - max_per_run_knob
    kept.sort(key=lambda e: (e["operator"], e["reference"], e["changed"]))
    return kept, excluded


# --------------------------------------------------------------------------- P3 neighbours

def _cohort_stats(descriptors: dict[str, dict]) -> dict[str, dict]:
    by_fam: dict[str, list[dict]] = {}
    for ent in descriptors.values():
        if ent.get("status") == "ok" and ent.get("shared"):
            by_fam.setdefault(str(ent.get("family")), []).append(ent["shared"])
    stats: dict[str, dict] = {}
    for fam, rows in by_fam.items():
        keys = set().union(*(set(r) for r in rows)) if rows else set()
        fam_stats = {}
        for k in sorted(keys):
            vals = [float(r[k]) for r in rows if r.get(k) is not None]
            if len(vals) < 2:
                continue
            mean = sum(vals) / len(vals)
            var = sum((v - mean) ** 2 for v in vals) / (len(vals) - 1)
            fam_stats[k] = {"mean": round(mean, 9), "std": round(var ** 0.5, 9), "n": len(vals)}
        stats[fam] = fam_stats
    return stats


def _p3_neighbours(descriptors: dict[str, dict], cohorts: dict[str, dict],
                   limit: int = P.MAX_NEIGHBOURS) -> dict[str, dict]:
    """Nearest same-family/conv_key/grid neighbours by z-scored shared descriptors."""
    groups: dict[tuple, list[tuple[str, list[float]]]] = {}
    for key, ent in descriptors.items():
        if ent.get("status") != "ok":
            continue
        fam = ent.get("family")
        obs_family = ent.get("observation_family")
        conv = ent.get("conv_key")
        grid = ent.get("grid")
        if not fam or not obs_family or fam != obs_family or not conv or not grid:
            continue
        stats = cohorts.get(fam) or {}
        row = []
        for k in sorted(ent.get("shared") or {}):
            v = ent["shared"].get(k)
            s = stats.get(k) or {}
            if v is None or not s or not s.get("std"):
                row.append(0.0)
            else:
                row.append((float(v) - float(s["mean"])) / float(s["std"]))
        groups.setdefault((fam, conv, grid), []).append((key, row))
    out: dict[str, dict] = {}
    for _g, members in groups.items():
        if len(members) < 2:
            continue
        try:
            import numpy as np
            from scipy.spatial import cKDTree
            X = np.asarray([m[1] for m in members], dtype=float)
            tree = cKDTree(X)
            k = min(len(members), limit + 1)
            dist, idx = tree.query(X, k=k)
            dist = np.atleast_2d(dist)
            idx = np.atleast_2d(idx)
            for i, (key, _row) in enumerate(members):
                found = {}
                for d, j in zip(dist[i], idx[i]):
                    other = members[int(j)][0]
                    if other == key:
                        continue
                    found[other] = round(float(d), 9)
                    if len(found) >= limit:
                        break
                out[key] = found
        except Exception:  # noqa: BLE001 - a missing scipy only means no P3
            return {}
    return out


# --------------------------------------------------------------------------- build

def build(root, generation: str, *, families=None, replace: bool = False, workers: int = 4,
          manifests=None, runs=None, keys=None, authority_keys=None) -> dict:
    """Build (or rebuild with ``replace``) the companion index for one generation.

    Scope: ``runs`` and/or ``keys`` bound the pass to those run directories and exact
    observation keys (keys are always included; an unknown key is refused). With neither,
    the D-13 default (operator-catalog families + pilot horns) is used unchanged.
    """
    root = Path(root).resolve()
    out_parent = root / INDEX_DIR
    out_parent.mkdir(parents=True, exist_ok=True)
    lock = out_parent / LOCK_NAME
    try:
        fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError as exc:
        holder = ""
        try:
            holder = lock.read_text(encoding="utf-8").strip()
        except OSError:
            pass
        raise RuntimeError(f"another companion-index build holds {lock} (PID {holder or 'unknown'}); "
                           "remove it only if no build is running") from exc
    t0 = time.perf_counter()
    target = out_parent / generation
    tmp = out_parent / f".tmp-{uuid.uuid4().hex}"
    cache_path = out_parent / CACHE_NAME
    try:
        os.write(fd, str(os.getpid()).encode())
        from ..explorer import query as Q
        snap = Q.load_snapshot(root, generation=generation)
        bounded = bool(runs) or bool(keys)
        if authority_keys and not bounded:
            raise C.DIError("bad_value", "authority computation requires explicit runs or keys scope")
        if bounded:
            scope, pilots = set(), []
        else:
            scope, pilots = _scope(root, snap, families)
        manifest_inputs = _load_manifests(root, manifests)

        # 1. lineage edges (snapshot + run.json only)
        edges = LG.edges(snap, root)

        # 2. scoped hosts, unit coordinates and descriptors
        if bounded:
            scope_rows, raw_scope_rows, scope_info = _bounded_scope(snap, runs, keys)
            pilots = []
        else:
            scope_rows = [o for o in snap.obs if o.get("family") in scope
                          and not o.get("dup_of") and o.get("exclusion") is None]
            for key in pilots:
                if key in snap.by_key and key not in {o["key"] for o in scope_rows}:
                    scope_rows.append(snap.obs[snap.by_key[key]])
            raw_scope_rows = [o for o in snap.obs if o.get("family") in scope]
            scope_info = {
                "mode": "families_pilots", "runs": [], "keys": [],
                "families": sorted(scope), "n_rows": len(scope_rows),
                "n_designs": len({o.get("design_hash") for o in scope_rows}),
                "n_raw_occurrences": len(raw_scope_rows),
            }
        scope_keys = [o["key"] for o in scope_rows]
        disk_cache = D.load_cache(cache_path)
        cache_entries = dict(disk_cache.get("entries") or {})
        desc: dict[str, dict] = {}
        host_by_key: dict[str, _Host] = {}
        cache_hits = computed = 0
        import threading
        lock_mem = threading.Lock()

        def task(row):
            return _descriptor_task(root, snap, row, cache_entries, lock_mem)

        rows_by_key = {o["key"]: o for o in snap.obs}
        with ThreadPoolExecutor(max_workers=max(1, int(workers))) as pool:
            for key, entry, was_cached, host in pool.map(
                    task, [rows_by_key[k] for k in scope_keys]):
                # Geometry cache entries are design-scoped; acoustic convention and
                # grid belong to each observation and must never leak through cache hits.
                row = rows_by_key[key]
                desc[key] = {**entry, "observation_family": row.get("family"),
                             "conv_key": (row.get("features") or {}).get("conv_key"),
                             "grid": row.get("grid")}
                host_by_key[key] = host
                if entry.get("cache_key"):
                    with lock_mem:
                        cache_entries[entry["cache_key"]] = entry
                cache_hits += int(was_cached)
                computed += int(not was_cached)
        counts_desc = Counter(entry.get("status") for entry in desc.values())

        # Geometric authority is deliberately bounded to explicitly named observations.
        # Never infer it for a whole run/family or compute it on an HTTP request.
        authority_entries = {}
        for key in dict.fromkeys(authority_keys or []):
            if key not in scope_keys:
                raise C.DIError("bad_value", f"authority key outside index scope: {key}")
            host = O._host_uncached(snap, root, {"key": key})
            if not host.get("ok"):
                authority_entries[key] = {"status": "refused", "reason": host.get("reason")}
            elif not host.get("seed_gate"):
                authority_entries[key] = {"status": "refused", "reason": "parent_seed_mismatch"}
            elif not host.get("record_ok"):
                authority_entries[key] = {"status": "refused",
                                          "reason": host.get("record_reason") or "record_unavailable"}
            else:
                try:
                    identity = O.authority_identity(host)
                    table = O.compute_authority(host["space"], host["cfg"])
                    if O.authority_identity(host) != identity:
                        raise ValueError("authority inputs changed during computation")
                    authority_entries[key] = {"status": "ok", "identity": identity, "table": table}
                except Exception as exc:
                    authority_entries[key] = {"status": "refused", "reason":
                                              f"{type(exc).__name__}: {str(exc)[:200]}"}
        authority_data = {"schema": O.AUTHORITY_INDEX_SCHEMA, "generation": generation,
                          "entries": authority_entries}

        # 3. P2 mining from the same host resolution (unit coordinates)
        p2_rows: list[dict] = []
        for row in scope_rows:
            if row.get("dup_of") or row.get("exclusion") is not None:
                continue
            host = host_by_key.get(row["key"]) or _resolve_host(root, snap, row)
            if host.error or host.x is None or host.space is None:
                continue
            p2_rows.append({
                "key": row["key"], "run": row.get("run"), "tier": row.get("tier"),
                "family": row.get("family"), "grid": row.get("grid"),
                "conv_key": (row.get("features") or {}).get("conv_key"),
                "brief_sha": host.brief_sha,
                "x": host.x, "keys": list(host.space.keys()),
                "outcome": LG.outcome_category(row),
            })
        p2, p2_excluded = mine_p2(p2_rows)

        # 4. P1 controlled arms (resolved against this generation, attributed only when the
        #    recorded knob diff isolates one operator by the same dominance rule)
        p1: list[dict] = []
        p1_excluded = Counter()
        coord = {r["key"]: r for r in p2_rows}

        def _enrich(ent: dict) -> None:
            a, b = coord.get(ent["reference"]), coord.get(ent["changed"])
            if not a or not b or a["keys"] != b["keys"] or not a["x"] or not b["x"]:
                ent["operator_basis"] = "no unit coordinates for both arms"
                return
            dx = [float(y) - float(x) for x, y in zip(a["x"], b["x"])]
            mag = [abs(d) for d in dx]
            dom = max(range(len(mag)), key=lambda k: (mag[k], -k))
            step = mag[dom]
            other = max((m for k, m in enumerate(mag) if k != dom), default=0.0)
            if step >= 0.02 and other <= 0.1 * step:
                knob = a["keys"][dom]
                ent["operator"] = f"knob:{knob}"
                ent["delta"] = {knob: round(step, 9)}
                ent["dominance"] = {"dominant_knob": knob,
                                    "dominant_unit_step": round(step, 9),
                                    "max_other_unit_step": round(other, 9),
                                    "ratio": round(other / step, 9)}
                ent["operator_basis"] = ("measured knob diff at the arms' own points "
                                         "(dominance rule)")
            else:
                ent["operator_basis"] = ("multi-knob or below-dominance experiment; no "
                                         "single-operator attribution")

        for man in manifest_inputs:
            entries, exc = P._p1_entries(snap, man)
            for ent in entries:
                _enrich(ent)
            p1.extend(entries)
            for e in exc:
                p1_excluded[e["reason"]] += e.get("n", 1)
        for ent in p1:
            edges.append({"src": ent["changed"], "src_kind": "key", "dst": ent["reference"],
                          "dst_kind": "key", "relationship": "controlled_arm",
                          "evidence": {"source": "experiment_manifest",
                                       "path": (ent.get("setup") or {}).get("manifest"),
                                       "field": "arms"},
                          "compat": ent.get("compatibility") or {},
                          "experiment_id": ent.get("experiment_id"), "role": ent.get("role"),
                          "manifest": (ent.get("setup") or {}).get("manifest")})
        edges.sort(key=lambda e: (e["relationship"], e["src"], e["dst"]))

        # 5. cohorts and P3 neighbours
        cohorts = _cohort_stats(desc)
        p3 = _p3_neighbours(desc, cohorts)

        # 6. manifest inputs/code/counts
        claims = sorted((root / "docs/knowledge/claims").glob("*.md"))
        sidecars = sorted((root / "examples/explorer").glob("*.explorer.json")) \
            if (root / "examples/explorer").is_dir() else []
        snap_file = Path(snap.path)
        manifest = {
            "schema": MANIFEST_SCHEMA, "generation": generation,
            "snapshot_content_identity": (snap.meta or {}).get("content_identity"),
            "inputs": {
                "snapshot_sha256": _sha256_file(snap_file) if snap_file.is_file() else None,
                "curves_sha256": (snap.meta or {}).get("curves_sha256"),
                "claims_listing_sha256": _listing_digest(claims, root),
                "launchpad_sidecars_sha256": _listing_digest(sidecars, root),
                "manifests": [{"kind": m.get("kind"), "path": m.get("path"),
                               "status": m.get("status") or "ok",
                               "reason": m.get("reason")} for m in manifest_inputs],
                "descriptor_cache": {"path": CACHE_NAME, "entries": len(cache_entries)},
                "authority": {"digest": C.digest(authority_data), "keys": list(authority_entries)},
                "scope": scope_info,
            },
            "code": {
                "git_head": _git_head(root), "rulebook": C.RULEBOOK_VERSION,
                "sampler_version": "record-v2.0", "descriptor_version": D.DESCRIPTOR_VERSION,
                "operator_version": O.OPERATOR_VERSION, "builder": BUILDER_VERSION,
            },
            "counts": {
                "occurrences": len(snap.obs), "representatives": len(LG.representative_keys(snap)),
                "scope_families": scope_info["families"], "pilot_keys": pilots,
                "scope_observations": len(scope_rows),
                "scope": {k: scope_info[k] for k in ("mode", "n_rows", "n_designs",
                                                     "n_raw_occurrences")},
                "descriptors": dict(sorted(counts_desc.items())),
                "descriptor_cache": {"hits": cache_hits, "computed": computed},
                "edges": LG.summarize(edges)["by_relationship"],
                "p1": len(p1), "p2": len(p2), "p3": len(p3),
                "p1_excluded": dict(p1_excluded), "p2_excluded": dict(p2_excluded),
            },
            "built_utc": _utc(), "builder_argv": list(sys.argv),
            "rulebook": C.RULEBOOK_VERSION,
        }
        manifest = C.make_index_manifest(manifest)
        digest_payload = json.loads(json.dumps(manifest))
        digest_payload.get("counts", {}).pop("descriptor_cache", None)
        manifest["manifest_digest"] = C.digest(
            digest_payload,
            _extra_exempt=("manifest_digest", "built_utc", "builder_argv", "wall_s", "rss_mb"))
        index = Index(root=root, generation=generation, directory=target, manifest=manifest,
                      edges=edges, p1=p1, p2=p2, p3=p3, descriptors=desc, cohorts=cohorts)
        # 7. census from the in-memory index (no extra scan)
        try:
            from .census import census as run_census
            index.census = run_census(snap, root, index)
        except Exception as exc:  # noqa: BLE001 - the index is still usable without the census
            index.census = {"schema": C.SCHEMAS["census"], "generation": generation,
                            "funnel": {}, "breakdowns": {}, "exclusions": {},
                            "thresholds": {}, "notes": [f"census failed: {type(exc).__name__}: "
                                                        f"{str(exc)[:200]}"]}
        # 8. publish atomically
        tmp.mkdir(parents=True)
        _write_gz_json(tmp / "lineage.json.gz", {"schema": "di-lineage-edges-v1", "edges": edges})
        _write_gz_json(tmp / "pairs.json.gz", {"schema": "di-index-pairs-v1", "p1": p1, "p2": p2})
        _write_gz_json(tmp / "descriptors.json.gz",
                       {"schema": "di-index-descriptors-v1", "descriptors": desc,
                        "cohorts": cohorts, "p3": p3})
        _write_gz_json(tmp / "authority.json.gz", authority_data)
        _write_json(tmp / "census.json", index.census)
        _write_json(tmp / "MANIFEST.json", manifest)
        _fsync_dir(tmp)
        old = None
        if target.exists():
            if not replace:
                raise FileExistsError(f"companion index {target} already exists; use replace=True")
            old = out_parent / f"{generation}.old-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
            n = 1
            while old.exists():
                old = out_parent / f"{generation}.old-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{n}"
                n += 1
            os.replace(target, old)
        try:
            os.replace(tmp, target)
        except OSError:
            # Windows cannot replace a non-empty directory in place. If publication
            # fails after moving the previous generation aside, restore it.
            if old is not None and old.exists() and not target.exists():
                os.replace(old, target)
            raise
        _fsync_dir(out_parent)
        # 9. persist the descriptor cache (outside the atomic dir; rebuildable)
        D.store_cache(cache_path, cache_entries)
        manifest["wall_s"] = round(time.perf_counter() - t0, 3)
        manifest["rss_mb"] = _rss_mb()
        _write_json(target / "MANIFEST.json", manifest)
        return {**manifest, "path": str(target), "scope": scope_info}
    finally:
        try:
            os.close(fd)
        except OSError:
            pass
        try:
            lock.unlink()
        except OSError:
            pass
        if tmp.exists():
            import shutil
            shutil.rmtree(tmp, ignore_errors=True)


def _load_manifests(root: Path, manifests) -> list[dict]:
    if manifests is None:
        return P.discover_manifests(root)
    out = []
    for man in manifests:
        if isinstance(man, (str, Path)):
            path = Path(man)
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except Exception as exc:  # noqa: BLE001
                out.append({"kind": "unknown", "status": "error",
                            "reason": f"{type(exc).__name__}: {str(exc)[:200]}"})
                continue
            kind = data.get("kind")
            if kind not in P.ADAPTERS:
                out.append({"kind": kind, "status": "refused",
                            "reason": f"unknown manifest kind {kind!r}"})
                continue
            try:
                out.append(P.ADAPTERS[kind](data, path=path.as_posix()))
            except P.ManifestRefused as exc:
                out.append({"kind": kind, "status": "refused", "reason": exc.reason,
                            "detail": str(exc)})
        elif isinstance(man, dict):
            out.append(man)
    return out


# --------------------------------------------------------------------------- load

def load(root, generation: str) -> Index | None:
    """Load a published index, or ``None`` when absent; a generation mismatch is refused."""
    target = Path(root).resolve() / INDEX_DIR / generation
    mpath = target / "MANIFEST.json"
    if not mpath.is_file():
        return None
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    if manifest.get("generation") != generation:
        raise C.DIError("bad_value",
                        f"companion index at {target} declares generation "
                        f"{manifest.get('generation')!r}, not {generation!r}")
    def _read(name, key, default):
        p = target / name
        if not p.is_file():
            return default
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            return json.load(fh).get(key, default)

    index = Index(root=Path(root).resolve(), generation=generation, directory=target,
                  manifest=manifest,
                  edges=_read("lineage.json.gz", "edges", []),
                  p1=_read("pairs.json.gz", "p1", []),
                  p2=_read("pairs.json.gz", "p2", []),
                  p3=_read("descriptors.json.gz", "p3", {}),
                  descriptors=_read("descriptors.json.gz", "descriptors", {}),
                  cohorts=_read("descriptors.json.gz", "cohorts", {}))
    cpath = target / "census.json"
    if cpath.is_file():
        try:
            index.census = json.loads(cpath.read_text(encoding="utf-8"))
        except ValueError:
            index.census = None
    return index


__all__ = ["BUILDER_VERSION", "INDEX_DIR", "CACHE_NAME", "MANIFEST_SCHEMA", "Index", "build",
           "load", "mine_p2"]
