r"""Reproduce the 2026-12-08 driver/crossover table for the 1.4-inch favourites.

CPU-only, read-only over stored solves.  It does not call a solver, mesher or GPU.

Usage (from the worktree root, with the main checkout's data readable):
    $env:PYTHONPATH='C:\Users\hunte\Hrns\hornfab-build-lane'
    C:\Users\hunte\Hrns\hornlab-search\.venv\Scripts\python.exe \
        docs/evidence/driver_crossover_2026-12-08/reproduce.py \
        --data-root C:/Users/hunte/Hrns/hornlab-search

What it does:
  * reads the owner's starred 1.4-inch favourites (FAV-001/003/006/007/008/009/010/011)
    from the main checkout's stored runs, using the exact starred design hash;
  * reads the six 1.4-inch driver entries in drivers/catalog/ (published facts only);
  * builds the [assumed] 1.4-inch driver bracket (Gate A, extended with Re/Le ranges) and runs
    hornlab_search.driver.compression.drive over each stored throat impedance at 1 W into the
    nominal impedance;
  * reports the central value and the min/max envelope over the bracket at 700/800/900/1000 Hz,
    with a 2nd-order (12 dB/oct) and 4th-order (24 dB/oct) ideal Butterworth high-pass;
  * checks the driver circuit against the published free-air impedance curve of the
    Eighteen Sound ND1460A-8 (older 8-ohm datasheet) and the makers' sensitivity references;
  * writes CSV/JSON into this folder and prints a short summary.

No new driver file is written into examples/drivers/: no maker publishes the Sd/Mmd/fs/Cms/Qms/Bl
needed by the P12 model for these drivers, so a datasheet-complete file cannot be made without
guessing.  The assumption bracket lives in ASSUMPTIONS below and in assumptions.json.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import itertools
import json
import math
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import yaml

REPO = Path(__file__).resolve().parents[3]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from hornlab_search.driver.compression import CompressionDriver, drive  # noqa: E402
from hornlab_search.mesh.throat_check import fits_exit, throat_shape  # noqa: E402
from hornlab_search.metrics.loudness import horn_loudness  # noqa: E402
from hornlab_search.solve.cache import load_response  # noqa: E402

OUT = Path(__file__).resolve().parent
EVAL_HZ = (700.0, 800.0, 900.0, 1000.0)
EXTRA_HZ = (1100.0, 1200.0)   # 1200 is the HD1480T description-conflict value; 1100 is headroom
HALF_HZ = tuple(fc / 2.0 for fc in EVAL_HZ + EXTRA_HZ)   # 350/400/450/500/550/600 for the slope check
SLOPES = {2: "12 dB/oct (2nd-order Butterworth)", 4: "24 dB/oct (4th-order Butterworth)"}
PRIMARY_ORDER = 2
Z_LOADED = 0.7
Z_HALF = 0.5

# ----------------------------------------------------------------------------- inputs

FAVOURITES = [
    {"id": "FAV-001", "run": "20261120T084006Z-screen-fc4e18", "design": "4140768780f0",
     "label": "Crowe-X OS-SE (v11 completion best)", "family": "FREEFORM / osse_rollback",
     "f0_hz": 700.0},
    {"id": "FAV-003", "run": "20261120T205235Z-screen-f96805", "design": "c6f0d22ff2b0",
     "label": "Crowe compact c500 xo900", "family": "FREEFORM / osse_rollback", "f0_hz": 900.0},
    {"id": "FAV-006", "run": "20261125T185314Z-screen-5194ae", "design": "aa8c16949362",
     "label": "rolled_v3_s2", "family": "FREEFORM / rolled_family_rect_bb_v1", "f0_hz": 900.0},
    {"id": "FAV-007", "run": "20261122T161653Z-screen-c963ef", "design": "ce14b43d58c8",
     "label": "x_s2b_fold_open_b", "family": "OSSE / x_s2b", "f0_hz": 1000.0},
    {"id": "FAV-008", "run": "20261126T134417Z-screen-73885f", "design": "6a04b927cdaa",
     "label": "sculpted_beak_r4", "family": "FREEFORM / sculpted_rosse_meridians_v1", "f0_hz": 900.0},
    {"id": "FAV-009", "run": "20261126T023830Z-screen-8991b8", "design": "ade407ab4ebf",
     "label": "iwar_beak_pm5", "family": "FREEFORM / beak_v1", "f0_hz": 900.0,
     "note": "exact starred hash ade407ab4ebf (eval 96); the run's lowest-J design is e4c1f7c32297 and is NOT used"},
    {"id": "FAV-010", "run": "20261126T115134Z-screen-2f0c92", "design": "29362ea758c4",
     "label": "sculpted_sweep_r3", "family": "FREEFORM / sculpted_rosse_meridians_v1", "f0_hz": 900.0},
    {"id": "FAV-011", "run": "20261201T014950Z-screen-a09307", "design": "359540d37d77",
     "label": "rd2c_B_y01", "family": "FREEFORM / sculpted_rosse_dir_v2p", "f0_hz": 700.0},
]

# The six 1.4-inch entries in drivers/catalog/.  The YAMLs are read, never edited.
CATALOG = {
    "HF1440-8": "drivers/catalog/faitalpro_hf1440_8.yaml",
    "HF146-16": "drivers/catalog/faitalpro_hf146_16.yaml",
    "DE1090TN-16": "drivers/catalog/bc_de1090tn_16.yaml",
    "ND1460A-16": "drivers/catalog/eighteensound_nd1460a_16.yaml",
    "HD1480T-8": "drivers/catalog/eighteensound_hd1480t_8.yaml",
    "CDX14-3050-8": "drivers/catalog/celestion_cdx14_3050_8.yaml",
}

# Additional published facts opened/read on 2026-12-08, outside the catalog schema.
# Every entry says exactly where it came from; a missing entry stays missing (no inference).
EXTRA_FACTS = {
    "HF1440-8": {
        "min_impedance_ohm": 8.3,
        "min_impedance_condition": "maker datasheet, Minimum Impedance 8.3 Ohm",
        "net_air_volume_dm3": 0.55,
        "net_air_volume_condition": "maker datasheet, 'net air volume filled by HF driver' 0.55 dm3",
        "impedance_curve": "yes, maker datasheet graph",
        "impedance_curve_condition": ("graph-read: ~100 ohm peak at ~750 Hz and ~40 ohm second peak at ~1.7 kHz; "
                                      "the response curve is measured on LTH142; the impedance curve condition "
                                      "is not separately stated on the sheet"),
        "xmax_mm": None,
        "xmax_note": "not published (no Xmax / Xdamage / displacement limit on the sheet)",
        "distortion_pwt": ("third-party AudioHorn 1.4-inch test: H2/H3 and polar on X-Shape X34, 95 dB SPL "
                           "EQ-flat at 31.5 cm; exact HF1440-8; page also reports a 750 Hz high-SPL voice-coil "
                           "burn in one installation, replaced by an 18 Sound 1480"),
        "extra_sources": ["https://faitalpro.com/products/files/HF1440/8/HF1440_datasheet_8.pdf",
                          "https://audiohorn.net/test/compression-driver/1.4inch"],
        "related_variant_facts": "",
    },
    "HF146-16": {
        "min_impedance_ohm": 14.4,
        "min_impedance_condition": "maker datasheet, Minimum Impedance 14.4 Ohm",
        "net_air_volume_dm3": 0.55,
        "net_air_volume_condition": "maker datasheet, 'NET Air Volume filled by HF Driver' 0.55 dm3",
        "impedance_curve": "yes, maker datasheet graph",
        "impedance_curve_condition": ("graph-read: ~130 ohm peak at ~500 Hz and ~30 ohm second peak at ~1.1 kHz; "
                                      "response curve measured on LTH142; impedance curve condition not separately stated"),
        "xmax_mm": None,
        "xmax_note": "not published (no Xmax / Xdamage / displacement limit on the sheet)",
        "distortion_pwt": "no independent distortion/PWT measurement found for the HF146; AudioHorn tested the HF1460, a different driver",
        "extra_sources": ["https://faitalpro.com/products/files/HF146/16/HF146_datasheet_16.pdf"],
        "related_variant_facts": "",
    },
    "DE1090TN-16": {
        "min_impedance_ohm": None,
        "min_impedance_condition": "16 ohm page does not state it in the catalog; 8 ohm datasheet says 8.3 Ohm",
        "net_air_volume_dm3": None,
        "net_air_volume_condition": "not published",
        "impedance_curve": "no curve in the downloaded 16 ohm datasheet; independent 8 ohm test has free-air and ME90 plots",
        "impedance_curve_condition": ("AudioXpress Test Bench DE1090TN-8 (8 ohm): free-air and ME90 impedance plots; "
                                      "DCR 6.2 ohm, minimum 7.9 ohm at 4.2 kHz; not the 16 ohm variant"),
        "xmax_mm": None,
        "xmax_note": "not published (no Xmax / Xdamage / displacement limit)",
        "distortion_pwt": "AudioXpress Test Bench DE1090TN-8: distortion at 104 dB SPL/1 m on ME90 (8 ohm variant)",
        "extra_sources": ["https://www.toutlehautparleur.com/media/catalog/product/datasheet/bc/DE1090TN-8.pdf",
                          "https://audioxpress.com/article/test-bench-b-c-speakers-de1090tn-compression-driver"],
        "related_variant_facts": ("8 ohm datasheet/test: Re (DCR) 6.2 ohm, Le 0.18 mH, min Z 7.9 ohm at 4.2 kHz; "
                                  "8 ohm min Z text 8.3 ohm; not transferable to the 16 ohm Re"),
    },
    "ND1460A-16": {
        "min_impedance_ohm": 10.0,
        "min_impedance_condition": "16 ohm datasheet, Minimum Impedance 10.0 ohm (only 1.25x the 8 ohm variant's 8.0 ohm; recorded as a conflict, not resolved)",
        "net_air_volume_dm3": None,
        "net_air_volume_condition": "not published",
        "impedance_curve": "no curve in the downloaded 16 ohm 2-page PDF; older 8 ohm datasheet has a free-air impedance curve",
        "impedance_curve_condition": ("older 8 ohm datasheet (TakeSound-hosted): free-air impedance graph, peak ~80 ohm at "
                                      "~650-700 Hz, minimum 8 ohm at 3.5 kHz; Re 6.2 ohm, Le 124 uH, Bl 13.5; "
                                      "not the 16 ohm variant"),
        "xmax_mm": None,
        "xmax_note": "not published (no Xmax / Xdamage / displacement limit)",
        "distortion_pwt": ("AudioHorn 1.4-inch test includes an '18 Sound 1460' (exact variant not stated); "
                           "do not transfer it to ND1460A-16"),
        "extra_sources": ["https://www.takesound.pt/m/1404/nd1460a.PDF",
                          "https://audiohorn.net/test/compression-driver/1.4inch"],
        "related_variant_facts": "older 8 ohm datasheet: Re 6.2 ohm, Le 124 uH, Bl 13.5 T m, free-air impedance curve",
    },
    "HD1480T-8": {
        "min_impedance_ohm": 8.0,
        "min_impedance_condition": "8 ohm datasheet, Minimum Impedance 8.0 ohm",
        "net_air_volume_dm3": None,
        "net_air_volume_condition": "not published",
        "impedance_curve": "not in the downloaded 2-page datasheet; product page not checked for a graph",
        "impedance_curve_condition": "no numeric impedance curve found",
        "xmax_mm": None,
        "xmax_note": "not published (no Xmax / Xdamage / displacement limit)",
        "distortion_pwt": ("AudioHorn 1.4-inch test includes a '1480N' (neodymium, different from the ferrite HD1480T); "
                           "do not transfer it to HD1480T-8"),
        "extra_sources": ["https://www.eighteensound.it/en/products/hf-driver/1-4/8/HD1480T.pdf",
                          "https://audiohorn.net/test/compression-driver/1.4inch"],
        "related_variant_facts": "description says 'lowers the minimum crossover point value at 1,2kHz'; specification table says 0.8 kHz",
    },
    "CDX14-3050-8": {
        "min_impedance_ohm": None,
        "min_impedance_condition": "not stated in the downloaded datasheet",
        "net_air_volume_dm3": None,
        "net_air_volume_condition": "not published",
        "impedance_curve": "yes, maker datasheet graphs: plane-wave-tube and exponential-horn 90x40 response+impedance",
        "impedance_curve_condition": ("maker datasheet; PWT and exponential-horn curves are graphs only; tube diameter, "
                                      "drive level and exact measurement distance are not stated"),
        "xmax_mm": None,
        "xmax_note": "not published (no Xmax / Xdamage / displacement limit)",
        "distortion_pwt": "no independent distortion test found; maker power rating is 2 h on a plane-wave tube",
        "extra_sources": ["https://www.lautsprechershop.de/pdf/celestion/celestion_cdx14_3050.pdf"],
        "related_variant_facts": "16 ohm variant advertised, not catalogued",
    },
}

# [assumed] bracket.  No maker publishes Sd/Mmd/fs/Cms/Qms/Bl for these drivers; the Gate A
# bracket (tools/analysis/xo_loading_report.py) is the only repo precedent.  Re/Le are fixed where
# the maker publishes them and ranged elsewhere.  Every value here is an assumption, not a
# datasheet value; the two published Bl values the range covers are ND1460A 13.5 and RCF ND950 17.6.
COMMON = {
    "sd_cm2": [30.0, 45.0],
    "mmd_g": [1.5, 3.0],
    "qms": [2.0, 5.0],
    "front_chamber_cm3": [0.0, 3.0],
}

MODEL_DRIVERS = [
    {"id": "HF1440-8", "nominal_ohm": 8.0, "power_aes_w": 120.0, "min_crossover_hz": 700.0,
     "re_ohm": [6.8, 6.8], "re_grade": "published (Re 6.8 ohm)",
     "le_mh": [0.02, 0.10], "le_grade": "assumed (no Le published)",
     "bl_tm": [12.0, 18.0], "bl_grade": "assumed (no Bl published; Gate A range)",
     "fs_hz": [600.0, 750.0], "fs_grade": "assumed (constrained by the published impedance peak ~750 Hz; curve condition not separately stated, response curve is on LTH142)"},
    {"id": "HF146-16", "nominal_ohm": 16.0, "power_aes_w": 80.0, "min_crossover_hz": 900.0,
     "re_ohm": [11.0, 11.0], "re_grade": "published (Re 11 ohm)",
     "le_mh": [0.02, 0.10], "le_grade": "assumed (no Le published)",
     "bl_tm": [12.0, 18.0], "bl_grade": "assumed (no Bl published; Gate A range)",
     "fs_hz": [450.0, 550.0], "fs_grade": "assumed (constrained by the published impedance peak ~500 Hz; curve condition not separately stated, response curve is on LTH142)"},
    {"id": "DE1090TN-16", "nominal_ohm": 16.0, "power_aes_w": 120.0, "min_crossover_hz": 800.0,
     "re_ohm": [8.0, 13.6], "re_grade": "assumed (16 ohm Re not published; range 0.5-0.85x nominal)",
     "le_mh": [0.18, 0.18], "le_grade": "published (Le 0.18 mH)",
     "bl_tm": [12.0, 18.0], "bl_grade": "assumed (no Bl published; Gate A range)",
     "fs_hz": [450.0, 700.0], "fs_grade": "assumed (no published free-air curve for the 16 ohm variant)"},
    {"id": "ND1460A-16", "nominal_ohm": 16.0, "power_aes_w": 80.0, "min_crossover_hz": 800.0,
     "re_ohm": [6.5, 9.9], "re_grade": "assumed (16 ohm Re not published; bounded by published min Z 10.0 ohm)",
     "le_mh": [0.12, 0.25], "le_grade": "assumed (8 ohm Le 124 uH published; 16 ohm not published)",
     "bl_tm": [12.0, 18.0], "bl_grade": "assumed (8 ohm Bl 13.5 published; not the 16 ohm variant)",
     "fs_hz": [600.0, 700.0], "fs_grade": "assumed (constrained by the older 8 ohm free-air peak ~650-700 Hz)"},
    {"id": "HD1480T-8", "nominal_ohm": 8.0, "power_aes_w": 100.0, "min_crossover_hz": 800.0,
     "min_crossover_alt_hz": 1200.0,
     "re_ohm": [4.8, 7.5], "re_grade": "assumed (Re not published; bounded by published min Z 8.0 ohm)",
     "le_mh": [0.02, 0.10], "le_grade": "assumed (no Le published)",
     "bl_tm": [12.0, 18.0], "bl_grade": "assumed (no Bl published; Gate A range)",
     "fs_hz": [450.0, 700.0], "fs_grade": "assumed (no published free-air curve)"},
    {"id": "CDX14-3050-8", "nominal_ohm": 8.0, "power_aes_w": 75.0, "min_crossover_hz": 1000.0,
     "re_ohm": [4.8, 6.8], "re_grade": "assumed (Re not published; 0.6-0.85x nominal)",
     "le_mh": [0.02, 0.10], "le_grade": "assumed (no Le published)",
     "bl_tm": [12.0, 18.0], "bl_grade": "assumed (no Bl published; Gate A range)",
     "fs_hz": [450.0, 650.0], "fs_grade": "assumed (PWT impedance curve peak is broad ~400-500 Hz; not numeric)"},
]

PUBLISHED_SENS = {
    "HF1440-8": (109.0, "1 W / 1 m, averaged within the frequency range, FaitalPRO LTH142 horn"),
    "HF146-16": (109.0, "1 W / 1 m, averaged within the frequency range, FaitalPRO LTH142 horn"),
    "DE1090TN-16": (109.0, "4 V for 16 ohm nominal, B&C ME90 horn"),
    "ND1460A-16": (110.0, "2.83 V for 8 ohm nominal (verbatim note on the 16 ohm sheet), XR1464C horn"),
    "HD1480T-8": (109.0, "2.83 V for 8 ohm nominal, XR1464C horn"),
    "CDX14-3050-8": (106.5, "1 W / 1 m on axis using a typical horn, 2 pi anechoic"),
}

# Published ND1460A-8 free-air points used for the only numeric check (graph-read values carry ~).
VALIDATION_ND1460A = [
    (100.0, 6.2, "text: DC resistance 6.2 ohm; graph baseline ~6-7 ohm"),
    (650.0, 80.0, "graph-read: peak ~80 ohm at ~650-700 Hz"),
    (700.0, 80.0, "graph-read: peak ~80 ohm at ~650-700 Hz"),
    (1000.0, 25.0, "graph-read: approximate, ~25 ohm"),
    (3500.0, 8.0, "text: minimum impedance 8 ohm at 3500 Hz"),
    (10000.0, 12.0, "graph-read: approximate, ~12 ohm"),
]

# ----------------------------------------------------------------------------- helpers


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git_head(path: Path) -> str:
    try:
        return subprocess.check_output(["git", "-C", str(path), "rev-parse", "HEAD"],
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:  # noqa: BLE001 - provenance only
        return ""


def interp_log(f, y, at: float) -> float:
    """Linear interpolation of y against log(f); NaN outside the finite range."""
    f = np.asarray(f, float)
    y = np.asarray(y, float)
    ok = np.isfinite(y)
    if ok.sum() < 2 or not (f[ok].min() <= at <= f[ok].max()):
        return float("nan")
    return float(np.interp(math.log(at), np.log(f[ok]), y[ok]))


def interp_loglog(f, y, at: float) -> float:
    """log-log interpolation for positive quantities such as excursion (1/f^2 below fs)."""
    f = np.asarray(f, float)
    y = np.asarray(y, float)
    ok = np.isfinite(y) & (y > 0.0)
    if ok.sum() < 2 or not (f[ok].min() <= at <= f[ok].max()):
        return float("nan")
    return float(math.exp(np.interp(math.log(at), np.log(f[ok]), np.log(y[ok]))))


def butterworth_hp_db(f_hz: float, fc_hz: float, order: int) -> float:
    """|H| in dB of an ideal Butterworth voltage high-pass (no impedance interaction)."""
    x = float(f_hz) / float(fc_hz)
    mag = x ** order / math.sqrt(1.0 + x ** (2 * order))
    return 20.0 * math.log10(mag) if mag > 0.0 else float("-inf")


def central(rng):
    return 0.5 * (float(rng[0]) + float(rng[1]))


def fmt(x, nd=2) -> str:
    if x is None:
        return ""
    try:
        x = float(x)
    except (TypeError, ValueError):
        return str(x)
    if not math.isfinite(x):
        return ""
    return f"{x:.{nd}f}"


def write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in fields})


def driver_dict(drv: dict, values: dict) -> dict:
    return {
        "name": drv["id"],
        "re_ohm": values["re_ohm"],
        "sd_cm2": values["sd_cm2"],
        "mmd_g": values["mmd_g"],
        "fs_hz": values["fs_hz"],
        "qms": values["qms"],
        "bl_tm": values["bl_tm"],
        "le_mh": values["le_mh"],
        "front_chamber_cm3": values["front_chamber_cm3"],
        "nominal_impedance_ohm": drv["nominal_ohm"],
        "power_aes_w": drv["power_aes_w"],
        "min_crossover_hz": drv["min_crossover_hz"],
        "exit_diameter_mm": None,
        "published_sensitivity_db": None,
        "source": "docs/evidence/driver_crossover_2026-12-08/assumptions.json",
        "notes": "assumed bracket member; not a datasheet-complete driver",
    }


def bracket(drv: dict):
    keys = ["sd_cm2", "mmd_g", "bl_tm", "fs_hz", "qms", "front_chamber_cm3", "re_ohm", "le_mh"]
    ranges = {**COMMON, "bl_tm": drv["bl_tm"], "fs_hz": drv["fs_hz"],
              "re_ohm": drv["re_ohm"], "le_mh": drv["le_mh"]}
    values = [sorted({float(v) for v in ranges[k]}) for k in keys]
    for combo in itertools.product(*values):
        yield dict(zip(keys, combo))


def driver_central_values(drv: dict) -> dict:
    return {
        "sd_cm2": central(COMMON["sd_cm2"]),
        "mmd_g": central(COMMON["mmd_g"]),
        "qms": central(COMMON["qms"]),
        "front_chamber_cm3": central(COMMON["front_chamber_cm3"]),
        "bl_tm": central(drv["bl_tm"]),
        "fs_hz": central(drv["fs_hz"]),
        "re_ohm": central(drv["re_ohm"]),
        "le_mh": central(drv["le_mh"]),
    }


def load_favourite(data_root: Path, fav: dict) -> tuple[object, dict]:
    run_dir = data_root / "runs" / fav["run"]
    design_dir = run_dir / "designs" / fav["design"]
    resp_path = design_dir / "response.npz"
    if not resp_path.exists():
        raise SystemExit(f"missing response: {resp_path}")
    cfg = yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8")) or {}
    search = {}
    for line in (run_dir / "search.ndjson").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("design_hash") == fav["design"]:
            search = r
            break
    resp = load_response(resp_path)
    meta = resp.meta or {}
    shape = throat_shape(design_dir / "mesh.msh")
    brief_exit = 2.0 * float(((cfg.get("brief") or {}).get("driver") or {}).get("exit_radius_mm") or float("nan"))
    ok_fit, fit_reason = fits_exit(shape, brief_exit)
    f = np.asarray(resp.freqs_hz, float)
    z = np.asarray(resp.z_throat, complex)
    hl = horn_loudness(resp, f0_hz=fav["f0_hz"])
    # continuous loaded crossing: first solved point from which Re z stays >= 0.5, then log-linear
    zr = np.real(z)
    idx = None
    for i in range(f.size):
        if np.all(zr[i:] >= Z_HALF):
            idx = i
            break
    if idx is None:
        f_loaded_interp = float("nan")
    elif idx == 0:
        f_loaded_interp = float(f[0])
    else:
        z0, z1 = float(zr[idx - 1]), float(zr[idx])
        frac = (Z_HALF - z0) / (z1 - z0) if z1 != z0 else 0.0
        f_loaded_interp = float(math.exp(math.log(f[idx - 1]) + frac * (math.log(f[idx]) - math.log(f[idx - 1]))))
    re_z = {x: interp_log(f, zr, x) for x in EVAL_HZ}
    gap_exact = max(0.0, 10.0 * math.log10(Z_LOADED / re_z[fav["f0_hz"]])) if re_z[fav["f0_hz"]] > 0 else float("nan")
    row = {
        "favourite": fav["id"], "run": fav["run"], "design_hash": fav["design"],
        "label": fav["label"], "family": fav["family"], "target_f0_hz": fav["f0_hz"],
        "J": search.get("objective"), "eval_no": search.get("n"),
        "brief_exit_mm": brief_exit,
        "throat_width_mm": shape.get("width_mm"), "throat_height_mm": shape.get("height_mm"),
        "throat_area_mm2": shape.get("area_mm2"), "roundness": shape.get("roundness"),
        "equiv_diameter_mm": (2000.0 * math.sqrt(shape["area_mm2"] / math.pi) if shape.get("area_mm2") else None),
        "fits_brief_exit": ok_fit, "fit_reason": fit_reason,
        "f_loaded_grid_hz": hl.get("f_loaded_hz"), "f_loaded_interp_hz": f_loaded_interp,
        "output_gap_grid_db": hl.get("output_gap_at_f0_db"), "output_gap_interp_f0_db": gap_exact,
        "response_sha256": sha256(resp_path), "config_sha256": sha256(run_dir / "config.yaml"),
        "is_partial": meta.get("is_partial"), "cancelled": meta.get("cancelled"),
        "convergence_info": sorted({d.get("convergence_info") for d in (meta.get("native_diagnostics") or [])}
                                   ) if isinstance(meta.get("native_diagnostics"), list) else None,
        "angle_count": meta.get("angle_count"), "balloon_grid": meta.get("balloon_grid"),
        "distance_m": meta.get("distance_m"), "quadrants": meta.get("quadrants"),
        "source_motion": meta.get("source_motion"), "mesh_scale": meta.get("mesh_scale"),
        "spl_reference": meta.get("spl_reference"),
        "z_throat_convention": meta.get("z_throat_convention"),
        "requested_frequency_count": meta.get("requested_frequency_count"),
        "n_freqs": int(f.size), "freqs_hz": list(map(float, f)),
    }
    for x in EVAL_HZ:
        row[f"re_z_{int(x)}"] = re_z[x]
        row[f"loading_db_{int(x)}"] = 10.0 * math.log10(re_z[x]) if re_z[x] > 0 else float("nan")
        row[f"onaxis_db_per_mps_{int(x)}"] = interp_log(f, hl["onaxis_db_per_mps"], x)
    return resp, row


def driver_facts_rows() -> list[dict]:
    rows = []
    for did, rel in CATALOG.items():
        spec = yaml.safe_load((REPO / rel).read_text(encoding="utf-8"))
        ident = spec.get("identity") or {}
        iface = spec.get("interface") or {}
        limits = spec.get("limits") or {}
        model = spec.get("model") or {}
        pub = model.get("published") or {}
        extra = EXTRA_FACTS.get(did, {})
        missing = []
        for k in ("sd_cm2", "mmd_g", "fs_hz", "cms_mm_per_n", "qms", "bl_tm", "xmax_mm"):
            if k == "xmax_mm":
                if not limits.get("xmax_mm") and extra.get("xmax_mm") is None:
                    missing.append(k)
            elif k not in pub or pub.get(k) is None:
                missing.append(k)
        if pub.get("re_ohm") is None:
            missing.append("re_ohm")
        if pub.get("le_mh") is None:
            missing.append("le_mh")
        row = {
            "driver": did, "variant": ident.get("variant"), "manufacturer": ident.get("manufacturer"),
            "model": ident.get("model"), "impedance_ohm": ident.get("impedance_ohm"),
            "nominal_exit": iface.get("nominal_exit"), "actual_exit_mm": iface.get("actual_exit_diameter_mm"),
            "exit_angle_deg": iface.get("exit_angle_deg"), "exit_angle_convention": iface.get("exit_angle_convention"),
            "adaptation_throat": iface.get("adaptation_throat"),
            "min_crossover_hz": limits.get("min_crossover_hz"),
            "min_crossover_filter": limits.get("min_crossover_filter"),
            "min_crossover_condition": limits.get("min_crossover_condition"),
            "power_aes_w": limits.get("power_aes_w"), "power_condition": limits.get("power_condition"),
            "sensitivity_db": limits.get("sensitivity_db"),
            "sensitivity_condition": limits.get("sensitivity_condition"),
            "frequency_range_hz": limits.get("frequency_range_hz"),
            "re_ohm": pub.get("re_ohm"), "le_mh": pub.get("le_mh"),
            "min_impedance_ohm": extra.get("min_impedance_ohm"),
            "min_impedance_condition": extra.get("min_impedance_condition"),
            "net_air_volume_dm3": extra.get("net_air_volume_dm3"),
            "net_air_volume_condition": extra.get("net_air_volume_condition"),
            "xmax_mm": extra.get("xmax_mm"), "xmax_note": extra.get("xmax_note"),
            "impedance_curve": extra.get("impedance_curve"),
            "impedance_curve_condition": extra.get("impedance_curve_condition"),
            "distortion_pwt": extra.get("distortion_pwt"),
            "source_url": ident.get("source_url"),
            "source_retrieved_utc": ident.get("source_retrieved_utc"),
            "evidence_grade": ident.get("evidence_grade"),
            "missing_fields": ";".join(missing),
            "related_variant_facts": extra.get("related_variant_facts"),
            "extra_sources": ";".join(extra.get("extra_sources") or []),
            "notes": spec.get("notes"),
        }
        rows.append(row)
    return rows


# ----------------------------------------------------------------------------- main


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data-root", default=r"C:/Users/hunte/Hrns/hornlab-search",
                    help="main checkout holding runs/ (read-only)")
    args = ap.parse_args(argv)
    t0 = time.time()
    data_root = Path(args.data_root)
    import hornlab_search
    print(f"hornlab_search: {hornlab_search.__file__}")
    if REPO not in Path(hornlab_search.__file__).resolve().parents:
        raise SystemExit(f"hornlab_search is not the worktree copy: {hornlab_search.__file__}")
    if not (data_root / "runs").is_dir():
        raise SystemExit(f"data root has no runs/: {data_root}")

    OUT.mkdir(parents=True, exist_ok=True)

    # 1. favourites + horn-only rows
    horn_rows, responses = [], {}
    for fav in FAVOURITES:
        resp, row = load_favourite(data_root, fav)
        responses[fav["id"]] = resp
        horn_rows.append({**fav, **row})
        print(f"{fav['id']}: throat {row['throat_width_mm']:.2f}x{row['throat_height_mm']:.2f} mm, "
              f"f_loaded grid/interp {row['f_loaded_grid_hz']:.0f}/{row['f_loaded_interp_hz']:.0f} Hz")

    # 2. driver facts
    fact_rows = driver_facts_rows()

    # 3. bracket + model
    model_corner_rows, model_slope_rows, model_builder_rows = [], [], []
    diff_rows = []
    central_spl = {}  # (driver, fav, hz) -> central 1 W SPL (raw)
    for drv in MODEL_DRIVERS:
        did = drv["id"]
        cvals = driver_central_values(drv)
        cdrv = CompressionDriver.from_dict(driver_dict(drv, cvals))
        members = [CompressionDriver.from_dict(driver_dict(drv, v)) for v in bracket(drv)]
        print(f"{did}: bracket {len(members)} members (central Re {cvals['re_ohm']:.2f}, fs {cvals['fs_hz']:.0f})")
        for fav in FAVOURITES:
            fid = fav["id"]
            resp = responses[fid]
            f = np.asarray(resp.freqs_hz, float)
            # central
            oc = drive(cdrv, resp, volts_rms=cdrv.volts_for_watts(1.0))
            # bracket arrays: add the half-corner frequencies so the slope check uses the
            # same bracket members, not a central-only fallback.
            grid = EVAL_HZ + EXTRA_HZ + HALF_HZ
            spl_raw = {x: [] for x in grid}
            exc_raw = {x: [] for x in grid}
            p_raw = {x: [] for x in grid}
            for d in members:
                o = drive(d, resp, volts_rms=d.volts_for_watts(1.0))
                for x in grid:
                    spl_raw[x].append(interp_log(f, o["spl_onaxis_db"], x))
                    exc_raw[x].append(interp_loglog(f, o["excursion_mm_peak"], x))
                    p_raw[x].append(interp_log(f, o["electrical_power_w"], x))
            for x in grid:
                central_spl[(did, fid, x)] = interp_log(f, oc["spl_onaxis_db"], x)
            # corner / one-octave-below / builder
            for fc in EVAL_HZ + EXTRA_HZ:
                spl_c = interp_log(f, oc["spl_onaxis_db"], fc)
                exc_c = interp_loglog(f, oc["excursion_mm_peak"], fc)
                p_c = interp_log(f, oc["electrical_power_w"], fc)
                for order in (2, 4):
                    # at the corner the Butterworth magnitude is -3.01 dB for both orders
                    s = np.array(spl_raw[fc], float) + butterworth_hp_db(fc, fc, order)
                    e = np.array(exc_raw[fc], float) * 10.0 ** (butterworth_hp_db(fc, fc, order) / 20.0)
                    p = np.array(p_raw[fc], float) * 10.0 ** (butterworth_hp_db(fc, fc, order) / 10.0)
                    if order == PRIMARY_ORDER:
                        s_c = spl_c + butterworth_hp_db(fc, fc, order)
                        e_c = exc_c * 10.0 ** (butterworth_hp_db(fc, fc, order) / 20.0)
                        model_corner_rows.append({
                            "favourite": fid, "driver": did, "corner_hz": fc,
                            "n_members": len(members),
                            "spl_1w_raw_central": spl_c, "spl_1w_xo_central": s_c,
                            "exc_1w_raw_central": exc_c, "exc_1w_xo_central": e_c,
                            "spl_1w_raw_med": float(np.nanmedian(np.array(spl_raw[fc]))),
                            "spl_1w_raw_min": float(np.nanmin(np.array(spl_raw[fc]))),
                            "spl_1w_raw_max": float(np.nanmax(np.array(spl_raw[fc]))),
                            "exc_1w_raw_med": float(np.nanmedian(np.array(exc_raw[fc]))),
                            "exc_1w_raw_min": float(np.nanmin(np.array(exc_raw[fc]))),
                            "exc_1w_raw_max": float(np.nanmax(np.array(exc_raw[fc]))),
                            "spl_rated_med": float(np.nanmedian(s)) + 10.0 * math.log10(drv["power_aes_w"]),
                            "spl_rated_min": float(np.nanmin(s)) + 10.0 * math.log10(drv["power_aes_w"]),
                            "spl_rated_max": float(np.nanmax(s)) + 10.0 * math.log10(drv["power_aes_w"]),
                            "exc_rated_med": float(np.nanmedian(e)) * math.sqrt(drv["power_aes_w"]),
                            "exc_rated_min": float(np.nanmin(e)) * math.sqrt(drv["power_aes_w"]),
                            "exc_rated_max": float(np.nanmax(e)) * math.sqrt(drv["power_aes_w"]),
                            "p_elec_1w_xo_med": float(np.nanmedian(p)),
                            "p_elec_1w_xo_min": float(np.nanmin(p)),
                            "p_elec_1w_xo_max": float(np.nanmax(p)),
                            "limit": "power (rated); displacement limit missing",
                            "order": order,
                        })
                    # one octave below the corner
                    fe = fc / 2.0
                    s_b = np.array(spl_raw[fe], float)
                    e_b = np.array(exc_raw[fe], float)
                    p_b = np.array(p_raw[fe], float)
                    hp_b = butterworth_hp_db(fe, fc, order)
                    model_slope_rows.append({
                        "favourite": fid, "driver": did, "corner_hz": fc, "order": order,
                        "relation": "one_octave_below", "eval_hz": fe, "hp_db": hp_b,
                        "spl_1w_xo_med": float(np.nanmedian(s_b)) + hp_b,
                        "spl_1w_xo_min": float(np.nanmin(s_b)) + hp_b,
                        "spl_1w_xo_max": float(np.nanmax(s_b)) + hp_b,
                        "exc_1w_xo_med": float(np.nanmedian(e_b)) * 10.0 ** (hp_b / 20.0),
                        "exc_1w_xo_min": float(np.nanmin(e_b)) * 10.0 ** (hp_b / 20.0),
                        "exc_1w_xo_max": float(np.nanmax(e_b)) * 10.0 ** (hp_b / 20.0),
                        "p_elec_1w_xo_med": float(np.nanmedian(p_b)) * 10.0 ** (hp_b / 10.0),
                        "p_elec_1w_xo_min": float(np.nanmin(p_b)) * 10.0 ** (hp_b / 10.0),
                        "p_elec_1w_xo_max": float(np.nanmax(p_b)) * 10.0 ** (hp_b / 10.0),
                    })
            # builder at the recommended crossover
            pub = drv["min_crossover_hz"]
            alt = drv.get("min_crossover_alt_hz")
            loaded = horn_rows[[r["id"] for r in horn_rows].index(fid)]["f_loaded_interp_hz"]
            rec = max(pub, 100.0 * math.ceil(loaded / 100.0)) if math.isfinite(loaded) else pub
            rec_alt = max(alt, 100.0 * math.ceil(loaded / 100.0)) if alt and math.isfinite(loaded) else alt
            # evaluate the chosen rec with the bracket arrays (rec is in the extended grid)
            if rec not in spl_raw:
                raise SystemExit(f"recommended XO {rec} not in the evaluated grid; add it to EXTRA_HZ")
            hp_rec = butterworth_hp_db(rec, rec, PRIMARY_ORDER)
            s_rec = np.array(spl_raw[rec], float) + hp_rec
            e_rec = np.array(exc_raw[rec], float) * 10.0 ** (hp_rec / 20.0)
            p_rec = np.array(p_raw[rec], float) * 10.0 ** (hp_rec / 10.0)
            hrow = horn_rows[[r["id"] for r in horn_rows].index(fid)]
            exit_mm = float(yaml.safe_load((REPO / CATALOG[did]).read_text(encoding="utf-8"))
                            ["interface"]["actual_exit_diameter_mm"])
            fit_ok, fit_why = fits_exit({"width_mm": hrow["throat_width_mm"],
                                         "height_mm": hrow["throat_height_mm"],
                                         "roundness": hrow["roundness"]}, exit_mm)
            if rec_alt and rec_alt in spl_raw:
                hp_alt = butterworth_hp_db(rec_alt, rec_alt, PRIMARY_ORDER)
                s_alt = np.array(spl_raw[rec_alt], float) + hp_alt
                e_alt = np.array(exc_raw[rec_alt], float) * 10.0 ** (hp_alt / 20.0)
            else:
                s_alt, e_alt = None, None
            notes = []
            if not fit_ok:
                notes.append(f"throat fit: {fit_why}")
            if did == "HD1480T-8":
                notes.append("published min XO conflict: 800 Hz table vs 1200 Hz description; rec_alt=1200")
            if did == "ND1460A-16":
                notes.append("16 ohm min impedance 10.0 ohm conflicts with 2x the 8 ohm value; Re assumed")
            model_builder_rows.append({
                "favourite": fid, "driver": did, "published_min_xo_hz": pub,
                "published_min_xo_alt_hz": alt, "f_loaded_grid_hz": horn_rows[[r["id"] for r in horn_rows].index(fid)]["f_loaded_grid_hz"],
                "f_loaded_interp_hz": loaded, "recommended_xo_hz": rec, "recommended_xo_alt_hz": rec_alt,
                "fit": bool(fit_ok) if fit_ok is not None else None, "fit_reason": fit_why,
                "spl_1w_raw_med": float(np.nanmedian(np.array(spl_raw[rec]))),
                "spl_1w_xo_med": float(np.nanmedian(s_rec)),
                "spl_1w_xo_min": float(np.nanmin(s_rec)), "spl_1w_xo_max": float(np.nanmax(s_rec)),
                "exc_1w_xo_med": float(np.nanmedian(e_rec)),
                "exc_1w_xo_min": float(np.nanmin(e_rec)), "exc_1w_xo_max": float(np.nanmax(e_rec)),
                "spl_rated_med": float(np.nanmedian(s_rec)) + 10.0 * math.log10(drv["power_aes_w"]),
                "spl_rated_min": float(np.nanmin(s_rec)) + 10.0 * math.log10(drv["power_aes_w"]),
                "spl_rated_max": float(np.nanmax(s_rec)) + 10.0 * math.log10(drv["power_aes_w"]),
                "exc_rated_med": float(np.nanmedian(e_rec)) * math.sqrt(drv["power_aes_w"]),
                "exc_rated_min": float(np.nanmin(e_rec)) * math.sqrt(drv["power_aes_w"]),
                "exc_rated_max": float(np.nanmax(e_rec)) * math.sqrt(drv["power_aes_w"]),
                "p_elec_1w_xo_med": float(np.nanmedian(p_rec)),
                "x_cross_med": float(np.nanmedian(e_rec)) * math.sqrt(drv["power_aes_w"]),
                "spl_1w_xo_alt_med": (float(np.nanmedian(s_alt)) if s_alt is not None else None),
                "exc_1w_xo_alt_med": (float(np.nanmedian(e_alt)) if e_alt is not None else None),
                "spl_rated_alt_med": (float(np.nanmedian(s_alt)) + 10.0 * math.log10(drv["power_aes_w"])
                                      if s_alt is not None else None),
                "exc_rated_alt_med": (float(np.nanmedian(e_alt)) * math.sqrt(drv["power_aes_w"])
                                      if e_alt is not None else None),
                "limit": "power (rated); displacement limit missing",
                "notes": "; ".join(notes),
            })

    # 4. paired horn differences vs FAV-007 (same bracket member cancels the driver assumptions)
    for drv in MODEL_DRIVERS:
        did = drv["id"]
        cvals = driver_central_values(drv)
        cdrv = CompressionDriver.from_dict(driver_dict(drv, cvals))
        members = [CompressionDriver.from_dict(driver_dict(drv, v)) for v in bracket(drv)]
        ref = responses["FAV-007"]
        fref = np.asarray(ref.freqs_hz, float)
        for fav in FAVOURITES:
            fid = fav["id"]
            resp = responses[fid]
            f = np.asarray(resp.freqs_hz, float)
            for x in EVAL_HZ:
                ds, de = [], []
                for d in members:
                    o = drive(d, resp, volts_rms=d.volts_for_watts(1.0))
                    r = drive(d, ref, volts_rms=d.volts_for_watts(1.0))
                    ds.append(interp_log(f, o["spl_onaxis_db"], x) - interp_log(fref, r["spl_onaxis_db"], x))
                    de.append(20.0 * math.log10(interp_loglog(f, o["excursion_mm_peak"], x) /
                                                interp_loglog(fref, r["excursion_mm_peak"], x)))
                oc = drive(cdrv, resp, volts_rms=cdrv.volts_for_watts(1.0))
                rc = drive(cdrv, ref, volts_rms=cdrv.volts_for_watts(1.0))
                diff_rows.append({
                    "driver": did, "favourite": fid, "reference": "FAV-007", "eval_hz": x,
                    "dspl_med": float(np.nanmedian(ds)), "dspl_min": float(np.nanmin(ds)), "dspl_max": float(np.nanmax(ds)),
                    "dexc_db_med": float(np.nanmedian(de)), "dexc_db_min": float(np.nanmin(de)), "dexc_db_max": float(np.nanmax(de)),
                    "dspl_central": interp_log(f, oc["spl_onaxis_db"], x) - interp_log(fref, rc["spl_onaxis_db"], x),
                    "dexc_db_central": 20.0 * math.log10(interp_loglog(f, oc["excursion_mm_peak"], x) /
                                                         interp_loglog(fref, rc["excursion_mm_peak"], x)),
                })

    # 5. validation: ND1460A-8 free-air impedance
    fv = np.array([100.0, 200.0, 500.0, 650.0, 700.0, 1000.0, 2000.0, 3500.0, 10000.0])
    free = SimpleNamespace(freqs_hz=fv, z_throat=np.zeros(fv.shape, complex),
                           p_h=np.zeros((fv.size, 1), complex), axis_index=0, spl_h_db=None,
                           meta={"distance_m": 1.0, "physical_tag_areas_m2": {"2": 1e-3}})
    val_rows = []
    for fs in (600.0, 700.0):
        for qms in (2.0, 5.0):
            for mmd in (1.5, 3.0):
                vd = CompressionDriver.from_dict({
                    "name": "ND1460A-8 validation", "re_ohm": 6.2, "sd_cm2": 35.0,
                    "mmd_g": mmd, "fs_hz": fs, "qms": qms, "bl_tm": 13.5, "le_mh": 0.124,
                })
                with np.errstate(all="ignore"):
                    o = drive(vd, free)
                for f0, pub, basis in VALIDATION_ND1460A:
                    j = int(np.argmin(np.abs(fv - f0)))
                    val_rows.append({"frequency_hz": f0, "published_ohm": pub, "basis": basis,
                                     "model_ohm": float(np.abs(o["z_in_ohm"][j])),
                                     "fs_hz": fs, "qms": qms, "mmd_g": mmd})
    # central validation member
    vc = CompressionDriver.from_dict({"name": "ND1460A-8 validation central", "re_ohm": 6.2, "sd_cm2": 35.0,
                                      "mmd_g": 2.25, "fs_hz": 650.0, "qms": 3.5, "bl_tm": 13.5, "le_mh": 0.124})
    with np.errstate(all="ignore"):
        vco = drive(vc, free)
    val_summary = []
    for f0, pub, basis in VALIDATION_ND1460A:
        j = int(np.argmin(np.abs(fv - f0)))
        vals = [r["model_ohm"] for r in val_rows if r["frequency_hz"] == f0]
        val_summary.append({"frequency_hz": f0, "published_ohm": pub, "basis": basis,
                            "model_central_ohm": float(np.abs(vco["z_in_ohm"][j])),
                            "model_min_ohm": float(np.nanmin(vals)), "model_max_ohm": float(np.nanmax(vals)),
                            "difference_central_pct": 100.0 * (float(np.abs(vco["z_in_ohm"][j])) / pub - 1.0)})
    # sensitivity check: central model 1 W/1 m at 1 kHz on each favourite
    sens_rows = []
    for drv in MODEL_DRIVERS:
        did = drv["id"]
        cdrv = CompressionDriver.from_dict(driver_dict(drv, driver_central_values(drv)))
        vals = []
        for fav in FAVOURITES:
            resp = responses[fav["id"]]
            f = np.asarray(resp.freqs_hz, float)
            o = drive(cdrv, resp, volts_rms=cdrv.volts_for_watts(1.0))
            vals.append(interp_log(f, o["spl_onaxis_db"], 1000.0))
        pub_db, pub_cond = PUBLISHED_SENS[did]
        sens_rows.append({"driver": did, "published_sensitivity_db": pub_db,
                          "published_condition": pub_cond, "model_1khz_min_db": float(np.nanmin(vals)),
                          "model_1khz_median_db": float(np.nanmedian(vals)), "model_1khz_max_db": float(np.nanmax(vals)),
                          "model_minus_published_median_db": float(np.nanmedian(vals)) - pub_db})

    # 6. write CSVs
    fact_fields = list(fact_rows[0].keys())
    write_csv(OUT / "driver_facts.csv", fact_rows, fact_fields)
    horn_fields = [k for k in horn_rows[0].keys() if k != "freqs_hz"]
    write_csv(OUT / "horn_loading.csv", horn_rows, horn_fields)
    corner_fields = list(model_corner_rows[0].keys())
    write_csv(OUT / "model_corner.csv", model_corner_rows, corner_fields)
    slope_fields = list(model_slope_rows[0].keys())
    write_csv(OUT / "model_slope.csv", model_slope_rows, slope_fields)
    builder_fields = list(model_builder_rows[0].keys())
    write_csv(OUT / "model_builder.csv", model_builder_rows, builder_fields)
    diff_fields = list(diff_rows[0].keys())
    write_csv(OUT / "horn_differences.csv", diff_rows, diff_fields)
    write_csv(OUT / "validation_nd1460a_freeair.csv", val_summary, list(val_summary[0].keys()))
    write_csv(OUT / "validation_sensitivity.csv", sens_rows, list(sens_rows[0].keys()))

    # 7. assumptions + provenance
    assumptions = {
        "schema": "hornfab_driver_crossover_evidence_v1",
        "date": "2026-12-08",
        "status": "REPORT-ONLY; no new solve; no search/objective change",
        "bracket_source": "tools/analysis/xo_loading_report.py BRACKET (2026-11-19 Gate A), extended with Re/Le",
        "common": {k: {"range": v, "central": central(v), "grade": "assumed",
                       "basis": "no maker publishes this for any 1.4-inch driver checked; Gate A 1.4-inch bracket"}
                   for k, v in COMMON.items()},
        "drivers": {d["id"]: {k: d.get(k) for k in
                              ("nominal_ohm", "power_aes_w", "min_crossover_hz", "min_crossover_alt_hz",
                               "re_ohm", "re_grade", "le_mh", "le_grade", "bl_tm", "bl_grade", "fs_hz", "fs_grade")}
                    for d in MODEL_DRIVERS},
        "crossover": {"primary": SLOPES[PRIMARY_ORDER], "alternative": SLOPES[4],
                      "why": "the maker minimum-crossover conditions specify 12 dB/oct or higher; 12 dB/oct is the least selective (conservative) case. At the corner both orders are -3.01 dB; the difference appears below the corner.",
                      "implementation": "ideal voltage Butterworth magnitude applied to the 1 W drive; no impedance interaction, no phase summation"},
        "levels": {"drive": "1 W into nominal impedance (2.83 V for 8 ohm, 4 V for 16 ohm)",
                   "reference_distance": "1 m by 1/r extrapolation from the stored 10 m pressure",
                   "pressure": "stored p_h per unit normal acceleration, axis column, magnitude only",
                   "no_phase_centre": True, "no_woofer": True, "no_cabinet": True},
    }
    (OUT / "assumptions.json").write_text(json.dumps(assumptions, indent=1), encoding="utf-8")
    prov = {
        "date_utc": datetime.now(timezone.utc).isoformat(),
        "worktree": str(REPO), "worktree_git_head": git_head(REPO),
        "data_root": str(data_root), "data_root_git_head": git_head(data_root),
        "hornlab_search_file": str(Path(hornlab_search.__file__).resolve()),
        "model_files_sha256": {p: sha256(REPO / p) for p in (
            "hornlab_search/driver/compression.py", "hornlab_search/metrics/loudness.py",
            "hornlab_search/mesh/throat_check.py", "hornlab_search/solve/cache.py",
            "tools/loudness_report.py")},
        "favourites": {r["favourite"]: {"run": r["run"], "design_hash": r["design_hash"],
                                        "response_sha256": r["response_sha256"], "config_sha256": r["config_sha256"]}
                       for r in horn_rows},
        "freq_grid": "stored 18-point 1/3-octave grid (250-8000 Hz); 700/800/900/1000 Hz are log-interpolated",
        "counts": {
            "favourites": len(horn_rows), "catalog_1p4_drivers": len(fact_rows),
            "bracket_members": {d["id"]: len(list(bracket(d))) for d in MODEL_DRIVERS},
            "model_corner_rows": len(model_corner_rows), "model_slope_rows": len(model_slope_rows),
            "model_builder_rows": len(model_builder_rows), "horn_difference_rows": len(diff_rows),
            "validation_rows": len(val_rows), "sensitivity_rows": len(sens_rows),
        },
        "runtime_s": None,
    }
    prov["runtime_s"] = round(time.time() - t0, 3)
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=1), encoding="utf-8")

    # 8. concise console summary (not a log dump)
    print("\nWrote:")
    for p in ("driver_facts.csv", "horn_loading.csv", "model_corner.csv", "model_slope.csv",
              "model_builder.csv", "horn_differences.csv", "validation_nd1460a_freeair.csv",
              "validation_sensitivity.csv", "assumptions.json", "provenance.json"):
        print(f"  {OUT / p}")
    print(f"\nValidation ND1460A free-air central differences:")
    for r in val_summary:
        print(f"  {r['frequency_hz']:.0f} Hz: published {r['published_ohm']:.1f} ohm, "
              f"model {r['model_central_ohm']:.1f} ohm ({r['difference_central_pct']:+.1f}%)")
    print(f"\nElapsed {prov['runtime_s']} s. No solver/GPU call.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
