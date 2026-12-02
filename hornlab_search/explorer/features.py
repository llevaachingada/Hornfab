"""Target-neutral per-frequency features from one stored ``response.npz`` (build time only).

Every number comes from ``metrics/acoustic_v2.py::analyze_response`` (the repository's own v2
descriptors, read-only, zero BEM); nothing here re-derives a formula. Kept per stored frequency:

* ``ml_h``/``ml_v``      main-lobe width (first -6 dB crossing from the 0-degree sample, both sides)
* ``ml_h_cens``/``..v``  1 when either side found no crossing inside the cut's angle range, so the
                         width is only a LOWER bound (``main_lobe`` status ``censored``)
* ``cut_out_h``/``..v``  highest level outside the main lobe on that cut, dB re axis (detached side
                         lobe or above-axis lobe); NaN when nothing lies outside
* ``di``                 full-sphere DI with theta-trapezoid x sin(theta) quadrature; NaN where the
                         per-frequency status is ``invalid`` (never a 0 dB stand-in)
* ``lobe_out``/``islands`` balloon regions outside the connected main region (``balloon_lobes``)
* ``re_z``               Re(z_throat) exactly as stored, in the recorded ``z_throat_convention``

Conventions recorded per occurrence (``source_motion``, ``spl_reference``, ``z_throat_convention``,
``distance_m``, ``balloon_layout``) form a comparability key; queries never mix loading across keys.
Observation is finite-radius pressure (``far_field_validated: False`` in analyze_response).
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

FEATURE_SCHEMA = "explorer-features-v1"
_CONV_KEYS = ("source_motion", "spl_reference", "z_throat_convention", "distance_m", "balloon_layout",
              "angle_convention")


def _vec(v, n):
    if v is None:
        return None
    out = []
    for x in v:
        try:
            f = float(x)
        except (TypeError, ValueError):
            f = math.nan
        out.append(f if math.isfinite(f) else None)
    return out if len(out) == n else None


def derive(path: str | Path) -> dict:
    """Features for one response.npz; a refusal is a typed status, never an exception."""
    from ..metrics import acoustic_v2 as av2
    from ..metrics.acoustic_v2 import METHOD_VERSION
    from ..solve.cache import load_response
    p = Path(path)
    base = {"schema": FEATURE_SCHEMA, "method": METHOD_VERSION}
    if not p.is_file():
        return {**base, "status": "missing_response"}
    try:
        r = load_response(p)
        a = av2.analyze_response(p)
    except Exception as exc:  # noqa: BLE001 - one bad file must not stop a fleet build
        return {**base, "status": "unreadable", "reason": f"{type(exc).__name__}: {str(exc)[:160]}"}
    meta = r.meta or {}
    freqs = [float(f) for f in a["freqs_hz"]]
    n = len(freqs)
    out = {**base, "status": "ok", "freqs": freqs, "available": a.get("available"),
           "conventions": {k: meta.get(k) for k in _CONV_KEYS},
           "balloon_grid": meta.get("balloon_grid"), "reasons": []}
    for side in ("h", "v"):
        m = a.get(f"main_{side}") or {}
        if "width_deg" not in m:
            out[f"ml_{side}"] = out[f"ml_{side}_cens"] = out[f"cut_out_{side}"] = None
            out["reasons"].append(f"main_{side}: {m.get('status', 'missing')}")
            continue
        out[f"ml_{side}"] = _vec(m["width_deg"], n)
        out[f"ml_{side}_cens"] = [0.0 if s == "valid" else 1.0 for s in m["status"]]
        out[f"cut_out_{side}"] = _vec(m["outside_peak_db"], n)
    di = a.get("di_balloon") or {}
    out["di"] = _vec(di.get("di_db"), n) if isinstance(di.get("di_db"), list) else None
    if out["di"] is None:
        out["reasons"].append(f"di_balloon: {di.get('status', 'missing')}")
    lobes = a.get("lobes") or {}
    out["lobe_out"] = _vec(lobes.get("outside_peak_db"), n) if isinstance(lobes.get("outside_peak_db"), list) else None
    out["islands"] = _vec(lobes.get("island_count"), n) if isinstance(lobes.get("island_count"), list) else None
    zt = getattr(r, "z_throat", None)
    out["re_z"] = _vec(np.real(np.asarray(zt)).tolist(), n) if zt is not None else None
    ld = a.get("loading") or {}
    out["loading_default"] = {k: ld.get(k) for k in ("onset_hz", "bracket_hz", "status", "threshold", "dwell",
                                                     "convention")}
    out["conv_key"] = hashlib.sha256(json.dumps(out["conventions"], sort_keys=True, default=str).encode()
                                     ).hexdigest()[:12]
    return out


def derive_many(paths: list[str]) -> list[dict]:
    """Worker entry for a process pool (one import per worker, not per file)."""
    return [derive(p) for p in paths]
