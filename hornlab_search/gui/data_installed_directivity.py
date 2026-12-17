"""Directivity of one verified installed speaker: H and V maps, -6 dB widths and the full sphere.

POST-only, pure CPU.  The case is re-verified exactly as for a replay (:func:`data_installed_replay._bind`)
and the sum uses the same stored horn and woofer-cone fields (the port is not in it).  Two kinds of crossover setting:

* ``page``  -- the filters currently on the Installed page (one corner, one slope), via ``installed_replay``;
* a name from ``crossovers.json`` beside the case -- settings solved for this speaker by a search.  They may use
  a different corner and slope per driver, which the page's own controls cannot express.

Levels are relative to the speaker's own on-axis level at each frequency.  Nothing is solved or written.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from hornlab_search.meh import dsp as meh_dsp
from hornlab_search.system import installed_replay as R

from .data_installed_library import LibraryArgError, decode_ref
from .data_installed_replay import _bind

__all__ = ["crossover_settings", "installed_directivity"]

CROSSOVERS = "crossovers.json"
SCHEMA = "hornlab-solved-crossovers-v1"
MIN_DB = -30.0
_ORDER = {"LR2": 2, "LR4": 4, "LR8": 8}
_SOURCES = ("total", "horn", "woofer")


def crossover_settings(case_dir: Path) -> dict[str, dict]:
    """Valid solved settings by name; a missing or malformed file is simply empty."""
    path = Path(case_dir).parent / CROSSOVERS
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict) or raw.get("schema") != SCHEMA or not isinstance(raw.get("settings"), list):
        return {}
    out = {}
    for item in raw["settings"]:
        try:
            s = {k: float(item[k]) for k in ("ref_hz", "horn_hz", "woofer_hz", "delay_ms", "horn_gain_db", "polarity")}
            s.update(horn_slope=str(item["horn_slope"]), woofer_slope=str(item["woofer_slope"]), name=str(item["name"]))
            s["crossing_hz"] = float(item.get("crossing_hz") or s["ref_hz"])
            s["loss"] = float(item["loss"]) if item.get("loss") is not None else None
        except (KeyError, TypeError, ValueError):
            continue
        if all(math.isfinite(v) for v in s.values() if isinstance(v, float)) and min(s["ref_hz"], s["horn_hz"], s["woofer_hz"]) > 0 \
                and s["horn_slope"] in _ORDER and s["woofer_slope"] in _ORDER and abs(s["polarity"]) == 1.0:
            out[s["name"]] = s
    return out


def _solved_branches(ctx: dict, s: dict):
    """Horn and woofer fields with per-driver corner and slope; positive delay delays the woofer."""
    f, on = ctx["freqs"], ctx["on_col"]
    n = int(np.argmin(abs(f - s["ref_hz"])))
    h = meh_dsp.lr(f, s["horn_hz"], _ORDER[s["horn_slope"]], "hp") * 10 ** (s["horn_gain_db"] / 20)
    w = meh_dsp.lr(f, s["woofer_hz"], _ORDER[s["woofer_slope"]], "lp") * s["polarity"] * np.exp(-2j * np.pi * f * s["delay_ms"] * 1e-3)
    return (ctx["H0"] * (h / abs(ctx["H0"][n, on]))[:, None], ctx["W0"] * (w / abs(ctx["W0"][n, on]))[:, None])


def _rows(p: np.ndarray, cols, axis_db: np.ndarray) -> np.ndarray:
    return 20 * np.log10(abs(p[:, cols]) + 1e-30) - axis_db[:, None]


def _width(row: np.ndarray, angles: np.ndarray) -> float | None:
    """Full -6 dB width from the first crossing on each side; None when a side never falls 6 dB."""
    total = 0.0
    for side in (angles >= 0, angles <= 0):
        x, v = abs(angles[side]), row[side]
        k = np.argsort(x)
        x, v = x[k], v[k]
        j = np.flatnonzero(v < -6.0)
        if not len(j) or j[0] == 0:
            return None
        i = int(j[0])
        total += x[i - 1] + (x[i] - x[i - 1]) * (-6.0 - v[i - 1]) / (v[i] - v[i - 1])
    return round(float(total), 1)


def installed_directivity(root, body, runs_root=None) -> dict:
    source = str((body or {}).get("source") or "total")
    if source not in _SOURCES:
        raise LibraryArgError(f"source must be one of {list(_SOURCES)}")
    bound = _bind(Path(root), body, runs_root)
    if not bound.get("ok"):
        return bound
    ctx = bound["ctx"]
    settings = crossover_settings(decode_ref(Path(root), bound["ref"], runs_root))
    name = str(body.get("setting") or "")
    if not name:                                              # default: the solved one nearest 900 Hz, else the page
        name = min(settings, key=lambda k: abs(settings[k]["crossing_hz"] - 900.0)) if settings else "page"
    if name == "page":
        try:
            h, w, _, _ = R._branches(ctx, R.validate_point(R.point_from_dict(body.get("point") or {})))
        except R.ReplayRefusal as exc:
            return {"ok": False, "refusal": exc.as_dict()}
    elif name in settings:
        h, w = _solved_branches(ctx, settings[name])
    else:
        raise LibraryArgError(f"unknown crossover setting {name!r}")
    p = {"total": h + w, "horn": h, "woofer": w}[source]
    f, obs = ctx["freqs"], ctx["inst"]["obs"]
    axis = 20 * np.log10(abs(p[:, ctx["on_col"]]) + 1e-30)
    angles = np.asarray(ctx["angles"], dtype=float)
    H, V = (_rows(p, np.asarray(c), axis) for c in (obs.horizontal, obs.vertical))
    out = {"ok": True, "ref": bound["ref"], "setting": name, "settings": list(settings.values()), "source": source,
           "freqs_hz": [round(float(x), 1) for x in f], "angles_deg": [float(a) for a in angles],
           "horizontal_db": np.round(H, 2).tolist(), "vertical_db": np.round(V, 2).tolist(),
           "width_h_deg": [_width(r, angles) for r in H], "width_v_deg": [_width(r, angles) for r in V],
           "on_axis_db": _on_axis(ctx, h, w), "di_db": None, "balloon": None, "note": "relative to this speaker's own on-axis level at each frequency; simulated ideal sources"}
    grid = _sphere_grid(np.asarray(obs.dirs)[np.asarray(obs.balloon)])
    if grid:
        wt = np.asarray(obs.balloon_weights, dtype=float)
        mean = (abs(p[:, np.asarray(obs.balloon)]) ** 2) @ wt / wt.sum()
        out["di_db"] = np.round(axis - 10 * np.log10(mean + 1e-60), 2).tolist()
        B = _rows(p, np.asarray(obs.balloon), axis)
        out["balloon"] = {"freqs_hz": out["freqs_hz"], "balloon_grid": list(grid), "min_db": MIN_DB,
                          "max_above_axis_db": np.round(B.max(axis=1), 2).tolist(),
                          "spl": np.round(np.clip(B, MIN_DB, 0.0), 1).tolist()}
    return out


def _on_axis(ctx: dict, h: np.ndarray, w: np.ndarray) -> dict:
    """On-axis level of the sum and both drivers, dB re the sum's own 300-3000 Hz mean. No equaliser."""
    db = {k: 20 * np.log10(abs(v[:, ctx["on_col"]]) + 1e-30) for k, v in (("total", h + w), ("horn", h), ("woofer", w))}
    f = ctx["freqs"]
    mid = (f >= 300) & (f <= 3000)
    ref = float(db["total"][mid].mean()) if mid.any() else float(db["total"].mean())
    return {k: np.round(v - ref, 2).tolist() for k, v in db.items()}


def _sphere_grid(d: np.ndarray) -> tuple[int, int] | None:
    """(theta rows, phi columns) when the directions are the stored theta-major grid, else None."""
    if d.ndim != 2 or len(d) < 9:
        return None
    n_phi = int(np.argmax(d[:, 2] < 1 - 1e-9))                # the first row repeats the +Z pole
    if n_phi < 3 or len(d) % n_phi:
        return None
    n_theta = len(d) // n_phi
    th = np.linspace(0, np.pi, n_theta)[:, None]
    ph = np.arange(n_phi)[None] * 2 * np.pi / n_phi
    want = np.stack([np.sin(th) * np.cos(ph), np.sin(th) * np.sin(ph), np.broadcast_to(np.cos(th), (n_theta, n_phi))], -1)
    return (n_theta, n_phi) if np.abs(want.reshape(-1, 3) - d).max() < 1e-3 else None
