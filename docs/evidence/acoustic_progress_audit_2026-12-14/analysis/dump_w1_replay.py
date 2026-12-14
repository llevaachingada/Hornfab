"""Dump the full rev6_w1_replay scan (all verify designs + explicit screen seeds) to CSV/JSON.

Reuses `tools/analysis/rev6_w1_replay.py::scan` unchanged (production measure_home replay,
HOME_POLICY_V1). Read-only on runs/.
"""
from __future__ import annotations

import csv
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parents[1] / "data"
sys.path.insert(0, str(ROOT))

spec = importlib.util.spec_from_file_location("w1replay", ROOT / "tools" / "analysis" / "rev6_w1_replay.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)

EXPLICIT = [
    "20261211T144842Z-screen-f95f7c:e914a2d42736",
    "20261211T144842Z-screen-f95f7c:0e53d881a4a2",
    "20261211T144842Z-screen-f95f7c:2ce83d8cfd0d",
    "20261211T144842Z-screen-f95f7c:ad0f100fd1c8",
    "20261211T144842Z-screen-f95f7c:4086770a3c43",
    "20261211T144842Z-screen-f95f7c:7b8c0a55d1f3",
    "20261211T144842Z-screen-f95f7c:5f97d52b0b2d",
    "20261212T033943Z-screen-e1d1be:11f1bdb1a69f",
    "20261212T033943Z-screen-e1d1be:0bd4e9795ca3",
    "20261212T060645Z-screen-54599b:284dd1a741e9",
    "20261203T023110Z-screen-a1df06:099892745abd",
    "20261203T072517Z-screen-f1d4f4:a0f7d9b5b0a4",
    "20261125T204727Z-screen-02b4bf:6552f5c8c536",
    "20261211T011003Z-screen-24eb2d:6d7363df342c",
    "20261210T081511Z-screen-cb8e6f:04d3561b8b20",
]

FIELDS = [
    "run", "design_hash", "family", "generator", "typology", "lineage", "parent_id",
    "fidelity", "brief_name", "brief_hash", "source", "physical_key",
    "status", "reason", "h_status", "v_status", "h_mean_deg", "h_rms_deg", "v_mean_deg",
    "v_rms_deg", "worst_rms_deg", "h_miss_deg", "v_miss_deg", "recorded_w1_worst",
    "replay_delta", "dims_mm", "dims_source", "pick", "recorded_f",
]


def main():
    rows = mod.scan(EXPLICIT)
    clean = []
    for r in rows:
        rr = {}
        for k, v in r.items():
            if isinstance(v, tuple):
                v = list(v)
            if isinstance(v, dict):
                v = {str(kk): vv for kk, vv in v.items()}
            rr[str(k)] = v
        clean.append(rr)
    with (OUT / "w1_replay_all.json").open("w", encoding="utf-8") as fh:
        json.dump({"rows": clean}, fh, indent=1, default=str)
    with (OUT / "w1_replay_all.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, extrasaction="ignore")
        w.writeheader()
        for r in rows:
            r = dict(r)
            if isinstance(r.get("dims_mm"), (list, tuple)):
                r["dims_mm"] = "x".join(f"{v:.2f}" if isinstance(v, (int, float)) else str(v) for v in r["dims_mm"])
            if isinstance(r.get("loading"), dict):
                r["source"] = r.get("source") or ""
            w.writerow(r)
    print(f"rows={len(rows)}")
    ok = [r for r in rows if r.get("status") == "valid"]
    print(f"valid={len(ok)} eligible={sum(1 for r in rows if mod.eligible(r))}")
    for r in sorted(ok, key=lambda x: x.get("worst_rms_deg") or 99)[:15]:
        print(r.get("worst_rms_deg"), r.get("h_mean_deg"), r.get("v_mean_deg"), r["run"], r["design_hash"], r.get("typology"), r.get("dims_mm"))


if __name__ == "__main__":
    main()
