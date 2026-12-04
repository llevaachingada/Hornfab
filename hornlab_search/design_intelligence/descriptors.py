"""Agent B: shared geometry descriptors with a versioned cache (01 section 7, 02 section 4).

Wraps ``geometry.record.record_for_design`` and
``geometry.sensitivity.shared_descriptors``. A record refusal is a typed ``refused`` with
the ``RecordRefusal`` reason code, never a fallback to a generic shell.

Cache key (01 section 7): ``(design_hash, generator code identity, SAMPLER_VERSION,
DESCRIPTOR_VERSION)``. This module keeps an in-process cache only; the on-disk
``descriptor_cache.json.gz`` is read and written exclusively by ``index_build`` through
:func:`load_cache` / :func:`store_cache`. The HTTP path never writes.

Generator code identity resolution (recorded in every result as ``generator.resolution``):

1. a registered generator adapter that accepts the config's generator block
   (``design/generators/family_registry.grid_families()``): its own
   ``implementation_digest()`` when it has one (binds adapter + frozen kernels), else the
   adapter module file bytes;
2. ``generator.name: typology`` (classical profiles) -> ``design/generators/profiles.py`` bytes;
3. ``generator.name: grid`` without an adapter -> ``design/generators/grid.py`` bytes;
4. no generator block (native OSSE / R-OSSE / ICW / FREEFORM) -> ``design/families.py`` bytes;
5. unresolved -> ``sha256 = None`` with the reason (never a guessed hash).

File bytes are hashed with CRLF normalised to LF so the identity is stable across checkouts.
"""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import threading
from pathlib import Path

DESCRIPTOR_VERSION = "desc-v1.0"
SCHEMA = "di-descriptors-v1"
CACHE_SCHEMA = "di-descriptor-cache-v1"

_lock = threading.Lock()
_mem: dict[str, dict] = {}
_MEM_LIMIT = 200_000

_REPO = Path(__file__).resolve().parents[2]


# --------------------------------------------------------------------------- identity

def _file_sha256(path: Path) -> str:
    data = Path(path).read_bytes().replace(b"\r\n", b"\n")
    return hashlib.sha256(data).hexdigest()


def _rel(path: Path) -> str:
    try:
        return Path(path).resolve().relative_to(_REPO).as_posix()
    except ValueError:
        return Path(path).as_posix()


def _adapter_digest(mod) -> str | None:
    """``implementation_digest()`` when the adapter exposes one; ``None`` otherwise."""
    fn = getattr(mod, "implementation_digest", None)
    if not callable(fn):
        return None
    for args in ((),):
        try:
            value = fn(*args)
            return str(value) if value else None
        except TypeError:
            break
        except Exception:  # noqa: BLE001 - a digest failure only means "fall back to bytes"
            return None
    return None


def generator_code(design, cfg) -> dict:
    """``{"sha256", "path", "resolution"}`` for the code that builds this design's geometry."""
    name = getattr(cfg, "name", None)
    if getattr(cfg, "generator", None):
        gen = cfg.generator
        mods = []
        try:
            from ..design.generators import crowe_hv_area_aspect_v1
            mods.append(crowe_hv_area_aspect_v1)
        except Exception:  # noqa: BLE001 - optional adapter list entry
            pass
        try:
            from ..design.generators import family_registry
            mods.extend(family_registry.grid_families())
        except Exception:  # noqa: BLE001 - the fallbacks below stay available
            pass
        seen = set()
        for mod in mods:
            if id(mod) in seen:
                continue
            seen.add(id(mod))
            try:
                if not mod.is_family_spec(gen):
                    continue
            except Exception:  # noqa: BLE001 - not this adapter
                continue
            path = Path(mod.__file__)
            digest = _adapter_digest(mod)
            if digest:
                return {"sha256": digest, "path": _rel(path),
                        "resolution": "adapter implementation_digest (binds adapter and frozen kernels)"}
            return {"sha256": _file_sha256(path), "path": _rel(path),
                    "resolution": "adapter module file bytes"}
        gname = str((gen or {}).get("name") or "")
        if gname == "typology":
            from ..design.generators import profiles
            path = Path(profiles.__file__)
            return {"sha256": _file_sha256(path), "path": _rel(path),
                    "resolution": "generator.name=typology -> design/generators/profiles.py bytes"}
        if gname == "grid":
            from ..design.generators import grid
            path = Path(grid.__file__)
            return {"sha256": _file_sha256(path), "path": _rel(path),
                    "resolution": "generator.name=grid -> design/generators/grid.py bytes"}
        return {"sha256": None, "path": None,
                "resolution": f"unresolved generator block (name={gname!r})"}
    from ..design import families
    path = Path(families.__file__)
    return {"sha256": _file_sha256(path), "path": _rel(path),
            "resolution": "native family -> design/families.py bytes"}


def cache_key(design_hash: str, code_sha256: str | None, sampler_version: str,
              descriptor_version: str = DESCRIPTOR_VERSION) -> str:
    """The one cache key (order fixed): design hash | generator code | sampler | descriptors."""
    return "|".join([str(design_hash), str(code_sha256 or "unknown"), str(sampler_version),
                     str(descriptor_version)])


# --------------------------------------------------------------------------- descriptors

