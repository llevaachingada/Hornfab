"""``/api/hw/quick``: the quick two-way check (read-only, CPU only, no Boundary Lab)."""
from __future__ import annotations

import re
from pathlib import Path

from hornlab_search.driver.catalog import load_catalog
from hornlab_search.meh.drivers import load_cone
from hornlab_search.system import quick_two_way as QT

from .data_hw_new import DRIVER_TS_DIR
from .favorites import load_favorites

_STEM = re.compile(r"[A-Za-z0-9_-]+\Z")
_HASH = re.compile(r"[0-9a-f]{8,64}\Z")
#: Opened when the page has no horn yet: a pilot that is also in the collaborator data bundle.
DEFAULT_HORN = "4140768780f0"


def _compression_drivers() -> list[dict]:
    out = []
    for key, spec in load_catalog().items():
        out.append({"id": key, "name": f"{spec.identity.manufacturer} {spec.identity.model}",
                    "ohm": spec.identity.impedance_ohm, "exit": spec.interface.nominal_exit,
                    "exit_mm": spec.interface.actual_exit_diameter_mm,
                    "min_hz": spec.limits.min_crossover_hz, "filter": spec.limits.min_crossover_filter,
                    "sensitivity_db": spec.limits.sensitivity_db, "source_url": spec.identity.source_url})
    return sorted(out, key=lambda d: (d["exit"], d["name"], d["ohm"]))


def _snapshot(root):
    from ..explorer.query import load_snapshot
    return load_snapshot(Path(root))


def _find(snap, horn: str) -> int:
    """An exact Explorer key, or a design hash (the verified solve wins over the screen)."""
    if horn in snap.by_key:
        return snap.by_key[horn]
    if not _HASH.fullmatch(horn):
        raise ValueError("horn must be an Explorer horn key or a design hash of at least 8 characters")
    hits = [i for i, o in enumerate(snap.obs) if str(o.get("design_hash") or "").startswith(horn[:12])
            and o.get("exclusion") is None and snap.row_grid.get(i) is not None]
    if not hits:
        raise FileNotFoundError(f"no solved horn {horn} in the Explorer snapshot")
    if len({snap.obs[i]["design_hash"][:12] for i in hits}) > 1:
        raise ValueError(f"{horn} matches more than one horn; give more of the hash")
    return max(hits, key=lambda i: (snap.obs[i].get("tier") == "verify", snap.curve(i).get("re_z_throat") is not None,
                                    len(snap.curve(i)["freqs_hz"]), snap.obs[i]["key"]))


def hw_quick_options(root) -> dict:
    ts = Path(root) / DRIVER_TS_DIR
    woofers, notes = [], []
    for path in sorted(ts.glob("*.yaml")):
        try:
            cone = load_cone(path.stem, directory=ts)
            measured = QT.load_measurements(root, path.stem)
        except ValueError as exc:
            notes.append(f"{path.stem}: {exc}")
            continue
        woofers.append({"id": path.stem, "name": cone.name, "sd_cm2": round(cone.sd_cm2, 1), "fs_hz": cone.fs_hz,
                        "measured": measured is not None})
    horns, seen = [], set()
    try:
        snap = _snapshot(root)
    except FileNotFoundError as exc:
        return {"woofers": woofers, "compression_drivers": _compression_drivers(), "horns": [],
                "default_horn": None, "notes": [*notes, f"{exc}. See docs/guides/EXPLORER_DATA_BUNDLE.md."]}
    for fav in load_favorites(Path(root))["favorites"]:
        h = str(fav.get("design_hash") or "")
        if fav.get("status") == "retired" or h in seen:
            continue
        seen.add(h)
        try:
            _find(snap, h)
        except (FileNotFoundError, ValueError):
            continue
        horns.append({"id": h, "name": f"{fav.get('id')} {fav.get('title')}"})
    return {"woofers": woofers, "compression_drivers": _compression_drivers(), "horns": horns,
            "default_horn": DEFAULT_HORN, "notes": notes}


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


def hw_quick(root, q: dict) -> dict:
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
    snap = _snapshot(root)
    i = _find(snap, str(one("horn", DEFAULT_HORN)))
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
