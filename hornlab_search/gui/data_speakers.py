"""Solved complete speakers as one ranked list (GUI ``#/speakers``).

One row per speaker.  The same assembly solved on two frequency grids (for example ``sloop_wrap051`` and
``sloop_wrap051_full8k``) is one speaker with two solves.  Read-only: ``case.json`` metadata plus the optional
``crossovers.json`` sidecar a search writes; no field file is opened here.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from .data_installed_directivity import CROSSOVERS, SCHEMA, crossover_settings
from .data_installed_library import decode_ref, scan_case_rows

__all__ = ["speakers"]

_SUFFIX = re.compile(r"_full8k$")
_NUMBERS = ("score", "h_deg", "h_rms_deg", "v_deg", "v_rms_deg", "horn_w_mm", "horn_h_mm", "horn_d_mm")
_RUN = re.compile(r"^[0-9]{8}T[0-9]{6}Z-[a-z]+-[0-9a-f]{6}$")


def _summary(case_dir: Path) -> dict:
    """The search's own summary of this speaker, finite numbers only."""
    try:
        raw = json.loads((case_dir.parent / CROSSOVERS).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    if not isinstance(raw, dict) or raw.get("schema") != SCHEMA or not isinstance(raw.get("summary"), dict):
        return {}
    s, out = raw["summary"], {}
    for key in _NUMBERS:
        v = s.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v):
            out[key] = float(v)
    if isinstance(s.get("series"), str):
        out["series"] = s["series"][:60]
    if isinstance(s.get("horn_run"), str) and _RUN.match(s["horn_run"]):
        out["horn_run"] = s["horn_run"]
    return out


def speakers(root, runs_root=None) -> dict:
    root = Path(root)
    rows, _ = scan_case_rows(root, runs_root)
    by_name: dict[str, dict] = {}
    for r in rows:
        if r["result_state"] != "solved":
            continue
        case_dir = decode_ref(root, r["ref"], runs_root)
        folder = (case_dir.parent if case_dir.name == "case" else case_dir).name.removeprefix("sloop_")
        name = _SUFFIX.sub("", folder)
        freqs = _band(case_dir)
        solve = {"ref": r["ref"], "n_frequencies": r["n_frequencies"], "lo_hz": freqs[0], "hi_hz": freqs[1],
                 "full_range": bool(freqs[1] and freqs[1] >= 7000.0), "date": r["date"]}
        s = by_name.setdefault(name, {
            "name": name, "horn_design": r["horn_design"], "box": r["box"], "woofer": r["driver_label"],
            "woofer_in": _inches(r["box"]), "cabinet_mm": r["cabinet_mm"], "spacing_mm": r["spacing_mm"],
            "projection_mm": r["projection_mm"], "date": r["date"], "solves": [], "crossovers": [], "losses": {}})
        s["solves"].append(solve)
        s["date"] = max(filter(None, (s["date"], r["date"])), default=None)
        if not s["crossovers"]:
            settings = crossover_settings(case_dir)
            s["crossovers"] = list(settings)
            s["losses"] = {k: v["loss"] for k, v in settings.items() if v["loss"] is not None}
            s.update(_summary(case_dir))
    out = list(by_name.values())
    for s in out:
        s["solves"].sort(key=lambda x: (x["full_range"], x["n_frequencies"] or 0), reverse=True)
        near = [(abs(float(k.split()[0]) - 900.0), v) for k, v in s["losses"].items() if k.split()[0].replace(".", "", 1).isdigit()]
        s["loss_near_900"] = min(near)[1] if near else None
    out.sort(key=lambda s: (s.get("series") is None, s.get("series") or "", s.get("score", math.inf), s["name"]))
    rank: dict[str, int] = {}
    for s in out:
        if "score" in s:
            key = s.get("series") or ""
            rank[key] = rank.get(key, 0) + 1
            s["rank"] = rank[key]
    for s in out:
        if "rank" in s:
            s["ranked_of"] = rank[s.get("series") or ""]
    return {"ok": True, "speakers": out, "count": len(out), "ranked": sum("rank" in s for s in out)}


def _inches(box) -> int | None:
    m = re.match(r"^(\d+)in", str(box or ""))
    return int(m.group(1)) if m else None


def _band(case_dir: Path) -> tuple[float | None, float | None]:
    try:
        f = json.loads((case_dir / "case.json").read_text(encoding="utf-8"))["physical_inputs"]["numerical"]["frequencies_hz"]
        return float(min(f)), float(max(f))
    except (OSError, ValueError, KeyError, TypeError):
        return None, None