def _fin(x):
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _jsonable(obj):
    """NaN/inf -> None, numpy scalars -> python, arrays -> lists (never NaN in JSON)."""
    try:
        import numpy as np
    except Exception:  # noqa: BLE001 - numpy is a hard dependency of the record module
        np = None
    if np is not None and isinstance(obj, np.ndarray):
        return [_jsonable(v) for v in obj.tolist()]
    if np is not None and isinstance(obj, np.generic):
        return _jsonable(obj.item())
    if isinstance(obj, dict):
        return {str(k): _jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonable(v) for v in obj]
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, float):
        return _fin(obj)
    return obj


def _remember(result: dict) -> dict:
    key = result.get("cache_key")
    if key:
        with _lock:
            if len(_mem) >= _MEM_LIMIT:
                _mem.pop(next(iter(_mem)))
            _mem[key] = result
    return result


def _entry(root, design_hash: str, cfg, design) -> dict:
    from ..geometry.record import DESCRIPTOR_VERSION as REC_DESC_VERSION
    from ..geometry.record import SAMPLER_VERSION, RecordRefusal, descriptors, record_for_design
    from ..geometry.sensitivity import shared_descriptors

    h = str(design_hash or design.hash())
    code = generator_code(design, cfg)
    key = cache_key(h, code["sha256"], SAMPLER_VERSION)
    hit = cached(key)
    if hit is not None:
        return hit
    try:
        rec = record_for_design(design, cfg)
    except RecordRefusal as exc:
        return _remember({"schema": SCHEMA, "status": "refused", "design_hash": h,
                          "code": exc.reason, "message": str(exc)[:300], "generator": code,
                          "cache_key": key})
    except Exception as exc:  # noqa: BLE001 - one broken design must not kill a build
        return _remember({"schema": SCHEMA, "status": "error", "design_hash": h,
                          "code": type(exc).__name__, "message": str(exc)[:300],
                          "generator": code, "cache_key": key})
    full = descriptors(rec)
    shared = shared_descriptors(rec)
    scalars = {"mouth_width_mm": _fin(full.get("mouth_width_mm")),
               "mouth_height_mm": _fin(full.get("mouth_height_mm")),
               "depth_mm": _fin(full.get("depth_mm")),
               "rollback": bool(full.get("rollback"))}
    nonfinite = sorted(k for k, v in shared.items() if _fin(v) is None)
    return _remember({"schema": SCHEMA, "status": "ok", "design_hash": h,
                      "family": str(getattr(design, "family", "") or ""),
                      "sampler_version": rec.sampler_version,
                      "descriptor_version": REC_DESC_VERSION,
                      "generator": code, "cache_key": key,
                      "record": {**scalars, "route": rec.route, "record_sha256": rec.digest(),
                                 "n_phi": rec.n_phi, "n_s": rec.n_s},
                      "shared": {k: _fin(v) for k, v in shared.items()},
                      "nonfinite": nonfinite})


def descriptors_for(root, design_hash: str, cfg, design, *, full: bool = False) -> dict:
    """Shared descriptors for one design, cached by (design, generator code, versions).

    ``full`` adds the 32-point descriptor curves (``record.descriptors``) to the payload;
    the companion index stores the compact form only. A ``RecordRefusal`` returns
    ``status="refused"`` with its reason code. Nothing here writes to disk.
    """
    result = dict(_entry(root, design_hash, cfg, design))
    if full and result.get("status") == "ok":
        from ..geometry.record import descriptors, record_for_design
        try:
            result["curves"] = _jsonable(descriptors(record_for_design(design, cfg)))
        except Exception as exc:  # noqa: BLE001
            result["curves_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
    return result


def cached(cache_key_value: str) -> dict | None:
    with _lock:
        return _mem.get(cache_key_value)


def remember(entry: dict) -> None:
    """Store a previously built entry (index load / build reuse) under its own cache key."""
    key = (entry or {}).get("cache_key")
    if not key:
        return
    with _lock:
        _mem[key] = entry


def clear_cache() -> None:
    """Drop the in-process descriptor cache (tests / a new generation load)."""
    with _lock:
        _mem.clear()


# --------------------------------------------------------------------------- disk cache

def load_cache(path: str | Path) -> dict:
    """Read the descriptor cache file (absent or unreadable -> empty entries)."""
    p = Path(path)
    if not p.is_file():
        return {"schema": CACHE_SCHEMA, "entries": {}}
    try:
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            raw = json.load(fh)
    except (OSError, ValueError):
        return {"schema": CACHE_SCHEMA, "entries": {}}
    entries = raw.get("entries") if isinstance(raw, dict) else None
    return {"schema": CACHE_SCHEMA, "entries": entries if isinstance(entries, dict) else {}}


def store_cache(path: str | Path, entries: dict) -> dict:
    """Atomically write the cache file (index_build only). Returns write statistics."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(".tmp-" + p.name)
    payload = {"schema": CACHE_SCHEMA, "entries": entries}
    with gzip.open(tmp, "wt", encoding="utf-8") as fh:
        json.dump(payload, fh, sort_keys=True, separators=(",", ":"), allow_nan=False)
    os.replace(tmp, p)
    return {"path": p.as_posix(), "entries": len(entries), "bytes": p.stat().st_size}


__all__ = ["DESCRIPTOR_VERSION", "SCHEMA", "CACHE_SCHEMA", "generator_code", "cache_key",
           "descriptors_for", "cached", "remember", "clear_cache", "load_cache", "store_cache"]
