"""Incremental live index over every stored design occurrence (WP2, plan 2026-12-08).

The published generation (``build.py``) is a point-in-time artifact: a solve that finishes after
the build is invisible until someone runs the builder again. This module keeps a *derived* SQLite
index that follows ``runs/`` instead, so the Explorer can answer from every finished solve within a
minute and account for every design folder that it cannot score.

Design (plan section 5.2):

* **One writer.** The indexer holds an operating-system file lock (``live.lock``) so a crashed
  process releases it; a second indexer starts nothing and a second GUI only reads. SQLite runs in
  WAL mode beside the lock file under ``runs/explorer/``, local disk only.
* **Source of truth is the folder.** A design folder is ``<tier>/designs/<hash>/``; its evidence is
  read with :func:`archive.read_occurrence`, exactly like the builder. Nothing is pooled across
  tiers, runs or studies.
* **Finished mark is ``metrics.json``** (``evaluate.py`` writes ``response.npz`` then
  ``metrics.json``, each atomically). A folder without it is ``pending`` while its run is still
  active and is re-checked on every sweep, because the parent folder's mtime will not change twice.
  ``status.json`` with ``ok: false``, or a failed ``search.ndjson`` row, is ``failed``.
* **States partition every folder.** ``scorable`` (grid covers the 700 Hz-8 kHz goal band),
  ``band_short`` (does not), ``duplicate`` (same physical solve and identical stored curves as a
  lexicographically earlier key; the earlier key stays the head), ``no_metrics``, ``refused`` (a
  cheap refusal: invalid geometry/envelope, mesh too large), ``failed`` (solve or worker failure),
  ``pending``, ``error``. Counts and reasons are served to the page, so a folder is never silently
  dropped.
* **Sweep levels** mirror the measured costs in the plan: ``active`` (tiers touched in the last
  :data:`ACTIVE_WINDOW_S` seconds, plus every pending row) every ~10 s, ``folders`` (the whole tier
  and folder list) every ~60 s, ``full`` (every evidence file re-stat) at start and once a day.
* **Revisions.** A content digest over the stored rows is the revision. It increments only when
  stored content changes, so the GUI can say "up to date" and "N new horns since your revision"
  without reordering a page the owner is reading.
* **Crash safety.** Work commits in batches of :data:`BATCH`; every write is an idempotent upsert.
  A file that fails to parse three times stays ``error`` with its message and never blocks the rest.
  The database is derived: deleting it only costs a rebuild.

Scoring stays where it was: curves are stored per frequency grid and ranked by the existing query
engine (:meth:`query.Snapshot.from_state`). Goal briefs and profiles are WP3.

Response-derived features (features-v1: main-lobe width and censoring, detached-lobe level, DI,
balloon lobes, Re(z_throat)) are derived from the stored ``response.npz`` with
:func:`features.derive` and carried in ``features_blob``/``features_json``, so the live snapshot
answers every published feature filter the same way the builder's generation does. Derivation is
never done inside :func:`snapshot`: that path only decodes stored columns. ``backfill_features()``
(or ``live --backfill-features``) fills rows indexed before the columns existed.

``seal()`` publishes an immutable generation with the proven builder (``build.build``) and records
which revision it sealed. It re-reads the sources rather than copying the database, so the sealed
generation is byte-for-byte what every reader already understands; the live index never has to
write a snapshot format of its own.

Nothing here imports a solver, mesher or ``DatasetStore``; the only writes are under
``runs/explorer``.
"""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
import threading
import time
import zlib
from datetime import datetime, timezone
from pathlib import Path

LIVE_SCHEMA = "horn_explorer_live_v1"
#: State-classification and dedup logic identity. A change here forces a deep re-read of every
#: stored folder on the next sweep, because the stored rows were classified by the older rule.
LIVE_LOGIC = "sig-v2;states-v1;dedup=physical_id+curves;band=<=900&>=7500;refusal-by-status-prefix"
DB_NAME = "live.db"
LOCK_NAME = "live.lock"
#: Commit every this many occurrence upserts; a crash repeats at most one batch.
BATCH = 100
#: Tier table column order, shared by the reader and the row writer.
TIER_COLS = ("tier_root", "run", "tier", "method", "method_source", "family", "objective_version",
             "brief_name", "config_name", "driver_exit_radius_mm", "source_cap", "symmetry",
             "distance_m", "generator", "run_status", "config_sha", "designs_mtime_ns", "updated_utc")
#: A tier whose directory changed within this window is swept at the "active" level.
ACTIVE_WINDOW_S = 1800
#: A parse failure is retried this many sweeps before the row stays ``error``.
MAX_PARSE_FAILURES = 3
#: Grid coverage of the owner's 700 Hz-8 kHz goal band, mirroring ``query.Snapshot._home_goal``:
#: a stored grid can answer the goal only if it has a bin at or below 900 Hz and one at or above
#: 7.5 kHz (the last stored bin may be a hair over 8 kHz).
BAND_MIN_HZ, BAND_MAX_HZ = 900.0, 7500.0
STATES = ("scorable", "band_short", "duplicate", "no_metrics", "refused", "failed", "pending", "error")
#: Response-derived arrays stored per occurrence, named exactly as the published generation's
#: per-grid arrays (``build.FEATURE_ARRAYS``). ``fdi`` is ``features.derive``'s ``di``: the stored
#: name avoids colliding with the curve column ``di`` (band DI). Order is part of the blob identity.
FEATURE_ARRAYS = ("ml_h", "ml_v", "ml_h_cens", "ml_v_cens", "cut_out_h", "cut_out_v", "fdi", "lobe_out",
                  "islands", "re_z")
#: array name -> ``features.derive`` key (only where the names differ).
_FEAT_SRC = {"fdi": "di"}
#: The observation ``features`` block, field for field what ``build._derive_features`` writes.
_OBS_FEATURE_KEYS = ("status", "schema", "method", "conv_key", "reasons", "balloon_grid",
                     "loading_onset_hz", "loading_status", "distance_m", "source_motion_recorded",
                     "source_motion", "source_motion_basis")
