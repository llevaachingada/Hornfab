"""Evidence grades, origin labels, deterministic IDs and atomic JSON sidecars.

WP1 of ``docs/plan/13_ACOUSTIC_INTEGRITY_2026-11-27.md`` section 3.3.  Pure Python +
numpy; no solver, no mesher, no GPU.

Rules encoded here:

* missing values are ``null`` + a reason, never zero/blank;
* JSON is canonical (sorted keys, compact separators) and refuses NaN/Inf
  (``json.dumps(..., allow_nan=False)``);
* numpy scalars, arrays, tuples, paths and sets are converted without changing values;
* IDs are a domain-separated SHA-256 prefix so the same payload always yields the same id
  and a different ``kind`` cannot collide with it;
* sidecar writes are atomic (temp file in the target directory + ``os.replace``).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import uuid
from pathlib import Path
from typing import Any, Literal

__all__ = [
    "EvidenceGrade",
    "EvidenceOrigin",
    "canonical_json",
    "artifact_id",
    "write_sidecar",
]

#: How strongly a number is supported by the underlying model/measurement.
EvidenceGrade = Literal[
    "sampled",
    "interpolated_bounded",
    "converged_model",
    "measured_calibrated",
    "unsupported",
]

#: Where a value came from (published source, repo claim, replay, new solve, inference).
EvidenceOrigin = Literal[
    "published",
    "repo_reported",
    "replayed",
    "new_solve",
    "inferred",
    "unresolved",
]


def _canonicalize(obj: Any) -> Any:
    """Recursively convert numpy/path/set values to JSON-native values.

    Floats (including NaN/Inf) are passed through unchanged: ``canonical_json`` uses
    ``allow_nan=False`` so a non-finite number is a loud error rather than a silent null.
    Complex values are not JSON-native and are rejected explicitly so callers cannot leak
    a phase-sensitive value into an evidence id by accident.
    """
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for key, value in obj.items():
            out[str(key)] = _canonicalize(value)
        return out
    if isinstance(obj, (list, tuple)):
        return [_canonicalize(v) for v in obj]
    if isinstance(obj, set):
        return [_canonicalize(v) for v in sorted(obj, key=repr)]
    if isinstance(obj, os.PathLike):
        return os.fspath(obj)
    if isinstance(obj, bool):
        return obj
    if isinstance(obj, int):
        return obj
    if isinstance(obj, float):
        return obj
    if hasattr(obj, "tolist") and not isinstance(obj, (str, bytes, bytearray)):
        # numpy scalar/array.  ``tolist`` returns native Python numbers; recurse so nested
        # arrays and non-finite values keep their exact representation.
        try:
            return _canonicalize(obj.tolist())
        except TypeError:
            pass
    if isinstance(obj, complex):
        raise TypeError(
            "canonical_json cannot serialise a complex value; represent it as "
            "{'real': ..., 'imag': ...} and mark missing parts null + reason"
        )
    return obj


def canonical_json(obj: Any) -> str:
    """Canonical JSON: sorted keys, compact separators, NaN/Inf refused.

    Raises ``ValueError`` (from ``json``) for NaN/Inf and ``TypeError`` for a complex value.
    """
    return json.dumps(
        _canonicalize(obj),
        sort_keys=True,
        allow_nan=False,
        separators=(",", ":"),
        ensure_ascii=True,
    )


def artifact_id(kind: str, payload: dict) -> str:
    """Domain-separated SHA-256[:16] of a canonical payload.

    ``kind`` is the domain separator; the same payload under two kinds gives different ids.
    """
    kind_text = str(kind)
    body = canonical_json(payload)
    digest = hashlib.sha256(
        kind_text.encode("utf-8") + b"\x00" + body.encode("utf-8")
    ).hexdigest()
    return digest[:16]


def write_sidecar(path, payload) -> None:
    """Atomically write ``canonical_json(payload)`` to ``path``.

    A unique temp file is written in the same directory (so ``os.replace`` is atomic), then
    the entry is replaced.  Parent directories are created when absent.  On any failure the
    temp file is removed and the original ``path`` (if any) is left untouched.
    """
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    text = canonical_json(payload)
    tmp = target.with_name(f".{target.name}.{uuid.uuid4().hex[:8]}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, target)
    except BaseException:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise
