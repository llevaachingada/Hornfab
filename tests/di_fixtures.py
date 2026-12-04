"""DI test fixtures: tiny, deterministic Explorer snapshots for the diagnosis/evidence tests.

The builders write the same on-disk shape the production snapshot uses (``snapshot-<gen>.json.gz``
plus ``snapshot-<gen>.curves.npz``), so tests exercise ``explorer.query.Snapshot`` itself rather
than a mock. No production rebuild, no run-directory scan, no solver.

Typical use::

    from di_fixtures import di_repo, write_snapshot, obs, grid_rows

    root, snap = di_repo(tmp_path)
    ref = observation_ref(snap, "runs/r_cd/designs/cxxxxxxxxxxx")
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import numpy as np

GEN = "20260101T000000Z-deadbeef00"
SCHEMA = "horn_explorer_snapshot_v2"

DEFAULT_FREQS = [630.0, 800.0, 1000.0, 1250.0, 1600.0, 2000.0, 2500.0, 3150.0,
                 4000.0, 5000.0, 6300.0, 8000.0]
SPARSE_FREQS = [630.0, 800.0, 1000.0, 1600.0, 2000.0, 6300.0, 8000.0, 10000.0]

_FEATURES = {
    "status": "ok", "schema": "horn_explorer_features_v1", "method": "features-v1",
    "conv_key": "testconv", "reasons": [], "balloon_grid": "bt",
    "loading_onset_hz": None, "loading_status": "not_reached",
    "distance_m": 10.0, "source_motion_recorded": "normal",
    "source_motion": "normal", "source_motion_basis": "recorded",
}


def grid_rows(rows, freqs, *, bw_h, bw_v, di=None, ml_h=None, ml_v=None,
              ml_h_cens=None, ml_v_cens=None, cut_out_h=None, cut_out_v=None,
              re_z=None, fdi=None) -> dict:
    """One grid's arrays. ``rows`` are observation indexes; missing arrays stay absent."""
    def arr(values, n):
        if values is None:
            return np.full((len(rows), n), np.nan, dtype=float)
        return np.asarray(values, dtype=float)

    n = len(freqs)
    out = {"rows": np.asarray(rows, dtype=np.int64),
           "freqs": np.asarray(freqs, dtype=float),
           "bw_h": arr(bw_h, n), "bw_v": arr(bw_v, n), "di": arr(di, n)}
    for name, values in (("ml_h", ml_h), ("ml_v", ml_v), ("ml_h_cens", ml_h_cens),
                         ("ml_v_cens", ml_v_cens), ("cut_out_h", cut_out_h),
                         ("cut_out_v", cut_out_v), ("re_z", re_z), ("fdi", fdi)):
        if values is not None:
            out[name] = arr(values, n)
    return out


def obs(key: str, *, grid: str = "g_main", **overrides) -> dict:
    """One observation row with the production field names."""
    row = {
        "key": key,
        "run": str(Path(key).parent.parent.as_posix()),
        "grid": grid,
        "family": "OSSE", "tier": "screen", "method": "cma",
        "design_hash": key.rsplit("/", 1)[-1][:12].ljust(12, "0"),
        "physical_id": None, "metrics_sha256": "m" * 16, "dup_of": None,
        "dup_keys": None, "physical_id_conflict": False,
        "dims_mm": [400.0, 300.0, 250.0],
        "scalars": {"f_load_hz": 600.0, "di_slope_db_per_dec": 1.0},
        "exclusion": None, "has_response": True, "curve_shape_ok": True,
        "study_links": [], "solver_sha": "test", "response_digest": "d" * 64,
        "features": dict(_FEATURES),
    }
    nested = overrides.pop("features", None)
    row.update(overrides)
    if nested:
        row["features"] = {**row["features"], **nested}
    if row.get("physical_id") is None:
        row["physical_id"] = ("p" + row["design_hash"]).ljust(16, "0")[:16]
    return row


def write_snapshot(tmp_path, observations: list[dict], grids: dict[str, dict], *,
                   generation: str = GEN, conventions: dict | None = None) -> Path:
    """Write one snapshot generation under ``<tmp>/runs/explorer`` and return its JSON path."""
    outdir = Path(tmp_path) / "runs" / "explorer"
    outdir.mkdir(parents=True, exist_ok=True)
    snapshot = {
        "generation": generation, "schema": SCHEMA, "schema_version": 2,
        "content_identity": "0" * 64, "built_utc": "2026-01-01T00:00:00Z",
        "n_observations": len(observations), "observations": observations,
        "proposals": [], "tiers": [],
        "conventions": conventions if conventions is not None else {
            "testconv": {"conventions": {
                "source_motion": "normal", "distance_m": 10.0,
                "z_throat_convention": "exp(-i*omega*t); z = Z_specific/(rho*c)",
                "balloon_layout": "theta-major", "angle_convention": "ascending -90..+90",
                "spl_reference": "absolute dB re 20 uPa",
            }, "n": len(observations)}},
        "feature_stats": {"status": {"ok": len(observations)}},
        "scan_stats": {}, "size_stats": {}, "grids": sorted(grids), "sources": {},
    }
    path = outdir / f"snapshot-{generation}.json.gz"
    with gzip.open(path, "wt", encoding="utf-8") as fh:
        json.dump(snapshot, fh, sort_keys=True)
    arrays = {}
    for gid, values in grids.items():
        for name, array in values.items():
            arrays[f"{gid}__{name}"] = np.asarray(array)
    np.savez_compressed(outdir / f"snapshot-{generation}.curves.npz", **arrays)
    return path


def load(tmp_path):
    from hornlab_search.explorer.query import Snapshot

    return Snapshot(next((Path(tmp_path) / "runs" / "explorer").glob("snapshot-*.json.gz")))


# --------------------------------------------------------------------------- a small repo

def di_repo(tmp_path, *, generation: str = GEN):
    """A snapshot with the gold-fixture horns of rulebook 02 section 8 (all in one generation).

    ============ ==========================================================================
    key stem     purpose
    ============ ==========================================================================
    ``cd``       CD horn, V narrower than a 40-60 deg corridor in two adjacent HF bins
    ``single``   same symptom in one bin only (isolated -> ``incomplete``)
    ``censor``   censored lower bound inside the corridor (``indeterminate``)
    ``wide``     censored lower bound above the corridor max (``COV_V_WIDE``)
    ``legacy``   no main-lobe arrays (``LEGACY_WIDTH_ONLY``)
    ``sparse``   a 0.6-octave internal gap (policy 0.5 -> unsupported)
    ``load``     Re(z) below 0.7 in the low band
    ``lobe``     a detached lobe at -4 dB
    ``mirror``   folded mirror of ``cd``
    ============ ==========================================================================
    """
    freqs = list(DEFAULT_FREQS)
    n = len(freqs)
    h_ok = [80.0] * n
    cd_v = [60.0, 60.0, 60.0, 60.0, 58.0, 55.0, 52.0, 48.0, 45.0, 42.0, 38.2, 35.0]

    specs = [
        ("cd", "g_main", "FREEFORM", dict(ml_h=h_ok, ml_v=cd_v, ml_h_cens=[0] * n,
                                          ml_v_cens=[0] * n, bw_h=h_ok, bw_v=cd_v)),
        ("single", "g_main", "OSSE", dict(bw_h=h_ok,
                                          bw_v=[60.0] * 10 + [38.0, 60.0],
                                          ml_h=h_ok, ml_v=[60.0] * 10 + [38.0, 60.0])),
        ("censor", "g_main", "OSSE", dict(bw_h=h_ok, bw_v=[60.0] * 10 + [38.0, 38.0],
                                          ml_h=h_ok, ml_v=[60.0] * 10 + [38.0, 38.0],
                                          ml_v_cens=[0] * 10 + [1, 1])),
        ("wide", "g_main", "OSSE", dict(bw_h=h_ok, bw_v=[60.0] * 10 + [70.0, 70.0],
                                        ml_h=h_ok, ml_v=[60.0] * 10 + [70.0, 70.0],
                                        ml_v_cens=[0] * 10 + [1, 1])),
        ("legacy", "g_main", "OSSE", dict(bw_h=h_ok, bw_v=cd_v,
                                          features={"status": "missing", "conv_key": None})),
        ("sparse", "g_sparse", "OSSE", dict(bw_h=[80.0] * len(SPARSE_FREQS),
                                            bw_v=[60.0] * len(SPARSE_FREQS))),
        ("load", "g_main", "OSSE", dict(bw_h=h_ok, bw_v=[60.0] * n,
                                        re_z=[0.55, 0.58, 0.62, 0.80, 0.90, 1.00,
                                              1.10, 1.15, 1.20, 1.25, 1.30, 1.35])),
        ("lobe", "g_main", "OSSE", dict(bw_h=h_ok, bw_v=[60.0] * n,
                                        cut_out_v=[-20.0] * 10 + [-4.0, -4.0])),
        ("mirror", "g_main", "FREEFORM", dict(bw_h=h_ok, bw_v=cd_v, ml_h=h_ok, ml_v=cd_v,
                                              dup_of="runs/r_cd/designs/cxxxxxxxxxxx")),
    ]
    observations: list[dict] = []
    per_obs: list[dict] = []
    for stem, grid_id, family, arrays in specs:
        key = f"runs/r_{stem}/designs/{stem[:1].ljust(12, 'x')}"
        row = obs(key, grid=grid_id, family=family, design_hash=(stem[0] * 12),
                  **{k: v for k, v in arrays.items() if k == "features"})
        observations.append(row)
        per_obs.append({k: v for k, v in arrays.items() if k != "features"})
    # The mirror must point at the cd key as built.
    observations[8]["dup_of"] = observations[0]["key"]

    def gather(grid_id: str, freqs_list: list[float]) -> dict:
        idx = [i for i, row in enumerate(observations) if row["grid"] == grid_id]

        def col(name):
            vals = []
            for i in idx:
                v = per_obs[i].get(name)
                vals.append([float("nan")] * len(freqs_list) if v is None else list(v))
            return vals

        return grid_rows(idx, freqs_list, bw_h=col("bw_h"), bw_v=col("bw_v"),
                         ml_h=col("ml_h"), ml_v=col("ml_v"),
                         ml_h_cens=col("ml_h_cens"), ml_v_cens=col("ml_v_cens"),
                         cut_out_v=col("cut_out_v"), re_z=col("re_z"))

    grids = {"g_main": gather("g_main", freqs), "g_sparse": gather("g_sparse", SPARSE_FREQS)}
    write_snapshot(tmp_path, observations, grids, generation=generation)
    return Path(tmp_path), load(tmp_path)
