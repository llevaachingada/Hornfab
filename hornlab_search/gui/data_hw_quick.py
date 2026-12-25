"""``/api/hw/quick``: the quick two-way check (read-only, CPU only, no Boundary Lab)."""
from __future__ import annotations

import re
from pathlib import Path

from hornlab_search.driver.catalog import load_catalog
from hornlab_search.meh.drivers import load_cone
from hornlab_search.system import quick_two_way as QT

from .data_hw_horns import default_horn, find_horn
from .data_hw_new import DRIVER_TS_DIR
from .favorites import load_favorites

_STEM = re.compile(r"[A-Za-z0-9_-]+\Z")


def _compression_drivers() -> list[dict]:
    out = []
    for key, spec in load_catalog().items():
        out.append({"id": key, "name": f"{spec.identity.manufacturer} {spec.identity.model}",
                    "ohm": spec.identity.impedance_ohm, "exit": spec.interface.nominal_exit,
                    "exit_mm": spec.interface.actual_exit_diameter_mm,
                    "min_hz": spec.limits.min_crossover_hz, "filter": spec.limits.min_crossover_filter,
                    "sensitivity_db": spec.limits.sensitivity_db, "source_url": spec.identity.source_url})
    return sorted(out, key=lambda d: (d["exit"], d["name"], d["ohm"]))


def _view(root):
    from ..explorer.query import load_snapshot
    return load_snapshot(Path(root))


def hw_quick_options(root, view=None) -> dict:
    """Woofers, compression drivers and the horn to start on. ``view()`` answers the Explorer index the app reads."""
    ts = Path(root) / DRIVER_TS_DIR
    woofers, notes, start = [], [], None
    for path in sorted(ts.glob("*.yaml")):
        try:
            cone = load_cone(path.stem, directory=ts)
            measured = QT.load_measurements(root, path.stem)
        except ValueError as exc:
            notes.append(f"{path.stem}: {exc}")
            continue
        woofers.append({"id": path.stem, "name": cone.name, "sd_cm2": round(cone.sd_cm2, 1), "fs_hz": cone.fs_hz,
                        "measured": measured is not None})
    try:
        start = default_horn((view or (lambda: _view(root)))(), load_favorites(Path(root))["favorites"])
    except FileNotFoundError as exc:
        notes.append(f"{exc}. See docs/guides/EXPLORER_DATA_BUNDLE.md.")
    return {"woofers": woofers, "compression_drivers": _compression_drivers(), "default_horn": start, "notes": notes}


def _alternatives(root, ts: Path, curve: dict, box: dict, pairing: dict) -> list[dict]:
    """Every library woofer on the same horn in the same box, in name order (not a ranking)."""
    out = []
    for path in sorted(ts.glob("*.yaml")):
        try:
            cone, measured = load_cone(path.stem, directory=ts), QT.load_measurements(root, path.stem)
        except ValueError:
            continue                                                # listed in quick-options notes
        limit = (measured or {}).get("upper_crossover") or {}
        cone, _ = QT.with_measured_excursion(cone, measured)
        row = {"id": path.stem, "name": cone.name, "measured": measured is not None,
               "suggested": QT.match(curve, cone, woofer_max_hz=limit.get("hz"), beam=QT.beam_model(cone, measured), **pairing)["suggested"]}
        try:
            bass = QT.bass(cone, **box)
            row.update(f3_hz=bass["f3_hz"], max_40_db=bass["max_spl_db"]["40"])
        except ValueError as exc:
            row["box_error"] = str(exc)
        out.append(row)
    return sorted(out, key=lambda r: r["name"])


def hw_quick(root, q: dict, view=None) -> dict:
    one = lambda name, default=None: ((q.get(name) or [default])[0] or default)  # noqa: E731
    woofer = str(one("woofer", ""))
    ts = Path(root) / DRIVER_TS_DIR
    if not _STEM.fullmatch(woofer) or not (ts / f"{woofer}.yaml").is_file():
        raise ValueError("unknown woofer")
    cone = load_cone(woofer, directory=ts)
    cd = None
    if one("cd"):
        cd = next((d for d in _compression_drivers() if d["id"] == one("cd")), None)
        if cd is None:
            raise ValueError("unknown compression driver")
    measured = QT.load_measurements(root, woofer)
    limit = (measured or {}).get("upper_crossover") or {}
    cone, excursion = QT.with_measured_excursion(cone, measured)
    if not one("horn"):
        raise ValueError("pick a horn first")
    snap = (view or (lambda: _view(root)))()
    i = find_horn(snap, str(one("horn")))
    row, curve = snap.obs[i], snap.curve(i)
    if curve is None:
        raise ValueError("this horn has no stored beam-width curve")
    dims = row.get("dims_mm")
    box = {"kind": str(one("box", "vented")), "volume_l": one("volume", 50), "tuning_hz": one("tuning", 42),
           "port_area_cm2": one("port", 80)}
    pairing = {"mouth_height_mm": dims[1] if dims else None, "cd_min_hz": cd and cd["min_hz"],
               "load_threshold": one("load", QT.LOAD_THRESHOLD)}
    return {
        "schema": QT.SCHEMA,
        "horn": {"key": row["key"], "design_hash": row["design_hash"], "family": row.get("family"),
                 "tier": row.get("tier"), "dims_mm": dims, "generation": snap.generation},
        "woofer": {"id": woofer, "name": cone.name, "sd_cm2": round(cone.sd_cm2, 1), "fs_hz": cone.fs_hz,
                   "excursion": excursion, "power_w": cone.p_aes_w, "source_url": cone.source},
        "compression_driver": cd,
        "bass": QT.bass(cone, **box),
        "match": QT.match(curve, cone, woofer_max_hz=limit.get("hz"), beam=QT.beam_model(cone, measured), xo_hz=one("xo"), **pairing),
        "alternatives": _alternatives(root, ts, curve, box, pairing) if one("all") else None,
        "levels": QT.level_start(cone, cd and cd["sensitivity_db"], cd and cd["ohm"]),
        "measurements": measured, "limits": list(QT.LIMITS),
    }
