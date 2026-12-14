"""Build a physical comparison table from stored metrics.json/status.json (no replay, no writes to runs)."""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parents[1] / "data"

DESIGNS = [
    # label, run, hash, tier
    ("home_old_rosse_rect", "20261116T093400Z-screen-56681d", "4b1ce3e8b146", "verify"),
    ("home_old_rosse_rect2", "20261116T145634Z-screen-e4c778", "570c5fce85a0", "verify"),
    ("home_old_pareto", "20261115T192554Z-pareto-e312cd", "22d262dcf81f", "verify"),
    ("home_old_scalar", "20261115T185505Z-scalar-9d248c", "7c1a5cb2af40", "verify"),
    ("home_mid_cb8e6f", "20261210T081511Z-screen-cb8e6f", "04d3561b8b20", "designs"),
    ("home_dec11_b555", "20261211T003653Z-screen-b5551e", "31fa70323106", "designs"),
    ("home_dec11_c0ec", "20261211T022459Z-screen-c0ec91", "d18619ed243c", "verify"),
    ("home_final_e914", "20261211T144842Z-screen-f95f7c", "e914a2d42736", "designs"),
    ("home_final_0e53", "20261211T144842Z-screen-f95f7c", "0e53d881a4a2", "designs"),
    ("home_final_2ce8", "20261211T144842Z-screen-f95f7c", "2ce83d8cfd0d", "designs"),
    ("home_final_ad0f", "20261211T144842Z-screen-f95f7c", "ad0f100fd1c8", "designs"),
    ("home_ver_4086", "20261211T144842Z-screen-f95f7c", "4086770a3c43", "verify"),
    ("compact_cl1_best", "20261212T033943Z-screen-e1d1be", "9dbd798a252a", "designs"),
    ("compact_cl1_11f1", "20261212T033943Z-screen-e1d1be", "11f1bdb1a69f", "designs"),
    ("compact_cl1_0bd4", "20261212T033943Z-screen-e1d1be", "0bd4e9795ca3", "designs"),
    ("compact_cl3_284d", "20261212T060645Z-screen-54599b", "284dd1a741e9", "designs"),
    ("compact500_old", "20261125T204727Z-screen-02b4bf", "6552f5c8c536", "designs"),
    ("fav008_verified", "20261203T023110Z-screen-a1df06", "099892745abd", "verify"),
    ("fav008_v3", "20261203T072517Z-screen-f1d4f4", "a0f7d9b5b0a4", "designs"),
]


def find(run, dh, tier):
    cands = [ROOT / "runs" / run / tier / "designs" / dh, ROOT / "runs" / run / "designs" / dh,
             ROOT / "runs" / run / "verify" / "designs" / dh]
    for c in cands:
        if c.is_dir():
            return c
    return None


def fl(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def main():
    rows = []
    for label, run, dh, tier in DESIGNS:
        d = find(run, dh, tier)
        if d is None:
            print("MISSING", label, run, dh)
            continue
        m = json.loads((d / "metrics.json").read_text(encoding="utf-8"))
        s = json.loads((d / "status.json").read_text(encoding="utf-8")) if (d / "status.json").exists() else {}
        sc = m.get("scalars") or {}
        t = s.get("terms") or {}
        freqs = m.get("freqs_hz") or []
        zr = m.get("z_throat_real") or []
        z900 = zmin = None
        band = [(f, z) for f, z in zip(freqs, zr) if fl(f) is not None and fl(z) is not None]
        if band:
            z900 = min(band, key=lambda p: abs(p[0] - 900.0))[1]
            b = [z for f, z in band if 900 <= f <= 5600]
            zmin = min(b) if b else None
        dims = None
        mm = d / "mesh_meta.json"
        rows.append({
            "label": label, "run": run, "design_hash": dh, "path": str(d.relative_to(ROOT)),
            "fitness_id": t.get("fitness_id"), "F": fl(t.get("fit_A1")), "J_v11": fl(t.get("J_v11")),
            "w1_worst": fl(t.get("w1_worst_rms_deg")), "w1_h_mean": fl(t.get("w1_h_mean_deg")),
            "w1_v_mean": fl(t.get("w1_v_mean_deg")), "w1_h_rms": fl(t.get("w1_h_rms_deg")),
            "w1_v_rms": fl(t.get("w1_v_rms_deg")),
            "di_mean_db": fl(sc.get("di_mean_db")), "di_slope_db_per_dec": fl(sc.get("di_slope_db_per_dec")),
            "bw_h_mean_deg": fl(sc.get("bw_h_mean_deg")), "bw_v_mean_deg": fl(sc.get("bw_v_mean_deg")),
            "f_break_h_hz": fl(sc.get("f_break_h_hz")), "f_break_v_hz": fl(sc.get("f_break_v_hz")),
            "f11_hz": fl(sc.get("f11_hz")), "flatness_db": fl(sc.get("flatness_db")),
            "di_source": m.get("di_source"),
            "rez_at_900": fl(z900), "rez_min_900_5600": fl(zmin), "f_load_hz": fl(sc.get("f_load_hz")),
            "n_freqs": len(freqs), "n_dof": (m.get("scalars") or {}).get("n_dof"),
        })
    fields = list(rows[0].keys())
    with (OUT / "physical_comparison.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        def g(k):
            v = r.get(k)
            return f"{v:.3f}" if isinstance(v, float) else str(v)
        print(f"{r['label']:22s} W1 {g('w1_worst'):>8s} H {g('w1_h_mean'):>7s} V {g('w1_v_mean'):>7s} "
              f"DI {g('di_mean_db'):>7s} slope {g('di_slope_db_per_dec'):>6s} fbrkH {g('f_break_h_hz'):>7s} "
              f"fbrkV {g('f_break_v_hz'):>7s} ReZ900 {g('rez_at_900'):>6s} min {g('rez_min_900_5600'):>6s} fLoad {g('f_load_hz'):>7s}")
    print("wrote", OUT / "physical_comparison.csv")


if __name__ == "__main__":
    main()
