"""Query helpers over data/w1_replay_all.csv (read-only analysis, no writes)."""
from __future__ import annotations

import csv
import sys
from collections import Counter
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data" / "w1_replay_all.csv"


def fl(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def load():
    return list(csv.DictReader(DATA.open(encoding="utf-8")))


def fmt(r):
    w = fl(r["worst_rms_deg"])
    ws = f"{w:.4f}" if w is not None else "None"
    return (f"{ws} | H {r['h_mean_deg']}, rms {r['h_rms_deg']} | V {r['v_mean_deg']}, rms {r['v_rms_deg']} | "
            f"{r['run']} {r['design_hash']} | {r['typology']} | {r['dims_mm']} | {r['brief_name']}")


def main():
    rows = load()
    valid = [r for r in rows if r["status"] == "valid"]
    print("valid", len(valid), "of", len(rows))
    print("families", Counter(r["family"] for r in valid).most_common())
    print("\n--- top 25 by worst-plane (all valid) ---")
    for r in sorted(valid, key=lambda r: fl(r["worst_rms_deg"]) if fl(r["worst_rms_deg"]) is not None else 99)[:25]:
        print(fmt(r))
    named = {"099892745abd", "a0f7d9b5b0a4", "6552f5c8c536", "6d7363df342c", "04d3561b8b20",
             "11f1bdb1a69f", "0bd4e9795ca3", "284dd1a741e9"}
    print("\n--- named designs ---")
    for r in rows:
        if r["design_hash"] in named:
            print(fmt(r))
    print("\n--- status counts ---")
    print(Counter(r["status"] for r in rows))
    print("\n--- eligible by run prefix (week) ---")
    week = Counter()
    for r in valid:
        if fl(r["h_mean_deg"]) is None or fl(r["v_mean_deg"]) is None:
            continue
        e = 75 <= fl(r["h_mean_deg"]) <= 85 and 45 <= fl(r["v_mean_deg"]) <= 55
        week[(r["run"][:8], e)] += 1
    for k in sorted(week):
        print(k, week[k])


if __name__ == "__main__":
    main()