#: Rows per derivation chunk, mirroring ``build._derive_features`` (250 files per worker task).
FEATURE_CHUNK = 250
#: ``status.json`` error prefixes that are cheap refusals (the shape or mesh was rejected before a
#: solve), not solver failures. The prefix is the recorder's own envelope class, never invented here.
_REFUSAL_PREFIXES = ("invalid_geometry", "invalid_envelope", "invalid_params", "mesh_too_large",
                     "refused", "cheap_refusal")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE IF NOT EXISTS tiers (
    tier_root TEXT PRIMARY KEY, run TEXT, tier TEXT, method TEXT, method_source TEXT,
    family TEXT, objective_version TEXT, brief_name TEXT, config_name TEXT,
    driver_exit_radius_mm REAL, source_cap TEXT, symmetry TEXT, distance_m REAL,
    generator TEXT, run_status TEXT, config_sha TEXT, designs_mtime_ns INTEGER, updated_utc TEXT
);
CREATE TABLE IF NOT EXISTS occurrences (
    key TEXT PRIMARY KEY, run TEXT, tier TEXT, design_hash TEXT,
    state TEXT NOT NULL, reason TEXT, base_state TEXT,
    metrics_sha TEXT, sig TEXT, sig_deep TEXT, physical_id TEXT, response_digest TEXT, dup_of TEXT,
    response_conflict INTEGER NOT NULL DEFAULT 0,
    dims_json TEXT, scalars_json TEXT, curves_blob BLOB, grid TEXT,
    features_blob BLOB, features_json TEXT, features_sig TEXT,
    native_j REAL, n_dof INTEGER, has_response INTEGER, has_mesh INTEGER,
    method TEXT, family TEXT, brief_name TEXT, driver_exit_radius_mm REAL, distance_m REAL,
    parse_failures INTEGER NOT NULL DEFAULT 0,
    added_revision INTEGER NOT NULL DEFAULT 0, updated_revision INTEGER NOT NULL DEFAULT 0,
    updated_utc TEXT
);
CREATE INDEX IF NOT EXISTS occurrences_state ON occurrences(state);
CREATE INDEX IF NOT EXISTS occurrences_run ON occurrences(run);
CREATE INDEX IF NOT EXISTS occurrences_physical ON occurrences(physical_id);
CREATE INDEX IF NOT EXISTS occurrences_grid ON occurrences(grid);
"""


class LiveIndexBusy(RuntimeError):
    """Another indexer holds the operating-system lock."""


class LiveIndexError(RuntimeError):
    """The live database is unusable and should be rebuilt."""


# ------------------------------------------------------------------ small helpers

def _utc() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _fin(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if f == f and f not in (float("inf"), float("-inf")) else None


def _sha_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _db_path(root: Path, out_dir) -> Path:
    # ``HORNLAB_EXPLORER_DB`` lets a development GUI read a database kept outside the checkout
    # (e.g. while a night run owns the main tree) without writing a derived file into it.
    env = os.environ.get("HORNLAB_EXPLORER_DB")
    if env:
        return Path(env)
    out = Path(out_dir)
    out = (Path(root) / out) if not out.is_absolute() else out
    return out / DB_NAME


def _connect(db: Path, *, writable: bool = True) -> sqlite3.Connection:
    if writable:
        db.parent.mkdir(parents=True, exist_ok=True)
        con = sqlite3.connect(str(db), timeout=10.0, isolation_level=None)
        con.execute("PRAGMA journal_mode=WAL")
        con.execute("PRAGMA synchronous=NORMAL")
    else:
        if not db.is_file():
            raise LiveIndexError(f"no live index at {db}")
        con = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=5.0)
    con.execute("PRAGMA busy_timeout=5000")
    return con


class IndexerLock:
    """One-writer gate as an OS lock: the kernel drops it when the process dies.

    A plain file (today's ``build.lock``) survives a crash and blocks every later run; this does
    not. The file is only the lock target, never a busy flag.
    """

    def __init__(self, path: Path):
        self.path = Path(path)
        self._fh = None

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        fh = open(self.path, "a+b")
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
            else:  # pragma: no cover - the project runs on Windows; kept for CI on Linux
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            fh.close()
            raise LiveIndexBusy(f"another Explorer indexer holds {self.path}") from exc
        self._fh = fh
        return self

    def __exit__(self, *exc):
        fh, self._fh = self._fh, None
        if fh is None:
            return False
        try:
            if os.name == "nt":
                import msvcrt
                fh.seek(0)
                msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
            else:  # pragma: no cover
                import fcntl
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
        finally:
            fh.close()
        return False


# ------------------------------------------------------------------ tier metadata (R8)

def _tier_config(tier: Path) -> dict:
    """Recorded brief identity from ``config.yaml`` (R8: the snapshot's brief field is empty).

    ``run.json`` carries no brief name for v11 solves; the name lives in ``config.yaml``. A missing
    or unreadable config is recorded as ``None``, never guessed.
    """
    p = tier / "config.yaml"
    try:
        import yaml
        d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError, ImportError):
        return {}


def _tier_row(root: Path, tier: Path, ctx: dict, method: str, method_source: str, prev: dict | None = None) -> dict:
    # The config digest decides reuse BEFORE the YAML parse: parsing every tier's config on every
    # 60 s sweep was 270 s of a 300 s sweep (measured with cProfile, 2026-12-09).
    cfg_sha = None
    try:
        cfg_sha = hashlib.sha256((tier / "config.yaml").read_bytes()).hexdigest()
    except OSError:
        pass
    try:
        dmt = (tier / "designs").stat().st_mtime_ns
    except OSError:
        dmt = None
    if prev is not None and prev.get("config_sha") == cfg_sha \
            and prev.get("run_status") == ctx.get("run_status") \
            and prev.get("method") == method and prev.get("method_source") == method_source:
        out = dict(prev)
        out["designs_mtime_ns"] = dmt
        out["updated_utc"] = _utc()
        return out
    cfg = _tier_config(tier)
    brief = cfg.get("brief") if isinstance(cfg.get("brief"), dict) else {}
    target = cfg.get("target") if isinstance(cfg.get("target"), dict) else {}
    driver = brief.get("driver") if isinstance(brief.get("driver"), dict) else {}
    source = brief.get("source") if isinstance(brief.get("source"), dict) else {}
    solve = cfg.get("solve") if isinstance(cfg.get("solve"), dict) else {}
    gen = cfg.get("generator") if isinstance(cfg.get("generator"), dict) else {}
    radius = _fin(driver.get("exit_radius_mm"))
    if radius is None:
        radius = _fin(target.get("driver_exit_radius_mm"))
    return {
        "tier_root": ctx["tier_root"], "run": ctx["tier_root"], "tier": ctx["tier"],
        "method": method, "method_source": method_source,
        "family": ctx.get("family") or gen.get("name"),
        "objective_version": str(ctx.get("objective_version")) if ctx.get("objective_version") is not None else None,
        "brief_name": brief.get("name") or ctx.get("config_name"),
        "config_name": ctx.get("config_name"),
        "driver_exit_radius_mm": radius,
        "source_cap": source.get("cap"),
        "symmetry": brief.get("symmetry"),
        "distance_m": _fin(solve.get("distance_m")),
        "generator": gen.get("name"),
        "run_status": ctx.get("run_status"),
        "config_sha": cfg_sha,
        "designs_mtime_ns": dmt,
        "updated_utc": _utc(),
    }


# ------------------------------------------------------------------ state and signature

def _folder_sig(ddir: Path, *, deep: bool) -> str:
    """Cheap identity of a design folder.

    ``deep`` stats every evidence file (start, daily, and any folder whose directory mtime moved);
    otherwise only the directory mtime is used, which is enough to notice a new or rewritten folder
    between deep sweeps.
    """
    parts = []
    if deep:
        for n in ("metrics.json", "mesh_meta.json", "status.json", "response.npz", "mesh.msh"):
            try:
                st = (ddir / n).stat()
                parts.append([n, st.st_size, st.st_mtime_ns])
            except OSError:
                parts.append([n, None, None])
    else:
        st = ddir.stat()
        parts.append([".", st.st_mtime_ns])
    return json.dumps(parts, separators=(",", ":"))


def _curve_digest(curves: dict) -> str:
    return hashlib.sha256(json.dumps([curves.get(k) for k in
                                      ("freqs_hz", "bw_h_deg", "bw_v_deg", "di_db")]).encode()).hexdigest()[:16]


def _band_covered(curves: dict) -> bool:
    f = curves.get("freqs_hz") or []
    vals = [x for x in f if x is not None]
    if len(vals) < 2:
        return False
    return min(vals) <= BAND_MIN_HZ and max(vals) >= BAND_MAX_HZ


def _status_ok(ddir: Path) -> tuple[bool | None, str]:
    p = ddir / "status.json"
    if not p.is_file():
        return None, ""
    try:
        s = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None, "status.json unreadable"
    if isinstance(s, dict) and s.get("ok") is False:
        return False, str(s.get("error") or "status.json ok=false")[:200]
    return True, ""


def _failure_state(err: str) -> str:
    return "refused" if str(err).lstrip().lower().startswith(_REFUSAL_PREFIXES) else "failed"


def _base_state(occ: dict, nd_row: dict | None, ddir: Path, tier_status: str | None) -> tuple[str, str]:
    """The measurement state, before duplicate folding. Every branch carries a reason."""
    if not occ.get("metrics_ok"):
        ok, err = _status_ok(ddir)
        if ok is False:
            return _failure_state(err), f"status.json ok=false: {err}" if err else "status.json ok=false"
        if isinstance(nd_row, dict) and nd_row.get("ok") is False:
            e = str(nd_row.get("error") or "solve failed")[:200]
            return _failure_state(e), f"search.ndjson: {e}"
        if (tier_status or "").lower() in ("running", "queued", "started", "pending"):
            return "pending", f"no metrics.json yet; run is {tier_status}"
        return "no_metrics", "no metrics.json and no failure recorded"
    if not _band_covered(occ.get("curves") or {}):
        return "band_short", f"stored grid does not cover {BAND_MIN_HZ:.0f}-{BAND_MAX_HZ:.0f} Hz"
    return "scorable", ""


def _encode_curves(curves: dict) -> bytes:
    return zlib.compress(json.dumps(curves, separators=(",", ":")).encode("utf-8"), 6)


def _decode_curves(blob) -> dict | None:
    if not blob:
        return None
    try:
        return json.loads(zlib.decompress(blob).decode("utf-8"))
    except (OSError, ValueError, zlib.error):
        return None


# ------------------------------------------------------- response features (features-v1)
#
# The live index carries the same response-derived arrays as a published generation, so every
# feature filter and ranking answers over live rows identically. Derivation is ``features.derive``
# (read-only, zero BEM); only the *storage* lives here: a zlib-compressed float64 matrix with the
# grid identity and the observation ``features`` block beside it in ``features_json``.
#
# ``snapshot()`` only decodes these columns - it never opens a response file or the archive.

def _size_block(ddir: Path) -> dict | None:
    """The archive size block for a folder read outside a sweep (backfill): scope re-read from disk.

    Only ``scope`` is consulted by queries (``size_basis=recorded_scope``); the wording mirrors
    ``archive.read_occurrence``'s block so a backfilled row and a swept row say the same thing.
    """
    from . import archive as A
    meta = A._json(ddir / "mesh_meta.json")
    status = A._json(ddir / "status.json")
    if meta is None and status is None:
        return None
    scope, scope_src = A._scope(meta, status)
    return {"scope": scope, "scope_source": scope_src, "reason": None,
            "basis": "mirrored solve-domain bbox; not a manufacturing envelope or product fit"}


def _feature_matrix(f: dict):
    """``features.derive`` output as a (len(FEATURE_ARRAYS), n_freqs) float64 matrix, or None.

    A missing/non-finite element is NaN, exactly the ``build.py`` ``vec()`` fallback; a derivation
    that did not succeed has no matrix at all (no blob is stored). The values are bit-identical to
    ``derive``'s lists because nothing is re-computed here.
    """
    import numpy as np
    freqs = f.get("freqs") if f.get("status") == "ok" else None
    if not isinstance(freqs, list) or not freqs:
        return None
    n = len(freqs)
    m = np.full((len(FEATURE_ARRAYS), n), np.nan)
    for i, k in enumerate(FEATURE_ARRAYS):
        v = f.get(_FEAT_SRC.get(k, k))
        if not isinstance(v, list) or len(v) != n:
            continue
        for j, x in enumerate(v):
            try:
                m[i, j] = float(x)
            except (TypeError, ValueError):
                pass                       # None / non-numeric stays NaN
    return m


def _encode_features(matrix) -> bytes | None:
    """zlib over the little-endian float64 bytes (the same family as ``curves_blob``)."""
    import numpy as np
    if matrix is None:
        return None
    a = np.ascontiguousarray(np.asarray(matrix, dtype="<f8"))
    if a.ndim != 2:
        return None
    return zlib.compress(a.tobytes(), 6)


def _decode_features(blob, n_arrays: int, n_freqs: int):
    """The inverse of :func:`_encode_features`; None when the bytes do not have that shape."""
    import numpy as np
    if not blob or n_arrays <= 0 or n_freqs <= 0:
        return None
    try:
        raw = zlib.decompress(blob)
    except zlib.error:
        return None
    if len(raw) != int(n_arrays) * int(n_freqs) * 8:
        return None
    return np.frombuffer(raw, dtype="<f8").reshape(int(n_arrays), int(n_freqs)).astype(float)


def _load_json(text):
    if not text:
        return None
    try:
        v = json.loads(text)
    except ValueError:
        return None
    return v if isinstance(v, dict) else None


def _reusable_features(text) -> bool:
    """True when a stored ``features_json`` was written by today's derivation.

    ``build.py``'s occurrence cache trusts a stored derivation only when
    ``f["schema"] == FEATURE_SCHEMA`` (build.py:232); the live row cache has the same obligation,
    because a deep signature says the *files* did not change, not that the derivation code did. The
    schema, the method version and the array set are all part of that identity: a row written by an
    older implementation (or an unparseable block) is re-derived instead of silently reused.
    """
    from ..metrics.acoustic_v2 import METHOD_VERSION
    from .features import FEATURE_SCHEMA
    fj = _load_json(text)
    if not isinstance(fj, dict):
        return False
    return (fj.get("schema") == FEATURE_SCHEMA
            and fj.get("method") == METHOD_VERSION
            and list(fj.get("arrays") or ()) == list(FEATURE_ARRAYS))


def _features_meta(f: dict, *, size: dict | None, blob_sha: str | None = None) -> dict:
    """``features_json``: grid identity for the blob, the obs ``features`` fields, and the size scope.

    The size block is captured here (at derivation time) rather than read by ``snapshot()``: the
    snapshot may only decode stored columns, and ``size_basis=recorded_scope`` must answer over live
    rows the way it answers over a published generation. ``blob_sha`` binds the stored arrays into
    the revision digest (``_bump_revision`` digests this JSON), so the page adopts new features.
    """
    ld = f.get("loading_default") or {}
    conv = f.get("conventions") or {}
    st = f.get("status", "missing")
    sm = conv.get("source_motion")
    freqs = f.get("freqs") if st == "ok" else None
    reasons = list(f.get("reasons") or [])
    if f.get("reason"):
        reasons.append(f["reason"])
    return {"v": 1,
            "schema": f.get("schema"),
            "arrays": list(FEATURE_ARRAYS),
            "n_freqs": len(freqs) if isinstance(freqs, list) else 0,
            "freqs_sha": _freqs_sha(freqs) if isinstance(freqs, list) and freqs else None,
            "blob_sha": blob_sha,
            "status": st, "method": f.get("method"), "conv_key": f.get("conv_key"),
            "conventions": f.get("conventions"), "balloon_grid": f.get("balloon_grid"),
            "reasons": reasons,
            "loading_onset_hz": ld.get("onset_hz"), "loading_status": ld.get("status"),
            "distance_m": conv.get("distance_m"),
            "source_motion_recorded": sm,
            "source_motion": sm or ("normal" if st == "ok" else None),
            "source_motion_basis": "recorded" if sm else ("inferred_pre_wp5_default" if st == "ok" else None),
            "size": dict(size) if isinstance(size, dict) and size else None}


def _freqs_sha(freqs):
    """The grid identity of a frequency list: the same ``archive.grid_id`` the curve grid uses."""
    from .archive import grid_id
    return grid_id(freqs)


def derive_features(root: Path, rows: list[dict], *, workers: int = 1, progress=None) -> dict:
    """Derive and store response features for occurrence rows **in place**.

    Modelled on ``build._derive_features``: same applicability rule (a stored response, no refusal),
    same 250-file chunks, same one-thread-per-worker environment before a pool is spawned. Each row
    is a dict carrying ``key``, ``has_response``, ``sig_deep`` and optionally ``size``; the function
    sets ``features_blob`` (None unless the derivation succeeded), ``features_json`` and
    ``features_sig`` (the deep signature this derivation belongs to).

    A derivation that refuses (missing/unreadable response) is a typed status, never an exception:
    the row keeps its honest ``features_json`` and no blob, and the batch continues.
    """
    from .features import FEATURE_SCHEMA, derive_many
    root = Path(root)
    rep = {"derived": 0, "skipped": 0, "failed": 0, "status": {}}
    todo: list[int] = []
    for i, r in enumerate(rows):
        r.setdefault("size", None)
        if not r.get("has_response"):
            r["features_blob"] = None
            r["features_json"] = json.dumps(
                {"v": 1, "schema": FEATURE_SCHEMA, "arrays": list(FEATURE_ARRAYS), "n_freqs": 0,
                 "freqs_sha": None, "status": "missing_response", "method": None, "conv_key": None,
                 "conventions": None, "balloon_grid": None,
                 "reasons": ["no stored response.npz for this folder"],
                 "loading_onset_hz": None, "loading_status": None, "distance_m": None,
                 "source_motion_recorded": None, "source_motion": None, "source_motion_basis": None,
                 "size": r["size"]}, sort_keys=True)
            r["features_sig"] = None
            rep["skipped"] += 1
            continue
        todo.append(i)
    if not todo:
        return rep
    chunks = [todo[k:k + FEATURE_CHUNK] for k in range(0, len(todo), FEATURE_CHUNK)]
    paths = [[str(root / rows[i]["key"] / "response.npz") for i in ch] for ch in chunks]

    def take(ch, results):
        for i, f in zip(ch, results):
            r = rows[i]
            f = f if isinstance(f, dict) else {"schema": FEATURE_SCHEMA, "status": "unreadable",
                                               "reason": "derivation returned no result"}
            st = f.get("status", "missing")
            rep["status"][st] = rep["status"].get(st, 0) + 1
            matrix = _feature_matrix(f)
            r["features_blob"] = _encode_features(matrix)
            r["features_json"] = json.dumps(
                _features_meta(f, size=r.get("size"),
                               blob_sha=(hashlib.sha256(r["features_blob"]).hexdigest()
                                         if r["features_blob"] is not None else None)),
                sort_keys=True, default=str)
            r["features_sig"] = r.get("sig_deep") or ""
            if r["features_blob"] is not None:
                rep["derived"] += 1
            else:
                rep["failed"] += 1
        if progress:
            progress({"features_derived": rep["derived"], "of": len(todo)})

    if workers and int(workers) > 1 and len(todo) > 500:
        for var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
            os.environ.setdefault(var, "1")
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(max_workers=int(workers)) as ex:
            for ch, res_ in zip(chunks, ex.map(derive_many, paths)):
                take(ch, res_)
    else:
        for ch, ps in zip(chunks, paths):
            take(ch, derive_many(ps))
    return rep


def _obs_features(fj: dict | None, *, has_response: bool) -> dict:
    """The observation ``features`` block: build.py's field set, read from the stored JSON only.

    A row with no stored derivation says so instead of pretending: ``missing_response`` when the
    folder has no ``response.npz``, ``not_indexed`` when it does but this index has not derived it
    yet. Both leave ``distance_m``/``source_motion`` unset, so a distance or source filter counts
    the row as unknown - exactly how a published row without features behaves.
    """
    if isinstance(fj, dict):
        return {k: fj.get(k) for k in _OBS_FEATURE_KEYS}
    if not has_response:
        reason = "no stored response.npz for this folder"
        st = "missing_response"
    else:
        reason = "response features not derived for this row yet; run live --backfill-features"
        st = "not_indexed"
    return {"status": st, "schema": None, "method": None, "conv_key": None, "reasons": [reason],
            "balloon_grid": None, "loading_onset_hz": None, "loading_status": None, "distance_m": None,
            "source_motion_recorded": None, "source_motion": None, "source_motion_basis": None}


def _feature_column(vec, n: int):
    """One row of a grid array, NaN-filled to ``n`` bins when absent (``build.py``'s ``vec()``)."""
    import numpy as np
    out = np.full(int(n), np.nan)
    if vec is not None and len(vec) == n:
        out[:] = vec
    return out


# ------------------------------------------------------------------ the indexer

class LiveIndex:
    """The derived SQLite index. Construct with a root; use as a context manager for writes."""

    def __init__(self, root: Path, *, out_dir="runs/explorer", runs_dir: str = "runs", db_path=None):
        self.root = Path(root).resolve()
        self.runs_dir = runs_dir
        self.out_dir = Path(out_dir)
        self.db = Path(db_path) if db_path is not None else _db_path(self.root, self.out_dir)
        self.con: sqlite3.Connection | None = None
        self.lock: IndexerLock | None = None

    # -- lifecycle -----------------------------------------------------------------
    def open(self, *, writable: bool = True) -> "LiveIndex":
        self.con = _connect(self.db, writable=writable)
        if writable:
            self.lock = IndexerLock(self.db.with_name(LOCK_NAME)).__enter__()
        self._init_schema(writable)
        return self

    def _init_schema(self, writable: bool):
        row = self.con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='meta'").fetchone()
        if row is None:
            if not writable:
                raise LiveIndexError(f"{self.db} has no live schema")
            self.con.executescript(_SCHEMA)
            self._set_meta("schema", LIVE_SCHEMA)
            self._set_meta("logic", LIVE_LOGIC)
            self._set_meta("revision", "0")
            self._set_meta("created_utc", _utc())
            return
        schema = self._get_meta("schema")
        if schema != LIVE_SCHEMA:
            raise LiveIndexError(f"{self.db} schema {schema!r}; delete it to rebuild as {LIVE_SCHEMA}")
        cols = {r[1] for r in self.con.execute("PRAGMA table_info(occurrences)")}
        for name, typ in (("sig_deep", "TEXT"), ("features_blob", "BLOB"), ("features_json", "TEXT"),
                          ("features_sig", "TEXT")):
            if name not in cols and writable:
                self.con.execute(f"ALTER TABLE occurrences ADD COLUMN {name} {typ}")
        tcols = {r[1] for r in self.con.execute("PRAGMA table_info(tiers)")}
        for name, typ in (("designs_mtime_ns", "INTEGER"),):
            if name not in tcols and writable:
                self.con.execute(f"ALTER TABLE tiers ADD COLUMN {name} {typ}")
        if writable:
            # per-tier key listing is the hot query of a cheap sweep; without this index SQLite
            # scans the whole occurrence table once per tier
            self.con.execute("CREATE INDEX IF NOT EXISTS occurrences_run ON occurrences(run)")

    def close(self):
        if self.con is not None:
            self.con.close()
            self.con = None
        if self.lock is not None:
            self.lock.__exit__(None, None, None)
            self.lock = None

    def __enter__(self):
        return self.open()

    def __exit__(self, *exc):
        self.close()
        return False

    # -- meta ----------------------------------------------------------------------
    def _get_meta(self, key: str, default=None):
        r = self.con.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return r[0] if r else default

    def _set_meta(self, key: str, value: str):
        self.con.execute("INSERT INTO meta(key, value) VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                         (key, str(value)))

    def revision(self) -> int:
        return int(self._get_meta("revision", "0"))

    # -- sweep ---------------------------------------------------------------------
    def sweep(self, *, level: str = "folders", progress=None) -> dict:
        """Run one sweep and commit. ``level`` is ``active``, ``folders`` or ``full``.

        Returns a bounded report; the authoritative state is in the database.
        """
        if level not in ("active", "folders", "full"):
            raise ValueError(f"unknown sweep level {level!r}")
        from . import archive as A

        t0 = time.perf_counter()
        phases: dict[str, float] = {}

        def mark(name: str, start: float):
            phases[name] = round(1000.0 * (time.perf_counter() - start), 1)

        now = time.time()
        deep = level == "full"
        if self._get_meta("logic") != LIVE_LOGIC:
            deep = True                       # classification rule changed: re-read every folder
            self.con.execute("UPDATE occurrences SET sig=''")
            self._set_meta("logic", LIVE_LOGIC)
        tiers = A.discover_tiers(self.root, self.runs_dir)
        mark("discover_ms", t0)
        regs: dict[str, dict] = {}
        pkg_registry: dict[str, str] = {}
        study_policy: dict[str, str | None] = {}
        regs_loaded = False

        def load_registries():
            nonlocal regs_loaded
            if regs_loaded:
                return
            regs_loaded = True
            for db in A.discover_registries(self.root, self.runs_dir):
                rid = A._rel(self.root, db)
                if rid in regs:
                    continue
                reg = regs[rid] = A.read_registry(self.root, db)
                study_policy.update(reg["studies"])
                for att in reg["attempts"]:
                    pkg_registry.setdefault((att.get("package_id") or "")[:16], rid)

        # A study package's label comes from its registry. The registry glob is expensive (33 s
        # over the archive), so it runs on the daily full sweep and when a study-package tier is
        # actually met - never on a routine folder sweep.
        if deep:
            load_registries()

        stored_tiers = {r[0]: dict(zip(TIER_COLS, r)) for r in
                        self.con.execute(f"SELECT {', '.join(TIER_COLS)} FROM tiers")}
        pending_keys = {r[0] for r in self.con.execute("SELECT key FROM occurrences WHERE state='pending'")}
        pending_by_tier: dict[str, list[str]] = {}
        pending_ancestors: set[str] = set()
        for k in pending_keys:
            pending_by_tier.setdefault(k.rsplit("/designs/", 1)[0], []).append(k)
            # Include nested tiers, preserving the old path-prefix check.
            parts = k.split("/")
            pending_ancestors.update("/".join(parts[:i]) for i in range(1, len(parts)))
        known = {r[0]: (r[1], r[2], r[3], r[4], r[5]) for r in self.con.execute(
            "SELECT key, sig, sig_deep, state, parse_failures, features_sig FROM occurrences")}
        seen: set[str] = set()
        report = {"level": level, "tiers": 0, "new": 0, "changed": 0, "pending_checked": 0,
                  "removed": 0, "errors": 0, "skipped_tiers": 0}
        batch: list[dict] = []
        swept_tiers: list[dict] = []
        t0_loop = time.perf_counter()

        for tier in tiers:
            try:
                tst = tier.stat().st_mtime
            except OSError:
                continue
            tier_root = A._rel(self.root, tier)
            active = level == "active"
            if active and (now - tst) > ACTIVE_WINDOW_S and tier_root not in pending_ancestors:
                report["skipped_tiers"] += 1
                continue
            report["tiers"] += 1
            prev_tier = stored_tiers.get(tier_root)
            if active and prev_tier is not None:
                trow = dict(prev_tier)
                method = trow["method"]
            else:
                ctx = A._tier_context(self.root, tier)
                if ctx.get("package_sha16") and prev_tier is None and not regs_loaded:
                    load_registries()      # a never-seen study tier needs its registry label
                if ctx["package_sha16"] and ctx["package_sha16"] in pkg_registry:
                    ctx["registry"] = pkg_registry[ctx["package_sha16"]]
                reg_policy = study_policy.get(ctx["study_id"]) if ctx.get("study_id") else None
                method, method_source = A.classify_method(ctx, reg_policy)
                trow = _tier_row(self.root, tier, ctx, method, method_source, prev_tier)
            # Active sweeps reuse stored metadata; other sweeps refresh its timestamp.
            if not (active and prev_tier is not None and trow == prev_tier):
                swept_tiers.append(trow)
            tier_kind = trow["tier"]
            # Cheap pass: when the tier's designs folder has not changed since the last folder
            # sweep, its folder list cannot have changed (a new design directory moves the designs
            # mtime). Only the tier's own pending folders are re-checked, by name, instead of
            # walking every design in a run that is still solving. A file written inside an
            # existing completed design directory is the daily deep sweep's job - the measured
            # trade-off in the plan.
            prev_dmt = prev_tier.get("designs_mtime_ns") if prev_tier else None
            cheap = (not deep and prev_tier is not None and prev_dmt is not None
                     and trow["designs_mtime_ns"] == prev_dmt)
            nd_rows = None

            def nd_row(h):
                """The tier's search.ndjson is read only when a folder actually needs it."""
                nonlocal nd_rows
                if nd_rows is None:
                    try:
                        nd_rows = A._ndjson_index(tier)
                    except OSError:
                        nd_rows = {}
                return nd_rows.get(h)

            if cheap:
                stored_keys = [r[0] for r in self.con.execute(
                    "SELECT key FROM occurrences WHERE run=?", (tier_root,))]
                seen.update(stored_keys)
                report["skipped_listing"] = report.get("skipped_listing", 0) + 1
                todo = pending_by_tier.get(tier_root, [])
                dnames = sorted(k.rsplit("/designs/", 1)[1] for k in todo)
                report["pending_checked"] += len(todo)
            else:
                try:
                    dnames = sorted(e.name for e in os.scandir(tier / "designs") if e.is_dir())
                except OSError:
                    dnames = []
                report["pending_checked"] += len(pending_by_tier.get(tier_root, ()))
            for h in dnames:
                ddir = tier / "designs" / h
                key = A._rel(self.root, ddir)
                seen.add(key)
                sig = _folder_sig(ddir, deep=False)
                prev = known.get(key)
                force = key in pending_keys
                prev_deep = prev[1] if prev else None
                # The shallow signature notices a new or rewritten folder cheaply; the deep one
                # notices an in-place metrics.json change on the daily sweep. A row without a deep
                # signature has never been parsed in full.
                deep_sig = _folder_sig(ddir, deep=True) if (deep or prev_deep is None or force) else prev_deep
                if prev is not None and prev[0] == sig and prev_deep == deep_sig:
                    continue
                nd = nd_row(h)
                occ = A.read_occurrence(self.root, ddir, nd)
                state, reason = _base_state(occ, nd, ddir, trow["run_status"])
                curves = occ.get("curves") or {}
                row = {
                    "key": key, "run": tier_root, "tier": tier_kind, "design_hash": h,
                    "state": state, "reason": reason, "base_state": state,
                    "metrics_sha": occ.get("metrics_sha256"), "sig": sig, "sig_deep": deep_sig,
                    "physical_id": occ.get("physical_id"),
                    "response_digest": _curve_digest(curves) if occ.get("metrics_ok") else None,
                    "dup_of": None, "response_conflict": 0,
                    "dims_json": json.dumps(occ.get("dims_mm")),
                    "scalars_json": json.dumps(occ.get("scalars") or {}),
                    "curves_blob": _encode_curves(curves) if curves.get("freqs_hz") else None,
                    "grid": _grid_of(curves),
                    "features_blob": None, "features_json": None, "features_sig": None,
                    "native_j": occ.get("native_j"), "n_dof": occ.get("n_dof"),
                    "has_response": int(bool(occ.get("has_response"))),
                    "has_mesh": int(bool(occ.get("has_mesh"))),
                    "method": method, "family": occ.get("family_row") or trow["family"],
                    "brief_name": trow["brief_name"],
                    "driver_exit_radius_mm": trow["driver_exit_radius_mm"],
                    "distance_m": trow["distance_m"],
                }
                # Response-derived features ride with the row (WP3+ parity): derived here for a new
                # or changed folder whose stored derivation is not for this deep signature, exactly
                # like build.py derives for the representative observations it is about to publish.
                # A re-read that leaves the deep signature alone reuses the stored derivation *only*
                # when it was written by today's derivation (same schema, method and array set), so a
                # cheap folder sweep neither pays for unchanged responses nor keeps a stale one.
                row["size"] = occ.get("size")
                reused = False
                if prev is not None and prev[4] == deep_sig and deep_sig:
                    stored = self.con.execute(
                        "SELECT features_blob, features_json, features_sig FROM occurrences "
                        "WHERE key=?", (key,)).fetchone()
                    if stored is not None and _reusable_features(stored[1]):
                        (row["features_blob"], row["features_json"], row["features_sig"]) = stored
                        reused = True
                if not reused:
                    frep = derive_features(self.root, [row], workers=1)
                    report["features_derived"] = report.get("features_derived", 0) + frep["derived"]
                    report["features_refused"] = report.get("features_refused", 0) + frep["failed"]
                row.pop("size", None)
                if prev is None:
                    report["new"] += 1
                elif prev[0] != sig or prev[1] != deep_sig or prev[2] != state:
                    report["changed"] += 1
                if state == "error":
                    report["errors"] += 1
                batch.append(row)
                if len(batch) >= BATCH:
                    self._upsert(batch, trow)
                    batch.clear()
                if progress and (report["new"] + report["changed"]) % 1000 == 0:
                    progress(report)

        if batch:
            self._upsert(batch, None)
        for trow in swept_tiers:
            self._upsert_tier(trow)
        mark("tiers_ms", t0_loop)

        # removals: a folder that disappeared from a swept tier is dropped from the index. Only do
        # this on a full folder sweep of every tier, never on an "active" sweep which skipped tiers.
        if level in ("folders", "full"):
            for key in known.keys() - seen:
                self.con.execute("DELETE FROM occurrences WHERE key=?", (key,))
                report["removed"] += 1

        # Folding and the content digest are only meaningful when a row actually moved. Skipping
        # them keeps a quiet 60 s sweep to a stat/stat-only pass.
        t_fold = time.perf_counter()
        if report["new"] or report["changed"] or report["removed"]:
            self._fold_duplicates()
            revision = self._bump_revision()
        else:
            revision = self.revision()
        mark("fold_and_revision_ms", t_fold)
        self._set_meta("last_scan_utc", _utc())
        self._set_meta("last_sweep_level", level)
        if level in ("folders", "full"):
            self._set_meta("last_folder_sweep_utc", _utc())
        if level == "full":
            self._set_meta("last_full_sweep_utc", _utc())
        report.update({"revision": revision, "seconds": round(time.perf_counter() - t0, 2),
                       "timing_ms": phases})
        return report

    def _upsert(self, rows: list[dict], trow: dict | None):
        # -1 marks "added by this sweep"; _bump_revision assigns the revision the content lands in.
        rev = -1
        cols = ("key", "run", "tier", "design_hash", "state", "reason", "base_state", "metrics_sha", "sig",
                "sig_deep", "physical_id", "response_digest", "dup_of", "response_conflict", "dims_json",
                "scalars_json", "curves_blob", "grid", "features_blob", "features_json", "features_sig",
                "native_j", "n_dof", "has_response", "has_mesh",
                "method", "family", "brief_name", "driver_exit_radius_mm", "distance_m")
        sql = (f"INSERT INTO occurrences ({', '.join(cols)}, parse_failures, added_revision, updated_revision, updated_utc) "
               f"VALUES ({', '.join('?' for _ in cols)}, 0, ?, ?, ?) ON CONFLICT(key) DO UPDATE SET "
               + ", ".join(f"{c}=excluded.{c}" for c in cols if c != "key")
               + ", updated_revision=excluded.updated_revision, updated_utc=excluded.updated_utc")
        self.con.execute("BEGIN")
        try:
            for r in rows:
                self.con.execute(sql, tuple(r[c] for c in cols) + (rev, rev, _utc()))
            if trow is not None:
                self._upsert_tier(trow)
            self.con.execute("COMMIT")
        except Exception:
            self.con.execute("ROLLBACK")
            raise

    def _upsert_tier(self, trow: dict):
        cols = list(trow)
        self.con.execute(
            f"INSERT INTO tiers ({', '.join(cols)}) VALUES ({', '.join('?' for _ in cols)}) "
            f"ON CONFLICT(tier_root) DO UPDATE SET "
            + ", ".join(f"{c}=excluded.{c}" for c in cols if c != "tier_root"),
            tuple(trow[c] for c in cols))

    def _fold_duplicates(self):
        """Fold identical physical responses, mirroring ``build.py``: same physical id AND curves.

        The lexicographically first key of a group is the head; later keys become ``duplicate``
        links. Different curves under one physical id stay separate and both get
        ``response_conflict`` - a real disagreement is shown, never resolved by picking one.
        """
        rows = self.con.execute(
            "SELECT key, physical_id, response_digest, base_state, dup_of FROM occurrences "
            "WHERE physical_id IS NOT NULL AND base_state IN ('scorable','band_short') "
            "ORDER BY key").fetchall()
        groups: dict[str, list[tuple]] = {}
        for key, pid, dig, state, _dup in rows:
            groups.setdefault(pid, []).append((key, dig, state))
        updates = []
        conflicts: list[str] = []
        for pid, members in groups.items():
            if len(members) < 2:
                continue
            sub: dict[str, list[str]] = {}
            for key, dig, _st in members:
                sub.setdefault(dig, []).append(key)
            if len(sub) > 1:
                # one physical id with different stored curves: show the disagreement on every
                # member, but identical subgroups inside it still fold (build.py does the same).
                conflicts.extend(key for key, _dig, _st in members)
            for keys in sub.values():
                if len(keys) < 2:
                    continue
                head = keys[0]
                for key in keys[1:]:
                    updates.append((head, key))
        self.con.execute("BEGIN")
        try:
            self.con.execute("UPDATE occurrences SET response_conflict=0 WHERE response_conflict=1")
            self.con.execute("UPDATE occurrences SET dup_of=NULL, "
                             "state=CASE WHEN base_state='duplicate' THEN 'error' ELSE base_state END "
                             "WHERE state='duplicate'")
            for key in conflicts:
                self.con.execute("UPDATE occurrences SET response_conflict=1 WHERE key=?", (key,))
            for head, key in updates:
                self.con.execute("UPDATE occurrences SET state='duplicate', dup_of=? WHERE key=?", (head, key))
            self.con.execute("COMMIT")
        except Exception:
            self.con.execute("ROLLBACK")
            raise

    def _bump_revision(self) -> int:
        rows = self.con.execute(
            "SELECT key, state, coalesce(dup_of,''), coalesce(metrics_sha,''), coalesce(dims_json,''), "
            "coalesce(scalars_json,''), coalesce(native_j,''), coalesce(method,''), coalesce(brief_name,''), "
            "coalesce(features_json,'') "
            "FROM occurrences ORDER BY key").fetchall()
        digest = _sha_text(repr(rows))
        if digest != self._get_meta("content_sha"):
            rev = self.revision() + 1
            self._set_meta("content_sha", digest)
            self._set_meta("revision", str(rev))
            self._set_meta("revision_utc", _utc())
        else:
            rev = self.revision()
        self.con.execute(
            "UPDATE occurrences SET "
            "added_revision=CASE WHEN added_revision<0 THEN ? ELSE added_revision END, "
            "updated_revision=CASE WHEN updated_revision<0 THEN ? ELSE updated_revision END", (rev, rev))
        return rev

    # -- response features backfill --------------------------------------------------
    def backfill_features(self, *, workers: int = 1, batch: int = BATCH, window: int = 1000,
                          progress=None) -> dict:
        """Derive response features for indexed rows that have a stored response and no blob.

        The pre-WP3 database (and any row whose folder was never re-read) carries curves but no
        response-derived arrays. This walks those rows in key order, derives with
        :func:`derive_features` (``workers`` processes for bulk runs) and commits every ``batch``
        rows, so an interrupted run resumes where it stopped.

        The cursor is a keyset (``key > last``), not an offset: a response that refuses to derive
        keeps a NULL blob for the next run but can never stall this one, and no row is visited twice.
        """
        rep = {"selected": 0, "derived": 0, "skipped": 0, "failed": 0, "batches": 0, "status": {}}
        last = ""
        span = max(int(batch), int(window))
        while True:
            rows = [dict(zip(("key", "has_response", "state", "dup_of", "sig_deep", "features_json"), r))
                    for r in self.con.execute(
                        "SELECT key, has_response, state, dup_of, sig_deep, features_json FROM occurrences "
                        "WHERE features_blob IS NULL AND has_response=1 AND key > ? ORDER BY key LIMIT ?",
                        (last, span)).fetchall()]
            if not rows:
                break
            rep["selected"] += len(rows)
            for r in rows:
                # Keep a size block the sweep already captured; only a row that predates the
                # features columns has to re-read its own folder for the scope.
                fj = _load_json(r["features_json"])
                size = fj.get("size") if isinstance(fj, dict) else None
                r["size"] = size if isinstance(size, dict) else _size_block(self.root / r["key"])
            sub = derive_features(self.root, rows, workers=workers, progress=progress)
            for k in ("derived", "skipped", "failed"):
                rep[k] += sub[k]
            for name, n in (sub.get("status") or {}).items():
                rep["status"][name] = rep["status"].get(name, 0) + n
            for k in range(0, len(rows), int(batch)):
                self._write_features(rows[k:k + int(batch)])
                rep["batches"] += 1
            if progress:
                progress(rep)
            last = rows[-1]["key"]
        if rep["derived"]:
            self._bump_revision()          # the derived features are content the page must adopt
        return rep

    def _write_features(self, rows: list[dict]):
        self.con.execute("BEGIN")
        try:
            for r in rows:
                self.con.execute(
                    "UPDATE occurrences SET features_blob=?, features_json=?, features_sig=? WHERE key=?",
                    (r.get("features_blob"), r.get("features_json"), r.get("features_sig"), r["key"]))
            self.con.execute("COMMIT")
        except Exception:
            self.con.execute("ROLLBACK")
            raise

    # -- accounting and status -----------------------------------------------------
    def accounting(self) -> dict:
        """Every design folder in exactly one state, with its reason. Sums to the folder count."""
        counts = {s: 0 for s in STATES}
        reasons: dict[str, dict[str, int]] = {}
        for state, reason, n in self.con.execute(
                "SELECT state, coalesce(reason,''), COUNT(*) FROM occurrences GROUP BY state, reason"):
            counts[state] = counts.get(state, 0) + n
            reasons.setdefault(state, {})[reason or "ok"] = n
        total = sum(counts.values())
        return {"schema": LIVE_SCHEMA, "total": total, "counts": counts, "reasons": reasons}

    def status(self, *, since_revision: int | None = None) -> dict:
        acc = self.accounting()
        out = {
            "schema": LIVE_SCHEMA,
            "revision": self.revision(),
            "last_scan_utc": self._get_meta("last_scan_utc"),
            "last_sweep_level": self._get_meta("last_sweep_level"),
            "last_folder_sweep_utc": self._get_meta("last_folder_sweep_utc"),
            "last_full_sweep_utc": self._get_meta("last_full_sweep_utc"),
            "sealed_generation": self._get_meta("sealed_generation"),
            "sealed_utc": self._get_meta("sealed_utc"),
            "sealed_revision": self._get_meta("sealed_revision"),
            "folder_total": acc["total"], "counts": acc["counts"], "reasons": acc["reasons"],
        }
        if since_revision is not None:
            r = int(since_revision)
            out["new_since_revision"] = self.con.execute(
                "SELECT COUNT(*) FROM occurrences WHERE added_revision > ?", (r,)).fetchone()[0]
        return out

    # -- seal ----------------------------------------------------------------------
    def seal(self, *, ledger_dir="runs/ledgers/v11_common_2026-11-30", out_dir="runs/explorer") -> dict:
        """Publish an immutable generation with the proven builder and record the revision.

        Re-reading the sources (rather than copying this database) keeps the published format
        exactly what every reader, the DI companion index and the tests already understand.
        """
        from .build import build
        man = build(self.root, None if ledger_dir is None else Path(ledger_dir), Path(out_dir))
        self._set_meta("sealed_generation", man.get("generation"))
        self._set_meta("sealed_utc", _utc())
        self._set_meta("sealed_revision", str(self.revision()))
        return man


def _grid_of(curves: dict) -> str | None:
    from .archive import grid_id
    f = curves.get("freqs_hz")
    if not f or any(x is None for x in f):
        return None
    return grid_id(f)


# ------------------------------------------------------------------ live snapshot

def available(root: Path, *, out_dir="runs/explorer", db_path=None) -> bool:
    db = Path(db_path) if db_path is not None else _db_path(Path(root), out_dir)
    return db.is_file()


def revision(root: Path, *, out_dir="runs/explorer", db_path=None) -> int | None:
    """Current live revision without materialising anything (read-only)."""
    db = Path(db_path) if db_path is not None else _db_path(Path(root), out_dir)
    if not db.is_file():
        return None
    try:
        con = _connect(db, writable=False)
    except (sqlite3.Error, LiveIndexError):
        return None
    try:
        r = con.execute("SELECT value FROM meta WHERE key='revision'").fetchone()
        return int(r[0]) if r else None
    except (sqlite3.Error, ValueError):
        return None
    finally:
        con.close()


class LiveView:
    """The server's in-process view: materialise once per revision, refresh in the background.

    A query never pays for a rebuild. Between revisions the previous snapshot keeps answering, so a
    page the owner is reading is never reordered under them; the new revision is announced by
    ``status()`` ("12 new horns - show") and adopted on the next request after it is ready.
    """

    def __init__(self, root: Path, *, out_dir="runs/explorer", db_path=None, refresh_every: float = 15.0):
        self.root = Path(root)
        self.out_dir = out_dir
        self.db_path = db_path
        self.refresh_every = refresh_every
        self._lock = threading.Lock()
        # One attribute, not two: a reader must never observe a new snapshot beside the old
        # revision (or the reverse). ``_view`` is the whole published pair.
        self._view: tuple[object, int] | None = None
        self._error: str | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._busy = False

    def current(self):
        """(snapshot, revision) or (None, None) before the first materialisation."""
        view = self._view
        return view if view is not None else (None, None)

    def error(self):
        return self._error

    def refresh(self) -> bool:
        """Materialise the current revision if it differs from the held one. Single-flight."""
        with self._lock:
            if self._busy:
                return False
            self._busy = True
        try:
            rev = revision(self.root, out_dir=self.out_dir, db_path=self.db_path)
            if rev is None:
                return False
            view = self._view
            if view is not None and rev == view[1]:
                return False
            snap = snapshot(self.root, out_dir=self.out_dir, db_path=self.db_path)
            self._view = (snap, rev)
            self._error = None
            return True
        except Exception as exc:  # noqa: BLE001 - a failed refresh keeps the last good view
            self._error = f"{type(exc).__name__}: {exc}"
            return False
        finally:
            with self._lock:
                self._busy = False

    def start(self) -> "LiveView":
        if self._thread is not None:
            return self
        def loop():
            while not self._stop.wait(self.refresh_every):
                self.refresh()
        self._thread = threading.Thread(target=loop, name="explorer-live-view", daemon=True)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()


def spawn_indexer(root: Path, *, out_dir="runs/explorer") -> "subprocess.Popen | None":
    """Start the one background indexer process, below normal priority, detached.

    Refuses when one already holds the lock (the OS lock is the authority, so a stale file cannot
    block it). ``HORNLAB_EXPLORER_INDEXER=0`` opts out; the GUI keeps working on the published
    generation and whatever the last indexer left.
    """
    import subprocess
    import sys
    if os.environ.get("HORNLAB_EXPLORER_INDEXER", "1") == "0":
        return None
    db = _db_path(Path(root), out_dir)
    if db.is_file():
        try:
            with IndexerLock(db.with_name(LOCK_NAME)):
                pass
        except LiveIndexBusy:
            return None            # an indexer is already live
    args = [sys.executable, "-m", "hornlab_search.explorer", "live", "--serve", "--root", str(root)]
    flags = 0
    if os.name == "nt":            # pragma: no cover - Windows process priority
        flags = 0x00004000 | 0x00000008      # BELOW_NORMAL_PRIORITY_CLASS | DETACHED_PROCESS
    try:
        return subprocess.Popen(args, cwd=str(root), creationflags=flags,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        return None


def snapshot(root: Path, *, out_dir="runs/explorer", db_path=None, include_ledger: bool = True,
             out_dir_published="runs/explorer") -> "object":
    """Materialise a :class:`query.Snapshot` over the live index (read-only).

    The generation name is ``live-<revision>``. Curves are grouped by the same frequency grid the
    builder uses, so the existing query engine, home-goal steadiness rank and cards all work on live
    rows. The V11 ledger block is overlaid by artifact key from the published generation when one
    exists, because the ledger is evidence about an artifact and does not go stale with the index;
    without a published generation the field is ``None`` and the page says so.
    """
    import numpy as np
    from .query import Snapshot

    idx = LiveIndex(root, out_dir=out_dir, db_path=db_path)
    idx.open(writable=False)
    try:
        rev = idx.revision()
        tiers = [{k: v for k, v in zip(
            ("tier_root", "run", "tier", "method", "method_source", "family", "objective_version",
             "brief_name", "config_name", "driver_exit_radius_mm", "source_cap", "symmetry",
             "distance_m", "generator", "run_status", "config_sha"), r)}
            for r in idx.con.execute("SELECT tier_root, run, tier, method, method_source, family, "
                                     "objective_version, brief_name, config_name, driver_exit_radius_mm, "
                                     "source_cap, symmetry, distance_m, generator, run_status, config_sha "
                                     "FROM tiers ORDER BY tier_root")]
        ledger = _ledger_overlay(root, Path(out_dir_published)) if include_ledger else {}
        # A database written before the features columns existed is still readable: the reader
        # selects NULL for them instead of failing on an unknown column.
        ocols = {r[1] for r in idx.con.execute("PRAGMA table_info(occurrences)")}
        feat_cols = ("features_blob, features_json"
                     if {"features_blob", "features_json"} <= ocols else "NULL, NULL")
        obs: list[dict] = []
        grids: dict[str, dict] = {}
        conventions: dict = {}
        for r in idx.con.execute(
                "SELECT key, run, tier, design_hash, state, reason, metrics_sha, physical_id, dup_of, "
                "response_conflict, dims_json, scalars_json, curves_blob, grid, native_j, n_dof, "
                "has_response, has_mesh, method, family, brief_name, driver_exit_radius_mm, distance_m, "
                f"{feat_cols} FROM occurrences ORDER BY key"):
            (key, run, tier, h, state, reason, msha, pid, dup_of, conflict, dims_json, scalars_json,
             blob, gid, native_j, n_dof, has_resp, has_mesh, method, family, brief_name, radius,
             distance, fblob, fjson) = r
            if state in ("pending", "failed", "refused", "error", "no_metrics"):
                exclusion = state
            else:
                exclusion = None
            curves = _decode_curves(blob) or {}
            fj = _load_json(fjson)
            # build.py's applicability rule (:224): a duplicate link and an excluded row carry no
            # observation features at all - the published generation leaves them ``None``, which is
            # what makes ``snap.distances`` and the distance/source/conv filters answer the same.
            applicable = exclusion is None and dup_of is None
            feats = _obs_features(fj, has_response=bool(has_resp)) if applicable else None
            size = fj.get("size") if isinstance(fj, dict) else None
            i = len(obs)
            obs.append({
                "key": key, "run": run, "design_hash": h, "tier": tier,
                "family": family, "method": method,
                "physical_id": pid, "metrics_sha256": msha,
                "has_response": bool(has_resp), "has_mesh": bool(has_mesh),
                "dims_mm": json.loads(dims_json) if dims_json else None,
                "dims_source": "recorded" if dims_json else None,
                "size": dict(size) if isinstance(size, dict) and size
                        else {"scope": "unknown", "basis": "live index"},
                "scalars": json.loads(scalars_json) if scalars_json else {},
                "native_j": native_j, "n_dof": n_dof,
                "exclusion": exclusion, "error": reason if exclusion else None,
                "study_links": [], "ledger": ledger.get(key),
                "dup_of": dup_of, "dup_keys": [], "physical_id_conflict": bool(conflict),
                "grid": gid, "solver_sha": None,
                "brief_name": brief_name, "driver_exit_radius_mm": radius, "distance_m": distance,
                "features": feats,
                "live_state": state,
            })
            f = curves.get("freqs_hz")
            if not f or gid is None:
                continue
            g = grids.get(gid)
            if g is None:
                n = len(f)
                g = grids[gid] = {"freqs": np.asarray([float(x) for x in f], float),
                                  "rows": [], "bw_h": [], "bw_v": [], "di": [],
                                  **{k: [] for k in FEATURE_ARRAYS}}
            nf = len(g["freqs"])
            g["rows"].append(i)
            for name, src in (("bw_h", "bw_h_deg"), ("bw_v", "bw_v_deg"), ("di", "di_db")):
                v = curves.get(src)
                arr = (np.asarray([np.nan if x is None else float(x) for x in v], float)
                       if isinstance(v, list) and len(v) == nf else np.full(nf, np.nan))
                g[name].append(arr)
            # Response-derived arrays: decode the stored blob. build.py's rule is mirrored exactly -
            # a duplicate link, an excluded row or a derivation on another frequency grid contributes
            # NaN bins, never values from a different measurement.
            vec = None
            if fblob and isinstance(fj, dict) and list(fj.get("arrays") or ()) == list(FEATURE_ARRAYS):
                n_fr = int(fj.get("n_freqs") or 0)
                if fj.get("freqs_sha") != gid or n_fr != nf:
                    if applicable:
                        feats["status"] = "grid_mismatch"
                else:
                    vec = _decode_features(fblob, len(FEATURE_ARRAYS), n_fr)
                    if vec is None and applicable:
                        feats["status"] = "unreadable"       # derive's own word for a bad payload
            if not applicable:
                vec = None
            for row_i, name in enumerate(FEATURE_ARRAYS):
                g[name].append(_feature_column(None if vec is None else vec[row_i], nf))
            # meta["conventions"]: build.py keys its comparability table by conv_key over the
            # applicable rows that derived successfully (build.py:277-280). query.normalize validates
            # conv= against exactly this table, so a live generation that omitted it refused every
            # conv query that a published generation accepts.
            if applicable and isinstance(fj, dict) and fj.get("status") == "ok":
                ck = fj.get("conv_key")
                entry = conventions.setdefault(ck, {"conventions": fj.get("conventions"), "n": 0})
                entry["n"] += 1
        for g in grids.values():
            g["rows"] = np.asarray(g["rows"], np.int64)
            for k in ("bw_h", "bw_v", "di", *FEATURE_ARRAYS):
                g[k] = np.asarray(g[k], float)
        by_key = {o["key"]: o for o in obs}
        for o in obs:
            head = o.get("dup_of")
            if head and head in by_key:
                by_key[head]["dup_keys"].append(o["key"])
        state = {
            "schema": "horn_explorer_snapshot_v2", "schema_version": 2,
            "content_identity": _sha_text(f"live:{rev}"), "generation": f"live-{rev}",
            "built_utc": idx._get_meta("last_scan_utc"), "cohort": "live_index",
            "sources": {"runs_dir": idx.runs_dir, "live_db": str(idx.db)},
            "scan_stats": {"live_revision": rev},
            "conventions": conventions,
            "observations": obs, "proposals": [], "tiers": tiers,
        }
        return Snapshot.from_state(state, grids)
    finally:
        idx.close()


def _ledger_overlay(root: Path, out_dir: Path) -> dict:
    """artifact key -> ledger block from the published generation, if one is readable."""
    try:
        from .build import current_snapshot_path
        p = current_snapshot_path(Path(root), out_dir)
        if p is None:
            return {}
        snap = json.loads(__import__("gzip").open(p, "rt", encoding="utf-8").read())
        return {o["key"]: o.get("ledger") for o in snap.get("observations") or [] if o.get("ledger")}
    except (OSError, ValueError, ImportError):
        return {}


# ------------------------------------------------------------------ the loop

def run_forever(root: Path, *, out_dir="runs/explorer", db_path=None, runs_dir: str = "runs",
                active_every: float = 10.0, folders_every: float = 60.0,
                full_every: float = 86400.0, seal_hour_utc: int | None = None,
                stop_after: int | None = None, sleep=time.sleep) -> list[dict]:
    """Sweep until stopped: active every ~10 s, folders every ~60 s, full once a day.

    ``stop_after`` bounds the number of sweeps (tests and one-shot jobs); ``seal_hour_utc`` seals
    once a day after that UTC hour when a full sweep has just completed.
    """
    idx = LiveIndex(root, out_dir=out_dir, db_path=db_path, runs_dir=runs_dir).open()
    reports = []
    last_folders = last_full = 0.0
    last_seal_day = None
    try:
        while True:
            now = time.time()
            if now - last_full >= full_every:
                level = "full"
                last_full = last_folders = now
            elif now - last_folders >= folders_every:
                level = "folders"
                last_folders = now
            else:
                level = "active"
            reports.append(idx.sweep(level=level))
            if seal_hour_utc is not None and level == "full":
                day = datetime.now(timezone.utc).date()
                if datetime.now(timezone.utc).hour >= seal_hour_utc and last_seal_day != day:
                    idx.seal()
                    last_seal_day = day
            if stop_after is not None and len(reports) >= stop_after:
                return reports
            sleep(active_every)
    finally:
        idx.close()
